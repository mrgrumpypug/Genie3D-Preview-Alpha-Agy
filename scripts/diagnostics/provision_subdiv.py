"""Fetch attributed, immutable OpenSubdiv source; no model weights or execution."""
from pathlib import Path
import json
from scripts.diagnostics.provision_surface_sources import REPOSITORIES, provision

REVISION = '1d90921ea32b9dcae31d30b907cbacefc0c616bf'

if __name__ == '__main__':
    REPOSITORIES['opensubdiv'] = ('PixarAnimationStudios/OpenSubdiv', REVISION)
    info = provision('opensubdiv', Path('output/experiments/surface-sources-v2').resolve())
    print(json.dumps({'component':'opensubdiv','revision':info['revision'],'files':len(info['files'])}))
