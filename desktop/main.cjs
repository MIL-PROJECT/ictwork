const { app, BrowserWindow } = require('electron');
const { spawn, execFileSync } = require('node:child_process');
const { pipeline } = require('node:stream/promises');
const { prepareLegacySchema } = require('./legacy-schema.cjs');
const { installFinalDataset } = require('./final-dataset.cjs');
const crypto = require('node:crypto');
const fs = require('node:fs');
const net = require('node:net');
const path = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');

// Development uses the current source with an existing bundle's Java/MySQL/WAR.
// Packaged releases always use their own resources and normal profile.
const development = !app.isPackaged && app.commandLine.hasSwitch('omnis-dev');
const resources = development ? path.resolve(process.env.OMNIS_DEV_RESOURCES) : process.resourcesPath;
const developmentOrigin = development ? new URL(process.env.OMNIS_DEV_URL).origin : null;
const pathHelper = path.join(development ? path.join(resources, 'app') : __dirname, 'windows-ansi.exe');
const customProfile = app.commandLine.getSwitchValue('user-data-dir');
const plusEdition = !development && fs.existsSync(path.join(resources, 'plus.flag'));
const bundledFinalDataset = fs.existsSync(path.join(resources, 'final-db/manifest.json'));
const studio = plusEdition && fs.existsSync(path.join(resources, 'studio.flag'));
const profile = plusEdition ? path.join(app.getPath('appData'), studio ? 'OMNIS AI Plus Studio' : 'OMNIS AI Plus') :
  customProfile ? path.resolve(customProfile) : development ? path.resolve(__dirname, '../output/dev/profile') : path.join(app.getPath('appData'), bundledFinalDataset ? 'OMNIS Desktop Final' : 'OMNIS Desktop Main');
app.setPath('userData', profile);
const state = path.join(profile, 'service');
const data = path.join(state, 'mysql-data');
const mysqlBin = path.join(resources, 'mysql', 'bin');
const java = path.join(resources, 'java', 'bin', 'java.exe');
const war = development && process.env.OMNIS_DEV_WAR ? path.resolve(process.env.OMNIS_DEV_WAR) : path.join(resources, 'ictwork.war');
const demoHash = '$2b$12$yk3bmg6ARaWcA.OpWOIw2O3qMsEMtghYpzecJw58Td8xB2fG/RxXu';
const seedHash = '$2a$10$OZda4fvZaA5H42SMfEp0.enXwl2cqzAflMS4D9PQgDEteVwMA6NQm';
let window;
let backend;
let inference;
let database;
let mysqlPort;
let credentials;
let stopping = false;
let stopped = false;
let startup = Promise.resolve();

function run(executable, args, logName, env = process.env) {
  const log = fs.openSync(path.join(state, logName), 'a');
  let child;
  try {
    // MySQL's Windows service parser misreads a quoted full argv[0] with spaces.
    // Keep the real UTF-16 executable path, but supply only its name as argv[0].
    child = spawn(executable, args, { argv0: path.basename(executable), cwd: state, env, windowsHide: true, stdio: ['ignore', log, log] });
  } finally {
    fs.closeSync(log);
  }
  const done = new Promise((resolve) => {
    child.once('error', (error) => resolve({ error }));
    child.once('close', (code) => resolve({ code }));
  });
  return { child, done };
}

async function check(process, description, timeout = 30000) {
  const result = await Promise.race([process.done, delay(timeout, null, { ref: false })]);
  if (!result) { process.child.kill(); throw new Error(description + ' timed out'); }
  const { code, error } = result;
  if (code !== 0) throw new Error(description + ': ' + (error?.message ?? code));
}

async function writeMysqlOptions(extra = [], bootstrap) {
  const mysqlPath = value => '"' + value.replaceAll('\\', '/').replaceAll('"', '\\"') + '"';
  const input = path.join(state, 'mysql-options.utf8');
  const output = path.join(state, 'omnis-mysql.ini');
  fs.writeFileSync(input, ['[mysqld]', 'basedir=' + mysqlPath(path.dirname(mysqlBin)), 'datadir=' + mysqlPath(data), ...extra, ...(bootstrap ? ['init-file=' + mysqlPath(bootstrap)] : [])].join('\n') + '\n');
  try {
    await check(run(pathHelper, [input, output], 'runtime-setup.log'), 'MySQL 경로 설정 (Windows 문자 인코딩과 호환되는 경로 필요)', 15000);
  } finally { fs.rmSync(input, { force: true }); }
}

function client(tool, args, password) {
  return run(path.join(mysqlBin, tool + '.exe'), [
    '--no-defaults', '--protocol=TCP', '--host=127.0.0.1', '--port=' + mysqlPort,
    '--user=root', '--connect-timeout=2', ...args,
  ], 'mysql-client.log', { ...process.env, MYSQL_PWD: password });
}

function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      server.close((error) => error ? reject(error) : resolve(port));
    });
  });
}

async function waitFor(process, ready, seconds, description) {
  const deadline = Date.now() + seconds * 1000;
  while (!stopping && Date.now() < deadline) {
    const exit = await Promise.race([process.done, delay(200, null)]);
    if (exit) throw new Error(description + ' stopped: ' + (exit.error?.message ?? exit.code));
    if (await ready()) return;
    await delay(300);
  }
  throw new Error(stopping ? 'Startup cancelled' : description + ' did not become ready');
}

function status(title, detail = '') {
  if (window?.isDestroyed()) return;
  const html = '<html lang="ko"><meta charset="utf-8"><body style="font:18px system-ui;padding:40px"><h1></h1><p></p>';
  const escape = (value) => value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  void window.loadURL('data:text/html;charset=utf-8,' + encodeURIComponent(
    html.replace('<h1></h1>', '<h1>' + escape(title) + '</h1>').replace('<p></p>', '<p>' + escape(detail) + '</p>'),
  )).catch(() => {});
}

async function start() {
  if (plusEdition && bundledFinalDataset) throw new Error('AI+는 독립 시연 DB만 사용합니다.');
  fs.mkdirSync(state, { recursive: true });
  const config = path.join(state, 'credentials.json');
  if (!fs.existsSync(config)) {
    const secret = () => crypto.randomBytes(32).toString('hex');
    fs.writeFileSync(config, JSON.stringify({ root: secret(), app: secret() }), { flag: 'wx' });
  }
  credentials = JSON.parse(fs.readFileSync(config, 'utf8'));
  if (![credentials.root, credentials.app].every((value) => /^[a-f0-9]{64}$/.test(value))) {
    throw new Error('Invalid desktop database configuration');
  }

  let llmPort;
  if (plusEdition) {
    llmPort = await freePort();
    const home = path.join(state, 'inference');
    fs.mkdirSync(home, { recursive: true });
    inference = run(path.join(resources, 'ollama', 'ollama.exe'), ['serve'], 'inference.log', {
      ...process.env, HOME: home, USERPROFILE: home, OLLAMA_HOST: '127.0.0.1:' + llmPort,
      OLLAMA_MODELS: path.join(resources, 'models'), OLLAMA_NO_CLOUD: '1', OLLAMA_NOPRUNE: '1',
      OLLAMA_MAX_LOADED_MODELS: '1', OLLAMA_NUM_PARALLEL: '1', OLLAMA_CONTEXT_LENGTH: '4096', OLLAMA_KEEP_ALIVE: '10m',
    });
  }
  status(plusEdition ? 'OMNIS AI+ 시작 중' : 'OMNIS 시작 중', '시연 데이터베이스를 준비하고 있습니다.');
  const initialized = path.join(state, 'mysql-initialized');
  if (!fs.existsSync(initialized)) {
    await writeMysqlOptions();
    await check(run(path.join(mysqlBin, 'mysqld.exe'), [
      '--defaults-file=omnis-mysql.ini', '--initialize-insecure', '--console',
    ], 'mysql-init.log'), 'MySQL initialization', 120000);
    fs.writeFileSync(initialized, '');
  }
  if (stopping) return;

  mysqlPort = await freePort();
  const bootstrap = path.join(state, 'bootstrap.sql');
  const provisioned = path.join(state, 'mysql-provisioned');
  const firstStart = !fs.existsSync(provisioned);
  if (firstStart) {
    fs.writeFileSync(bootstrap, [
      'CREATE DATABASE IF NOT EXISTS ictwork CHARACTER SET utf8mb4;',
      "CREATE USER IF NOT EXISTS 'ictwork'@'127.0.0.1' IDENTIFIED BY '" + credentials.app + "';",
      "GRANT ALL ON ictwork.* TO 'ictwork'@'127.0.0.1';",
      "ALTER USER 'root'@'localhost' IDENTIFIED BY '" + credentials.root + "';",
    ].join('\n') + '\n');
  }
  await writeMysqlOptions(['bind-address=127.0.0.1', 'port=' + mysqlPort, 'mysqlx=OFF'], firstStart ? bootstrap : undefined);
  database = run(path.join(mysqlBin, 'mysqld.exe'), ['--defaults-file=omnis-mysql.ini', '--console'], 'mysql.log');
  await waitFor(database, async () => {
    const result = await client('mysql', ['--execute=SELECT 1'], credentials.root).done;
    return result.code === 0;
  }, 45, 'MySQL');
  if (firstStart) {
    fs.writeFileSync(provisioned, '');
    fs.rmSync(bootstrap, { force: true });
  }
  if (stopping) return;

  const query = async sql => {
    const output = execFileSync(path.join(mysqlBin,'mysql.exe'),['--no-defaults','--protocol=TCP','--host=127.0.0.1','--port='+mysqlPort,'--user=root','--database=ictwork','--default-character-set=utf8mb4','--batch','--skip-column-names'],{input:sql,encoding:'utf8',windowsHide:true,env:{...process.env,MYSQL_PWD:credentials.root},timeout:30000});
    return output.trim() ? output.trim().split(/\r?\n/).map(row=>row.split('\t')) : [];
  };
  await installFinalDataset({
    directory:path.join(resources,'final-db'),state,query,
    record:async (file,value)=>fs.writeFileSync(file,JSON.stringify(value,null,2)),
    restore:async file=>{
      status('OMNIS 최종 DB 준비 중','설치본의 통합 데이터와 QA 설정을 복원하고 있습니다.');
      const log=fs.openSync(path.join(state,'final-dataset-import.log'),'a');
      let child;
      try {child=spawn(path.join(mysqlBin,'mysql.exe'),['--no-defaults','--protocol=TCP','--host=127.0.0.1','--port='+mysqlPort,'--user=root','--database=ictwork','--default-character-set=utf8mb4'],{windowsHide:true,env:{...process.env,MYSQL_PWD:credentials.root},stdio:['pipe',log,log]});}
      finally {fs.closeSync(log);}
      const done=new Promise((resolve,reject)=>{child.once('error',reject);child.once('close',code=>code===0?resolve():reject(Error('최종 DB 복원 실패: final-dataset-import.log를 확인하세요.')));});
      const timer=setTimeout(()=>child.kill(),120000);
      try {await Promise.all([done,pipeline(fs.createReadStream(file),child.stdin)]);} finally {clearTimeout(timer);}
    },
  });
  if (stopping) return;

  const outOfOrder = await prepareLegacySchema({
    query,
    backup: async () => {
      status('OMNIS 업그레이드 준비 중','기존 시연 DB를 먼저 백업하고 있습니다.');
      const folder=path.join(state,'backups');fs.mkdirSync(folder,{recursive:true});
      const target=path.join(folder,'before-main-v44-'+Date.now()+'.sql');
      const dump=spawn(path.join(mysqlBin,'mysqldump.exe'),['--no-defaults','--protocol=TCP','--host=127.0.0.1','--port='+mysqlPort,'--user=root','--single-transaction','--routines','--triggers','--events','--set-gtid-purged=OFF','--hex-blob','--databases','ictwork'],{windowsHide:true,env:{...process.env,MYSQL_PWD:credentials.root},stdio:['ignore','pipe','pipe']});
      let error='';dump.stderr.on('data',chunk=>{error=(error+chunk.toString()).slice(-2000);});
      const done=new Promise((resolve,reject)=>{dump.once('error',reject);dump.once('close',code=>code===0?resolve():reject(Error('DB 백업 실패: '+error)));});
      const timer=setTimeout(()=>dump.kill(),90000);
      try { await Promise.all([done,pipeline(dump.stdout,fs.createWriteStream(target,{flags:'wx'}))]); } finally {clearTimeout(timer);}
      if(fs.statSync(target).size===0)throw Error('DB 백업 파일이 비어 있습니다.');
      return {path:target,sha256:crypto.createHash('sha256').update(fs.readFileSync(target)).digest('hex')};
    },
    record: async value => fs.writeFileSync(path.join(state,'legacy-v43-upgrade.json'),JSON.stringify({...value,at:new Date().toISOString()},null,2)),
  });
  if (stopping) return;
  status('OMNIS 시작 중', 'Java 백엔드와 업무 화면을 준비하고 있습니다.');
  const webPort = development ? Number(process.env.OMNIS_DEV_BACKEND_PORT) : await freePort();
  const origin = 'http://127.0.0.1:' + webPort;
  backend = run(java, [
    ...(plusEdition ? ['-Xmx640m', '-XX:ActiveProcessorCount=4', '-Dfile.encoding=UTF-8'] : []),
    '-jar', war, '--server.address=127.0.0.1', '--server.port=' + webPort, '--spring.profiles.active=demo',
    ...(plusEdition ? [
      '--spring.flyway.locations=classpath:db/migration,classpath:db/seed,classpath:db/plus',
      '--ictwork.ai.enabled=true', '--ictwork.ai.provider=LOCAL', '--ictwork.plus.enabled=true',
      ...(studio ? ['--ictwork.plus.cloud-enabled=true'] : []),
      '--ictwork.review.enabled=true', '--ictwork.review.variant=A', '--ictwork.review.model=qwen2.5:3b',
      '--ictwork.review.port=' + llmPort,
    ] : []),
  ], 'spring.log', {
    ...process.env,
    SPRING_DATASOURCE_URL: 'jdbc:mysql://127.0.0.1:' + mysqlPort + '/ictwork?connectionTimeZone=%2B09:00&forceConnectionTimeZoneToSession=true&preserveInstants=false&characterEncoding=UTF-8',
    SPRING_DATASOURCE_USERNAME: 'ictwork',
    SPRING_DATASOURCE_PASSWORD: credentials.app,
    ICTWORK_INITIAL_PASSWORD: 'Local-Demo-Init!26',
    ...(outOfOrder ? {SPRING_FLYWAY_OUT_OF_ORDER:'true'} : {}),
  });
  await waitFor(backend, async () => {
    try {
      return (await fetch(origin + '/signin', { signal: AbortSignal.timeout(1000) })).ok;
    } catch {
      return false;
    }
  }, 120, 'Spring Boot');
  if (stopping) return;

  // Provision only the unchanged synthetic account from the demo seed.
  await check(client('mysql', ['--database=ictwork', '--execute=' +
    "UPDATE account SET password_hash='" + demoHash + "', password_change_required=FALSE " +
    (plusEdition ? "WHERE login_id IN ('bn1-co1-admin','sysadmin')" : "WHERE login_id='bn1-co1-admin'") +
    " AND password_hash='" + seedHash + "'"], credentials.root),
  'Demo account setup');

  const uiOrigin = developmentOrigin ?? origin;
  if (plusEdition) {
    window.webContents.setWindowOpenHandler(({url}) => {
      if (new URL(url).origin === uiOrigin) void window.loadURL(url).catch(() => {});
      return { action: 'deny' };
    });
    window.on('page-title-updated', (event) => event.preventDefault());
  }
  window.webContents.on('will-navigate', (event, target) => {
    if (new URL(target).origin !== uiOrigin) event.preventDefault();
  });
  await window.loadURL(uiOrigin + '/signin');
  for (const [service, name] of [[backend, 'Java'], [database, 'MySQL']]) {
    void service.done.then(() => {
      if (!stopping) status('OMNIS 서비스가 종료됐습니다', name + ' 로그: ' + state);
    });
  }
}

async function shutdown() {
  if (inference?.child.pid && inference.child.exitCode === null && !inference.child.killed) {
    // Only this profile's server and its child runner belong to this app.
    try {
      execFileSync('taskkill.exe', ['/PID', String(inference.child.pid), '/T', '/F'], { windowsHide: true, timeout: 6000 });
    } catch { inference.child.kill(); }
    await Promise.race([inference.done, delay(2500)]);
  }
  if (backend) {
    backend.child.kill();
    await Promise.race([backend.done, delay(3000)]);
  }
  if (database && database.child.exitCode === null) {
    const admin = client('mysqladmin', ['shutdown'], credentials.root);
    const result = await Promise.race([admin.done, delay(10000, null)]);
    if (!result || result.code !== 0) {
      admin.child.kill();
      database.child.kill();
    }
    await Promise.race([database.done, delay(3000)]);
  }
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (window?.isMinimized()) window.restore();
    window?.focus();
  });
  app.on('window-all-closed', () => app.quit());
  app.on('before-quit', (event) => {
    if (stopped) return;
    event.preventDefault();
    if (stopping) return;
    stopping = true;
    void startup.then(shutdown).finally(() => {
      stopped = true;
      app.quit();
    });
  });
  void app.whenReady().then(() => {
    window = new BrowserWindow({
      show: !(development && process.env.OMNIS_DEV_HEADLESS === '1'),
      width: 1440, height: 950, title: studio ? 'OMNIS AI+ Studio' : plusEdition ? 'OMNIS AI+  ·  로컬 체험판' : 'OMNIS', icon: path.join(__dirname, 'omnis.ico'),
      webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false },
    });
    window.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
    startup = start().catch(async (error) => {
      if (!stopping) status('OMNIS 시작 실패', error.message + ' · 로그: ' + state);
      await shutdown();
    });
  });
}
