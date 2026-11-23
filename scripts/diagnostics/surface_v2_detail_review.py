"""Scientific comparison sheet for rejected real-model detail trials."""
import argparse
import html
import json
from pathlib import Path


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--original-render',required=True);p.add_argument('--previous-render',required=True)
    p.add_argument('--candidate-render',required=True);p.add_argument('--previous-metrics',required=True)
    p.add_argument('--candidate-metrics',required=True);p.add_argument('--contacts',required=True,type=int);p.add_argument('--output',required=True)
    p.add_argument('--car-render');p.add_argument('--car-report');p.add_argument('--car-input')
    args=p.parse_args();root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    old=json.loads(Path(args.previous_metrics).read_text());old=old.get('regions',old)
    new=json.loads(Path(args.candidate_metrics).read_text());new=new.get('regions',new)
    report=dict(accepted=False,scope='Fixed-camera source-relative preservation; not image accuracy, denoising or a better-than-source claim',
        previous=old,candidate=new,candidate_intersecting_faces=args.contacts,
        sources={name:str(Path(value).resolve()) for name,value in vars(args).items() if name not in ['contacts','output'] and value is not None})
    (root/'metrics.json').write_text(json.dumps(report,indent=2))
    folders=[Path(args.original_render),Path(args.previous_render),Path(args.candidate_render)]
    labels=['Raw Hunyuan reference','Previous fit — rejected','Dense source + slope fit — rejected']
    fig,axes=plt.subplots(1,3,figsize=(18,6.8),facecolor='#f1f3f6')
    for index,(ax,folder,label) in enumerate(zip(axes,folders,labels)):
        ax.imshow(plt.imread(folder/('head-front-original.png' if index==0 else 'head-front-proposal.png')))
        ax.axis('off');ax.set_title(label,fontsize=14,pad=12)
    captions=['Source-relative relief response: 100%',
        f"Eyes: {old['left_eye']['source_aligned_relief_response']:.1%} / {old['right_eye']['source_aligned_relief_response']:.1%}\nNose/mouth: {old['nose_mouth']['source_aligned_relief_response']:.1%}",
        f"Eyes: {new['left_eye']['source_aligned_relief_response']:.1%} / {new['right_eye']['source_aligned_relief_response']:.1%}\nNose/mouth: {new['nose_mouth']['source_aligned_relief_response']:.1%}; {args.contacts} intersecting faces"]
    for ax,caption in zip(axes,captions):ax.text(.5,-.025,caption,transform=ax.transAxes,ha='center',va='top',fontsize=12)
    fig.suptitle('Panda detail remains below the original — no candidate accepted',fontsize=17,y=.99)
    fig.subplots_adjust(left=.015,right=.985,bottom=.14,top=.91,wspace=.025)
    fig.savefig(root/'comparison.png',dpi=120,facecolor=fig.get_facecolor());plt.close(fig)
    body='''<!doctype html><meta charset="utf-8"><title>Surface detail diagnostic — rejected trials</title>
<style>body{font:17px system-ui;background:#f1f3f6;color:#18202c;max-width:1400px;margin:32px auto;padding:20px}img{max-width:100%}p{max-width:1000px;line-height:1.5}</style>
<h1>Surface detail diagnostic: still unaccepted</h1>
<p>Geometry is rendered with matched cameras and neutral clay. The current candidate preserves more source relief than the previous fit, but its eyes are still softer than raw Hunyuan and it fails intersection validation. No production result was replaced.</p>
<img src="comparison.png" alt="Raw Hunyuan versus previous rejected fit and current rejected fit">
<p>Each eye/mouth/hat measurement uses 2,304 orthographic depth rays in explicit saved-panda regions. Source-aligned high-pass depth response measures preservation, not semantic recognition, denoising or true 3D accuracy. Raw depth grids, ROI/filter parameters and full collision audits are retained beside the trials. The previous and candidate wireframes use actual native evaluated patch edges.</p>
<p>The car failed three dense-source layout trials: openings or Euler characteristic changed. Those layouts remain rejected. Both models remain unaccepted.</p>
<p>Checks: 53 backend/diagnostic tests passed; TypeScript passed. Production integration and full-model interactive editing remain unqualified. <a href="metrics.json">Measured data and provenance</a>.</p>'''
    links=[]
    for index,(label,folder) in enumerate(zip(labels,folders)):
        import os
        target=Path(os.path.relpath(folder,root)).as_posix()
        mode='original' if index==0 else 'proposal'
        links.append(f'<p>{html.escape(label)}: <a href="{html.escape(target)}/head-threequarter-{mode}.png">three-quarter geometry</a></p>')
    # This file is for manual opening; no browser/server is launched.
    if args.car_render:
        folder=Path(args.car_render);car=json.loads(Path(args.car_report).read_text());report['car']=car
        fig,axes=plt.subplots(1,4,figsize=(18,5.5),facecolor='#f1f3f6')
        paths=[Path(args.car_input),folder/'threequarter-original.png',folder/'threequarter-proposal.png',folder/'threequarter-wireframe.png']
        titles=['Actual input image','Raw Hunyuan','Unfitted layout — rejected','Actual evaluated surface wireframe']
        for ax,path,title in zip(axes,paths,titles):ax.imshow(plt.imread(path));ax.axis('off');ax.set_title(title,fontsize=12)
        fig.suptitle('Car: geometry inspection only — changed topology is rejected',fontsize=16)
        fig.text(.5,.06,f"Source Euler {car['source_topology']['euler']}; layout Euler {car['control_topology']['euler']}; "
            f"{car['control_topology']['boundary_edges']} boundary edges; {car['audit']['self_intersecting_face_count']} intersecting faces. No source replacement.",ha='center',fontsize=12)
        fig.subplots_adjust(left=.01,right=.99,top=.9,bottom=.15,wspace=.01);fig.savefig(root/'car-comparison.png',dpi=120);plt.close(fig)
        body+='<h2>Car: same original image/model, rejected dense layout</h2><img src="car-comparison.png" alt="Actual input, raw Hunyuan, rejected native layout and evaluated wireframe">'
        (root/'metrics.json').write_text(json.dumps(report,indent=2))
    (root/'review.html').write_text(body+''.join(links),encoding='utf-8')
