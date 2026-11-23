"""Build only the pinned CPU evaluator; no app toolchain or GPU changes."""
from pathlib import Path
import json
import hashlib
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[2]
REVISION='1d90921ea32b9dcae31d30b907cbacefc0c616bf'

if __name__=='__main__':
    source=ROOT/'output/experiments/surface-sources-v2/opensubdiv'
    record=json.loads((source/'UPSTREAM.json').read_text())
    if record['revision']!=REVISION:raise RuntimeError('Unexpected OpenSubdiv source revision')
    for name,digest in record['files'].items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:
            raise RuntimeError(f'Pinned OpenSubdiv source changed: {name}')
    cmake=shutil.which('cmake')
    if not cmake:
        vswhere=Path('C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe')
        install=subprocess.check_output([vswhere,'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip()
        cmake=str(Path(install)/'Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe')
    build=ROOT/'output/experiments/surface-rebuild-build'
    subprocess.run([cmake,'-S',str(ROOT/'tools/surface-rebuild'),'-B',str(build),'-A','x64',f'-DSUBDIV_SOURCE={source.as_posix()}'],check=True)
    subprocess.run([cmake,'--build',str(build),'--target','genie-subdivision','--config','Release','--parallel','2'],check=True)
