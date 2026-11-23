"""Read installed Blender's QuadriFlow API without changing a model."""
import json
from pathlib import Path
import sys
import bpy

if __name__ == '__main__':
    output=Path(sys.argv[sys.argv.index('--')+1])
    properties=[]
    for prop in bpy.ops.object.quadriflow_remesh.get_rna_type().properties:
        row=dict(name=prop.identifier,description=prop.description,type=prop.type)
        if hasattr(prop,'default'):row['default']=prop.default
        if prop.type=='ENUM':row['items']=[item.identifier for item in prop.enum_items]
        properties.append(row)
    output.write_text(json.dumps(dict(version=bpy.app.version_string,
        build_hash=bpy.app.build_hash.decode(),properties=properties),indent=2))
