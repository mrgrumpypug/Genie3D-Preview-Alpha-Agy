"""Provision attributed downstream QuadWild build without its Blender UI."""
from pathlib import Path,PurePosixPath
import hashlib,io,json,zipfile
from scripts.diagnostics.provision_surface_sources import REPOSITORIES,provision,fetch

REVISION='bf6e72e51d49488565fd2a0ce1ea9ba62176a1e0'
SHA='e27772ec0ef82259c1f66c64f9f224ca4f99a336730e5905661e55d615acae75'
URL='https://github.com/mlstr0m/requad/releases/download/v0.11.3/requad-0.11.3-windows_x64.zip'

if __name__=='__main__':
    base=Path('output/experiments/surface-sources-v2').resolve()
    REPOSITORIES['requad']=('mlstr0m/requad',REVISION);source=provision('requad',base)
    root=base.parent/'requad-v0.11.3'
    if root.exists():
        record=json.loads((root/'UPSTREAM.json').read_text());assert record['archive_sha256']==SHA
        assert all(hashlib.sha256((root/n).read_bytes()).hexdigest()==v for n,v in record['files'].items())
    else:
        archive=fetch(URL)
        if hashlib.sha256(archive).hexdigest()!=SHA:raise ValueError('Downstream archive changed')
        root.mkdir();files={}
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            for entry in zipped.infolist():
                if entry.is_dir():continue
                p=PurePosixPath(entry.filename)
                if p.is_absolute() or '..' in p.parts:raise ValueError('Unsafe release path')
                if p.parts[0]=='engine' and p.parts[1]=='windows-x64':p=PurePosixPath(p.name)
                elif p.parts[0]=='engine' and p.parts[1]=='config':p=PurePosixPath(*p.parts[1:])
                elif p.name not in ('LICENSE','THIRD_PARTY.md','THIRD_PARTY_LICENSES.md'):continue
                dest=root/str(p);dest.parent.mkdir(parents=True,exist_ok=True);data=zipped.read(entry);dest.write_bytes(data)
                files[p.as_posix()]=hashlib.sha256(data).hexdigest()
        record=dict(url=URL,archive_sha256=SHA,source_revision=REVISION,
            provenance='Author ReQuadv0.11.3 engine build; not a Genie source build',files=files)
        (root/'UPSTREAM.json').write_text(json.dumps(record,indent=2))
    print(json.dumps({'root':str(root),'revision':REVISION,'files':len(record['files'])}))
