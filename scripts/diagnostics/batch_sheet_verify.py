"""Opt-in local supplied-sheet check using the live API's hardware reservation."""
import argparse
import base64
import io
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import requests
import numpy as np
from PIL import Image, ImageDraw
from genie3d_api.batch_sheets import regions_from_mask

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--inputs', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--cached-layout')
    parser.add_argument('--extract', action='store_true')
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    report = []
    cached = json.loads((Path(args.cached_layout) / 'report.json').read_text()) if args.cached_layout else None
    for source in sorted(Path(args.inputs).glob('*.jpg')):
        if cached is not None:
            boxes = next(item['regions'] for item in cached if item['file'] == source.name)
        else:
            boxes = None
        if boxes is not None and args.extract:
            with Image.open(source) as original:
                tiles = []
                for index, box in enumerate(boxes):
                    crop = original.crop(box).convert('RGBA')
                    data = io.BytesIO(); crop.save(data, format='PNG')
                    response = requests.post('http://127.0.0.1:8765/segment_sam2',
                        files={'image': ('crop.png', data.getvalue(), 'image/png')},
                        data={'engine_id': 'birefnet_general', 'min_island_area': '2000',
                              'precache_interactive': 'false'}, timeout=240)
                    response.raise_for_status()
                    result = response.json()
                    if result.get('fallback'): raise RuntimeError('Extraction fallback')
                    selected = Image.open(io.BytesIO(base64.b64decode(result['rgba_b64']))).convert('RGBA')
                    if not selected.getchannel('A').getbbox(): raise RuntimeError('Empty subject')
                    crop.save(output / f'{source.stem}-{index+1}-source.png')
                    selected.save(output / f'{source.stem}-{index+1}-subject.png')
                    selected.thumbnail((220, 250)); tile = Image.new('RGB', (240,280), '#666666')
                    tile.paste(selected, ((240-selected.width)//2, 10), selected)
                    ImageDraw.Draw(tile).text((10,262), str(index+1), fill='white'); tiles.append(tile)
                    print(source.name, 'cutout', index+1, flush=True)
                contact = Image.new('RGB', (240*min(5,len(tiles)), 280*((len(tiles)+4)//5)), '#333333')
                for index, tile in enumerate(tiles): contact.paste(tile, ((index%5)*240,(index//5)*280))
                contact.save(output / (source.stem + '-cutouts.jpg'))
            continue
        with source.open('rb') as stream:
            response = requests.post('http://127.0.0.1:8765/segment_sam2',
                files={'image': (source.name, stream, 'image/jpeg')},
                data={'engine_id': 'birefnet_general', 'min_island_area': '0',
                      'fill_cavities': 'false', 'smooth_boundaries': 'false',
                      'precache_interactive': 'false'}, timeout=240)
        response.raise_for_status()
        result = response.json()
        if result.get('fallback'):
            raise RuntimeError('Neural segmentation fell back: ' + str(result.get('error')))
        mask = Image.open(io.BytesIO(base64.b64decode(result['rgba_b64']))).convert('RGBA')
        mask.save(output / (source.stem + '-mask.png'))
        boxes = regions_from_mask(np.asarray(mask)[:, :, 3], mask.size)
        preview = Image.open(source).convert('RGB')
        draw = ImageDraw.Draw(preview)
        for i, box in enumerate(boxes):
            draw.rectangle(box, outline='red', width=3)
            draw.text((box[0]+4, box[1]+4), str(i+1), fill='yellow')
        preview.save(output / (source.stem + '-regions.jpg'))
        report.append({'file': source.name, 'regions': boxes, 'count': len(boxes)})
        print(source.name, len(boxes), flush=True)
        (output / 'report.json').write_text(json.dumps(report, indent=2))
