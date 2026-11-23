"""CPU-only direct cartoon trace evidence; artifacts stay in the chosen local directory."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from PIL import Image, ImageDraw
from genie3d_api.cookie_cutter import read_image, trace_drawing, is_clean_drawing
from genie3d_api import cookie_cutter as tracing


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--image', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--centerlines', action='store_true', help='Keep local source-pixel fidelity evidence')
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    image = read_image(Path(args.image).read_bytes())
    centerlines = []
    original_fitter = tracing.fit_detail_chain
    def capture(chain, closed):
        fitted = original_fitter(chain, closed)
        centerlines.append({'raw': chain, 'fitted': fitted.tolist(), 'closed': closed,
                            'corners': tracing.sharp_corners(fitted, closed)})
        return fitted
    try:
        if args.centerlines:
            tracing.fit_detail_chain = capture
        result = trace_drawing(image)
    finally:
        tracing.fit_detail_chain = original_fitter
    if args.centerlines:
        (output / 'centerlines.json').write_text(json.dumps(centerlines))
    design = {'version': 1, 'name': 'Clean cartoon', 'points': result['points'],
        'curvature': .8, 'cornerPoints': result['corner_points'],
        'settings': {'size': 120, 'height': 16, 'wall': 1.4, 'edge': .6, 'rim': 4},
        'details': {'mode': 'combined', 'width': .8, 'setback': 2, 'relief': 3, 'paths': result['paths']}}
    (output / 'drawing.json').write_text(json.dumps(result))
    (output / 'design.json').write_text(json.dumps(design))
    image.save(output / 'source.png')
    preview = Image.new('RGB', (1536, 768), 'white')
    preview.paste(image, ((768 - image.width) // 2, (768 - image.height) // 2))
    draw = ImageDraw.Draw(preview)
    def points(values): return [(768 + x * .768, y * .768) for x, y in values]
    draw.line(points(result['points'] + [result['points'][0]]), fill='#a56812', width=2)
    for path in result['paths']:
        values = path['points'] + ([path['points'][0]] if path['closed'] else [])
        draw.line(points(values), fill='#0879a3', width=2)
    preview.save(output / 'trace-preview.png')
    report = {'method': 'direct' if is_clean_drawing(image) else 'needs-preparation',
        'strokes': len(result['paths']), 'detail_points': sum(len(p['points']) for p in result['paths']),
        'closed_strokes': sum(p['closed'] for p in result['paths']), 'outline_points': len(result['points'])}
    (output / 'report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report))


if __name__ == '__main__': main()
