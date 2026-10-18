import urllib.request, os, time, ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

os.makedirs('datasets/omr_models', exist_ok=True)
count = 0

print("Starting scraper...")
for i in range(1, 100):
    url = f'https://omr.ldraw.org/files/{i}/download'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=10) as r:
            content_disposition = r.getheader('Content-Disposition')
            filename = f'model_{i}.mpd'
            if content_disposition:
                if 'filename=' in content_disposition:
                    filename = content_disposition.split('filename=')[1].strip('\"\'')
            
            data = r.read()
            if len(data) > 1000:
                with open(os.path.join('datasets/omr_models', filename), 'wb') as f:
                    f.write(data)
                count += 1
                print(f'Downloaded {filename} ({len(data)} bytes)')
    except Exception as e:
        # print(f"Failed {i}: {e}")
        pass
    time.sleep(0.1)

print(f'Total downloaded: {count}')
