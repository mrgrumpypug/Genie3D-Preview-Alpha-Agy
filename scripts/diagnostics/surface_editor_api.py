"""Dedicated CPU-only real surface routes for browser qualification; no main API restart."""
import argparse
import json
from pathlib import Path
import socket
from fastapi import FastAPI
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from genie3d_api.surfaces.routes import router
from genie3d_api.surfaces.document import tessellate
from genie3d_api.surfaces.reconstruction import analytic_document,document

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--input');parser.add_argument('--project',action='store_true');args=parser.parse_args()
    root=Path(args.output)
    doc=analytic_document({'kind':'sphere','center':[0,0,0],'radius':1.})
    data=tessellate(doc).export(file_type='glb')
    if args.input:
        from genie3d_api.surfaces.document import load_mesh,METADATA_KEY
        data=Path(args.input).read_bytes();doc=load_mesh(data).metadata[METADATA_KEY]
    (root/'fixture.glb').write_bytes(data)
    (root/'fixture-document.json').write_text(json.dumps(doc))
    app=FastAPI();app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['*'],allow_headers=['*'])
    app.include_router(router)
    if args.project:
        from genie3d_api.server import app as application
        for route in application.routes:
            if getattr(route,'path','') in ('/project/format','/project/save','/project/load','/project/asset'):
                app.router.routes.append(route)
    @app.get('/fixture.glb')
    def fixture():return Response(data,media_type='model/gltf-binary')
    @app.get('/corner-fixture')
    def corner_fixture():
        lens=document();lookup={}
        for side in (1,-1):
            grid=[]
            for i in range(3):
                row=[]
                for j in range(3):
                    boundary=i in (0,2) or j in (0,2);key=(i,j) if boundary else (side,i,j)
                    if key not in lookup:
                        lookup[key]=len(lens['points']);lens['points'].append([i/2,j/2,0 if boundary else side])
                    row.append(lookup[key])
                grid.append(row)
            lens['patches'].append({'id':str(side),'controls':grid,'weights':[[1]*3 for _ in range(3)],
                'knots_u':[0]*3+[1]*3,'knots_v':[0]*3+[1]*3,'orientation':side})
        return lens
    sock=socket.socket();sock.bind(('127.0.0.1',0))
    (root/'server.json').write_text(json.dumps({'port':sock.getsockname()[1]}))
    uvicorn.Server(uvicorn.Config(app,log_level='warning')).run(sockets=[sock])
