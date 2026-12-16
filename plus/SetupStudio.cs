using System;
using System.IO;
using System.IO.Compression;
using System.Windows.Forms;
using System.Security.Cryptography;
using System.Text;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Drawing;
using System.Diagnostics;
using System.Reflection;

[assembly: AssemblyTitle("OMNIS AI+ Studio Local Demo Setup")]
[assembly: AssemblyProduct("OMNIS AI+ Studio")]
[assembly: AssemblyVersion("3.0.0.0")]
internal static class Setup {
    static readonly string local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
    static readonly string root=Path.Combine(local,"Programs","OMNIS AI Plus Studio");
    static readonly string desktop=Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
    static readonly string log=Path.Combine(local,"OMNIS-AI-Plus-Studio-setup.log");
    static Form form;
    static ProgressBar progress;
    static Label label;
    static void Update(string message, int value) {
        if (form == null) return;
        label.Text=message;
        progress.Value=value;
        Application.DoEvents();
    }
    static string Check(string path, string name) {
        if (name.Contains("\\") || name.Contains(":") || name.Split('/').Any(s => String.IsNullOrEmpty(s) || s=="." || s==".." || s.EndsWith(" ") || s.EndsWith("."))) throw new Exception("Invalid entry");
        string f=Path.GetFullPath(Path.Combine(path,name));
        if (!f.StartsWith(path+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)) throw new Exception("Invalid root");
        return f;
    }
    static void CopyAndVerify(Stream source,Stream output,string hash) {
        using (var sha=SHA256.Create()) {
            var block=new byte[1024*1024];int n;
            while((n=source.Read(block,0,block.Length))>0) {
                sha.TransformBlock(block,0,n,null,0);
                if(output!=null) output.Write(block,0,n);
            }
            sha.TransformFinalBlock(new byte[0],0,0);
            if(!BitConverter.ToString(sha.Hash).Replace("-","").Equals(hash,StringComparison.OrdinalIgnoreCase))
                throw new Exception("파일 검증에 실패했습니다. 원본 설치 파일을 확인하세요.");
        }
    }
    // Restrict in-place updates to the two known Studio 2.1 binaries. Unknown installations fail closed.
    static readonly Dictionary<string,string> previous = new Dictionary<string,string> {
        {"resources/ictwork.war","bc6b49b64d33147651879e27ee47340158ea759e7b21c2e20442f8d783c52439"},
        {"resources/app/package.json","3b2c67840fe0f712bae4bd79f081b7ff028c8e1316eec1a259df76639dba6241"}
    };
    static string FileHash(string file) {
        using(var sha=SHA256.Create())
        using(var input=File.OpenRead(file))
            return BitConverter.ToString(sha.ComputeHash(input)).Replace("-","").ToLowerInvariant();
    }
    static void Upgrade(string exe,string stage,List<string> changed) {
        foreach(var p in Process.GetProcessesByName("OMNIS")) using(p) {
            if (!p.HasExited && String.Equals(p.MainModule.FileName,exe,StringComparison.OrdinalIgnoreCase))
                throw new Exception("작업을 저장하고 OMNIS AI+ Studio를 종료한 후 다시 시도하세요.");
        }
        var done=new Stack<string>();
        string backup=stage+".backup";
        try {
            foreach(string name in changed) {
                string file=Check(root,name),old=Check(backup,name);
                if(FileHash(file)!=previous[name]) throw new Exception("설치 파일이 바뀌어 업데이트를 중단했습니다.");
                Directory.CreateDirectory(Path.GetDirectoryName(old));
                File.Replace(Check(stage,name),file,old);
                done.Push(name);
            }
        } catch {
            while(done.Count>0) {
                string name=done.Pop();
                File.Replace(Check(backup,name),Check(root,name),Check(stage,name));
            }
            throw;
        }
        File.AppendAllText(log,DateTime.Now.ToString("s")+" Studio backup "+backup+Environment.NewLine);
    }
    static void Install() {
        string stage=root+".stage-"+Guid.NewGuid().ToString("N");
        string exe=Path.Combine(root,"OMNIS.exe");
        bool installed=Directory.Exists(root);
        if(installed && !File.Exists(Path.Combine(root,"resources","studio.flag"))) throw new Exception("다른 설치 폴더가 있습니다. 변경하지 않았습니다.");
        var type=Type.GetTypeFromProgID("WScript.Shell");
        dynamic shell=Activator.CreateInstance(type);
        string linkPath=Path.Combine(desktop,"OMNIS AI+ Studio.lnk");
        dynamic link=shell.CreateShortcut(linkPath);
        if(File.Exists(linkPath) && !String.Equals((string)link.TargetPath,exe,StringComparison.OrdinalIgnoreCase))
            throw new Exception("동일한 이름의 다른 바로 가기가 있습니다. 변경하지 않았습니다.");
        string archive=Application.ExecutablePath;
        if(new FileInfo(archive).Length<1024*1024) archive=Path.ChangeExtension(archive,"zip");
        using(var stream=File.OpenRead(archive))
        using(var zip=new ZipArchive(stream,ZipArchiveMode.Read)) {
            var hashes=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
            using(var r=new StreamReader(zip.GetEntry("SHA256SUMS").Open(),Encoding.UTF8)) {
                string line;
                while((line=r.ReadLine())!=null) hashes.Add(line.Substring(66),line.Substring(0,64));
            }
            long total=zip.Entries.Sum(e=>e.Length);
            if(!installed && new DriveInfo(Path.GetPathRoot(root)).AvailableFreeSpace < total+1073741824L)
                throw new Exception("설치 드라이브의 여유 공간이 부족합니다.");
            if(!installed) Directory.CreateDirectory(stage);
            var changed=new List<string>();
            long done=0;
            foreach (var e in zip.Entries) {
                string name=e.FullName;
                if(name=="SHA256SUMS")continue;
                string file=Check(installed?root:stage,name);
                Update("OMNIS AI+ Studio   ·   "+(installed?"기존 설치 검증":"압축 해제 및 검증")+"   "+(100*done/total)+"%",(int)(100*done/total));
                if(installed && previous.ContainsKey(name) && previous[name]!=hashes[name] && FileHash(file)==previous[name]) {
                    changed.Add(name);
                    file=Check(stage,name);
                    Directory.CreateDirectory(Path.GetDirectoryName(file));
                    using(var src=e.Open())
                    using(var dst=new FileStream(file,FileMode.CreateNew,FileAccess.Write,FileShare.None))
                        CopyAndVerify(src,dst,hashes[name]);
                } else if(installed) {
                    using(var src=File.OpenRead(file))CopyAndVerify(src,null,hashes[name]);
                } else {
                    Directory.CreateDirectory(Path.GetDirectoryName(file));
                    using(var src=e.Open())
                    using(var dst=new FileStream(file,FileMode.CreateNew,FileAccess.Write,FileShare.None))
                        CopyAndVerify(src,dst,hashes[name]);
                }
                hashes.Remove(name);
                done+=e.Length;
            }
            if(hashes.Count!=0 || !File.Exists(Path.Combine(installed?root:stage,"resources","studio.flag"))) throw new Exception("설치 구성 파일 누락");
            if(!installed)Directory.Move(stage,root);
            else if(changed.Count>0) Upgrade(exe,stage,changed);
        }
        link.TargetPath=exe;link.WorkingDirectory=root;link.IconLocation=Path.Combine(root,"resources","app","omnis.ico");
        link.Description="OMNIS AI+ Studio  |  로컬 모델과 가상 업무 데이터";link.Save();
        if(!File.Exists(linkPath) || !File.Exists(exe))throw new Exception("바로 가기 생성 실패");
        Update("설치 완료",100);
        File.AppendAllText(log,DateTime.Now.ToString("s")+" verified "+exe+Environment.NewLine);
    }
    [STAThread] public static int Main(string[] args) {
        bool quiet=args.Any(a=>a.Equals("/S",StringComparison.OrdinalIgnoreCase));
        Application.EnableVisualStyles();
        bool first;
        using(var mutex=new Mutex(true,@"Local\OMNIS-AI-Plus-Studio-Setup-v1",out first)) {
            if(!first)return 2;
            try {
                if(!quiet) {
                    if(MessageBox.Show("OMNIS AI+ Studio를 설치 또는 업데이트하고 바탕 화면에 바로 가기를 만듭니다.\n기존 OMNIS와 별도의 시연 데이터를 사용합니다.\n\n"+root,"OMNIS AI+ Studio 설치",MessageBoxButtons.OKCancel,MessageBoxIcon.Information)!=DialogResult.OK)return 3;
                    form=new Form {Text="OMNIS AI+ Studio 설치",ClientSize=new Size(465,106),StartPosition=FormStartPosition.CenterScreen,ControlBox=false,FormBorderStyle=FormBorderStyle.FixedDialog};
                    label=new Label {Left=24,Top=22,Width=420,Height=30};
                    progress=new ProgressBar {Left=24,Top=59,Width=417,Height=16};
                    form.Controls.Add(label);form.Controls.Add(progress);form.Show();
                }
                Install();
                if(!quiet) {
                    form.Close();
                    if(MessageBox.Show("바탕 화면에 OMNIS AI+ Studio가 설치됐습니다. 지금 실행할까요?","설치 완료",MessageBoxButtons.YesNo)==DialogResult.Yes)
                        Process.Start(Path.Combine(root,"OMNIS.exe"));
                }
                return 0;
            } catch(Exception e) {
                File.AppendAllText(log,DateTime.Now.ToString("s")+" "+e+Environment.NewLine);
                if(!quiet)MessageBox.Show(e.Message+"\n"+log,"설치 실패",MessageBoxButtons.OK,MessageBoxIcon.Error);
                return 1;
            }
        }
    }
}
