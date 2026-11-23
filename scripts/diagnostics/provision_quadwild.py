"""Pinned upstream layout comparator; published CPU binaries, no paid solver install."""
from pathlib import Path,PurePosixPath
import hashlib
import io
import json
import zipfile
from scripts.diagnostics.provision_surface_sources import REPOSITORIES,provision,fetch

REVISION='eef4fc390f071c4194196b0bea3b6fc243893adf'
ARCHIVE_SHA='006c98d5e52d4992b70e929c5b95237efaa35aae8eb293bb0e6c3b933e569424'
URL='https://github.com/cgg-bern/quadwild-bimdf/releases/download/v0.0.2/windows-binaries.zip'

if __name__=='__main__':
    base=Path('output/experiments/surface-sources-v2').resolve()
    REPOSITORIES['quadwild-bimdf']=('cgg-bern/quadwild-bimdf',REVISION)
    source=provision('quadwild-bimdf',base)
    root=base.parent/'quadwild-bimdf-v0.0.2'
    if root.exists():
        record=json.loads((root/'UPSTREAM.json').read_text())
        assert record['archive_sha256']==ARCHIVE_SHA
        assert all(hashlib.sha256((root/name).read_bytes()).hexdigest()==value for name,value in record['files'].items())
    else:
        archive=fetch(URL)
        if hashlib.sha256(archive).hexdigest()!=ARCHIVE_SHA:raise ValueError('Upstream binary archive changed')
        root.mkdir();files={}
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            for entry in zipped.infolist():
                if entry.is_dir():continue
                path=PurePosixPath(entry.filename)
                if path.is_absolute() or '..' in path.parts:raise ValueError('Unsafe archive path')
                if path.name not in ('quadwild.exe','quad_from_patches.exe','README_release.md') and path.parts[0]!='config':continue
                target=root/str(path);target.parent.mkdir(parents=True,exist_ok=True)
                data=zipped.read(entry);target.write_bytes(data);files[path.as_posix()]=hashlib.sha256(data).hexdigest()
        record=dict(url=URL,archive_sha256=ARCHIVE_SHA,source_tag='v0.0.2',source_revision=REVISION,
            binary_provenance='Published author release; source-to-binary reproducibility not yet established',files=files)
        (root/'UPSTREAM.json').write_text(json.dumps(record,indent=2))
    print(json.dumps({'root':str(root),'source_revision':REVISION,'files':len(record['files'])}))
