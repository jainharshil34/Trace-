"""Allowlisted source submission: never include runtime databases or credentials."""
from pathlib import Path
import hashlib
import json
import zipfile

root=Path(__file__).resolve().parents[1]
out=root/'output';out.mkdir(exist_ok=True)
allowed={'.py','.toml','.lock','.ini','.mako','.ts','.tsx','.css','.html','.json','.md','.sh','.ps1','.bat','.svg','.txt','.pdf'}
excluded={'node_modules','.venv','__pycache__','.git','.tooling','data','dist','test-results','playwright-report','output','.pytest_cache','.ruff_cache','.agents','.codex','.aws'}
files=[]
for folder in ['backend','frontend','scripts','docs']:
 for file in (root/folder).rglob('*'):
  rel=file.relative_to(root)
  if file.is_file() and not set(rel.parts)&excluded and file.suffix in allowed and not file.name.startswith('.env') and not any(word in file.name.lower() for word in ['credential','private-key','secret']):files.append(file)
files += [f for f in root.iterdir() if f.is_file() and f.suffix in {'.md','.bat','.sh','.ps1','.toml'}]
files += list((out/'review').glob('*.json')) + [out/'TRACE_SUBMISSION.pdf']
archive=out/'TRACE_SUBMISSION.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for file in files:
  if file.exists():
   if file.suffix!='.pdf':
    content=file.read_text(encoding='utf-8').replace(str(root),'<WORKSPACE>').replace(root.as_posix(),'<WORKSPACE>').replace('Harshil Jain','USER')
    z.writestr(str(file.relative_to(root)),content.encode('utf-8'))
   else:z.write(file,file.relative_to(root))
with zipfile.ZipFile(archive) as z:
 assert not any(set(Path(n).parts)&excluded-{'output'} for n in z.namelist())
 assert z.testzip() is None
 destination=out/'clean-extracted';destination.mkdir(exist_ok=True);z.extractall(destination)
(out/'PACKAGE_MANIFEST.json').write_text(json.dumps({'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'files':len(files),'zip_integrity':'passed','extraction':'passed','dependency_reinstallation':'See output/review/verification.json for actual clean-copy checks; fresh-OS setup is not certified'},indent=2))
print(archive)
