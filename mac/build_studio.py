"""Build the demo WAR locally and pin it for this checkout (Python 3.9+)."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parent / "src/backend"


def stage(war, folder):
    with zipfile.ZipFile(war) as bundle:
        names = bundle.namelist()
        if ("WEB-INF/classes/static/index.html" not in names or
                not any(n.startswith("WEB-INF/classes/kr/ictwork/ai/plus/") and n.endswith(".class") for n in names)):
            raise ValueError("The WAR must include the web app and Studio classes.")
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        copy = Path(tmp) / "omnis.war"
        shutil.copyfile(war, copy)
        checksum = hashlib.sha256()
        with copy.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                checksum.update(chunk)
        spec = dict(version="3.0.0", origin="local-build", sha256=checksum.hexdigest())
        manifest = Path(tmp) / "release.json"
        manifest.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf8")
        copy.replace(folder / copy.name)
        manifest.replace(folder / manifest.name)
    print("Studio WAR SHA-256", spec["sha256"])


def build():
    executable = "gradlew.bat" if os.name == "nt" else "gradlew"
    subprocess.run([str(BACKEND / executable), "bootWar", "--no-daemon", "--max-workers=2",
                    "-Dorg.gradle.jvmargs=-Xmx1536m -XX:ActiveProcessorCount=3 -XX:+UseSerialGC",
                    "-Pkotlin.compiler.execution.strategy=in-process"],
                   cwd=BACKEND, env=dict(os.environ, VITE_OMNIS_PLUS="demo"), check=True)
    wars = [p for p in (BACKEND / "build/libs").glob("*.war") if not p.name.endswith("-plain.war")]
    if len(wars) != 1:
        raise RuntimeError("Expected one bootWar output in src/backend/build/libs. Check for previous builds.")
    stage(wars[0], HERE)


if __name__ == "__main__":
    build()
