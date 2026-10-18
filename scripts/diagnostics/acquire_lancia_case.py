"""Collect the explicitly requested public listing photographs for local testing."""
import concurrent.futures
import hashlib
import html
import json
import re
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / 'output/verification/lancia-fulvia-20261017-a'
PAGE = 'https://www.aaaauto.cz/detail/lancia/fulvia/85223'


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main():
    from PIL import Image, ImageDraw
    OUTPUT.mkdir(parents=True, exist_ok=False)
    document = html.unescape(fetch(PAGE).decode('utf-8'))
    candidates = re.findall(r'https://[^\s"<>\\]*900466653[^\s"<>\\]*?\.jpg', document)
    chosen = {}
    for url in candidates:
        match = re.search(r'900466653(?:_(\d+))?_(\d+)x(\d+)x\d+\.jpg', url)
        if not match:
            continue
        image_id = match[1] or '0'
        area = int(match[2]) * int(match[3])
        if image_id not in chosen or area > chosen[image_id][0]:
            chosen[image_id] = (area, url)
    if len(chosen) < 4:
        raise RuntimeError('Listing did not expose enough original gallery image links')

    def download(item):
        image_id, (_, url) = item
        data = fetch(url)
        path = OUTPUT / f'listing-{int(image_id):02}.jpg'
        with path.open('xb') as writer:
            writer.write(data)
        with Image.open(path) as image:
            image.verify()
        return dict(id=image_id, file=path.name, url=url, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        records = sorted(pool.map(download, chosen.items()), key=lambda row: int(row['id']))
    sheet = Image.new('RGB', (1000, ((len(records)+3)//4)*200), '#222222')
    draw = ImageDraw.Draw(sheet)
    for position, row in enumerate(records):
        with Image.open(OUTPUT / row['file']) as source:
            image = source.convert('RGB')
            image.thumbnail((245, 175))
            x, y = (position % 4)*250, (position//4)*200
            sheet.paste(image, (x, y+20))
            draw.text((x+4, y+3), row['file'], fill='white')
    sheet.save(OUTPUT / 'gallery-contact-sheet.jpg')
    (OUTPUT / 'acquisition.json').write_text(json.dumps(dict(source=PAGE, files=records,
        scope='Public listing photos downloaded for user-authorized local model testing; not included in installers.'), indent=2))
    print(json.dumps(dict(status='complete', images=len(records), contact_sheet=str(OUTPUT/'gallery-contact-sheet.jpg'))))


if __name__ == '__main__':
    main()
