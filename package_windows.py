"""Run on Windows x64 with Python 3.13 and PyInstaller 6.22.3 from the checkout."""
import base64
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

SRI='+5PWoSzczP4pq5IiBTSSyQme0kbpYBRYqKbpZ8lxkH3InEa93WlHhYEAJ/yWem1zE2/YboHeF4hgoSC8Aj+mdg=='
temp=Path('private')
pkg=temp/'openai-codex-0.179.0-win32-x64.tgz'
files=['bin/codex.exe','bin/codex-code-mode-host.exe','codex-resources/codex-command-runner.exe','codex-resources/codex-windows-sandbox-setup.exe']


def build():
    temp.mkdir(exist_ok=True)
    if not pkg.exists():
        print('Downloading official Windows runtime',flush=True)
        subprocess.run(['npm.cmd','pack','@openai/codex@0.179.0-win32-x64','--ignore-scripts','--silent'],cwd=temp,check=True)
    with pkg.open('rb') as stream:
        if hashlib.file_digest(stream,'sha512').digest()!=base64.b64decode(SRI):
            raise ValueError('Check Codex distribution')
    runtime=temp/'runtime'
    runtime.mkdir(exist_ok=True)
    with tarfile.open(pkg) as tar:
        for f in files:
            with tar.extractfile('package/vendor/x86_64-pc-windows-msvc/'+f) as source,(runtime/Path(f).name).open('wb') as dst:
                shutil.copyfileobj(source,dst)
    for f,digest in [('LICENSE','D17F227E4DF5DA1600391338865CE0F3055211760A36688F816941D58232D8DC'),
                     ('NOTICE','9D71575ECFD9A843FC1677B0EFB08053C6BA9FD686A0DE1A6F5382FD3C220915')]:
        src=Path('third_party')/('CODEX-'+f)
        if hashlib.sha256(src.read_bytes()).hexdigest().upper()!=digest:
            raise ValueError('Check '+f)
        shutil.copy2(src,runtime/src.name)
    subprocess.run([sys.executable,'-m','PyInstaller','--onefile','--noconsole','--noupx','--name','AIMCP-Setup',
        '--specpath','private','--distpath','private/dist','--workpath','private/build','--log-level','WARN',
        '--add-data',str(runtime.resolve())+':runtime','--add-data',str(Path('.agents').resolve())+':.agents',
        '--add-data',str(Path('studio.html').resolve())+':.','--add-data',str(Path('LICENSE').resolve())+':.',
        str(Path('studio.py').resolve())],check=True)
    subprocess.run([str(temp/'dist'/'AIMCP-Setup.exe'),'--self-test'],check=True)


if __name__=='__main__':
    try:
        build()
    except Exception as error:
        print('::error::'+type(error).__name__+' '+str(error)[:350],flush=True)
        raise
