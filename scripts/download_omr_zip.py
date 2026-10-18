"""
Scrape and download ALL .mpd model files from the LDraw OMR (Official Model Repository).
Source: https://library.ldraw.org/omr/sets

Strategy:
1. Paginate through the sets list (25 per page, ~59 pages) to collect all set IDs
2. Visit each set's detail page to find download links  
3. Download all .mpd files, skipping any we already have
"""
import os
import sys
import re
import time
import urllib.request
import urllib.error
import json

DEST_DIR = os.path.join("c:\\BrickGenius", "datasets", "omr_raw")
EXISTING_MODELS_DIR = os.path.join("c:\\BrickGenius", "datasets", "omr_models")
BASE_URL = "https://library.ldraw.org"
SETS_URL = f"{BASE_URL}/omr/sets"

# Rate limiting: be polite to the LDraw server
REQUEST_DELAY = 0.3  # seconds between requests
MAX_RETRIES = 3
RECORDS_PER_PAGE = 25

os.makedirs(DEST_DIR, exist_ok=True)

def fetch_page(url, retries=MAX_RETRIES):
    """Fetch a URL with retry logic and rate limiting."""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "BrickGenius/1.0 (LDraw model scraper for educational LEGO project)",
                "Accept": "text/html,application/xhtml+xml"
            })
            response = urllib.request.urlopen(req, timeout=30)
            time.sleep(REQUEST_DELAY)
            return response.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
            print(f"  [!] Attempt {attempt+1}/{retries} failed for {url}: {e}")
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
            else:
                return None

def extract_set_ids_from_page(html):
    """Extract set detail page IDs from a sets list HTML page."""
    pattern = re.compile(r'href="' + re.escape(BASE_URL) + r'/omr/sets/(\d+)"')
    ids = set(pattern.findall(html))
    return list(ids)

def extract_download_links(html):
    """Extract .mpd download links from a set detail page."""
    pattern = re.compile(r'href="(' + re.escape(BASE_URL) + r'/library/omr/[^"]+\.mpd)"')
    return list(set(pattern.findall(html)))

def get_total_results(html):
    """Extract total results count from the Livewire table status."""
    # Pattern: "1470 results" in the aria status div
    pattern = re.compile(r'(\d+)\s+results')
    match = pattern.search(html)
    if match:
        return int(match.group(1))
    return None

def get_existing_filenames():
    """Get set of filenames we already have in omr_models and omr_raw."""
    existing = set()
    for d in [EXISTING_MODELS_DIR, DEST_DIR]:
        if os.path.exists(d):
            for root, _, files in os.walk(d):
                for f in files:
                    if f.lower().endswith(('.mpd', '.ldr', '.dat')):
                        existing.add(f.lower())
    return existing

def main():
    print("=" * 60)
    print("  LDraw OMR Mass Model Downloader")
    print("=" * 60)
    
    existing = get_existing_filenames()
    print(f"[*] Found {len(existing)} existing model files locally.")
    
    # Step 1: Collect all set IDs from paginated listing
    print(f"\n[*] Step 1: Collecting set IDs from {SETS_URL}...")
    all_set_ids = set()
    
    # Fetch first page to determine total results
    html = fetch_page(SETS_URL)
    if not html:
        print("[!] ERROR: Could not fetch sets list. Aborting.")
        sys.exit(1)
    
    page_ids = extract_set_ids_from_page(html)
    all_set_ids.update(page_ids)
    
    total_results = get_total_results(html)
    if total_results:
        total_pages = (total_results + RECORDS_PER_PAGE - 1) // RECORDS_PER_PAGE
        print(f"    Page 1: found {len(page_ids)} sets ({total_results} total results, {total_pages} pages)")
    else:
        # Fallback: estimate based on known count
        total_pages = 59  # 1470 / 25 = 58.8 -> 59
        print(f"    Page 1: found {len(page_ids)} sets (using estimated {total_pages} pages)")
    
    # Paginate through remaining pages using ?page=N (Livewire URL-synced pagination)
    for page_num in range(2, total_pages + 1):
        page_url = f"{SETS_URL}?page={page_num}"
        html = fetch_page(page_url)
        if html:
            page_ids = extract_set_ids_from_page(html)
            all_set_ids.update(page_ids)
            if page_num % 10 == 0 or page_num <= 3:
                print(f"    Page {page_num}/{total_pages}: found {len(page_ids)} sets (total unique: {len(all_set_ids)})")
        else:
            print(f"    Page {page_num}/{total_pages}: FAILED")
    
    print(f"\n[+] Collected {len(all_set_ids)} unique set IDs across {total_pages} pages.")
    
    if not all_set_ids:
        print("[!] No set IDs found. The page structure may have changed.")
        sys.exit(1)
    
    # Step 2: Visit each set detail page and collect download links
    print(f"\n[*] Step 2: Collecting download links from {len(all_set_ids)} set pages...")
    all_download_links = []
    total_models_found = 0
    
    sorted_ids = sorted(all_set_ids, key=int)
    for i, set_id in enumerate(sorted_ids, 1):
        set_url = f"{BASE_URL}/omr/sets/{set_id}"
        html = fetch_page(set_url)
        if html:
            links = extract_download_links(html)
            total_models_found += len(links)
            
            # Filter out files we already have
            new_links = []
            for link in links:
                filename = link.split("/")[-1]
                if filename.lower() not in existing:
                    new_links.append(link)
            
            all_download_links.extend(new_links)
            
            if i % 100 == 0 or i <= 5 or i == len(sorted_ids):
                print(f"    [{i}/{len(all_set_ids)}] Total models found: {total_models_found}, new to download: {len(all_download_links)}")
        else:
            print(f"    [{i}/{len(all_set_ids)}] Set {set_id}: FAILED to fetch")
    
    print(f"\n[+] Found {total_models_found} total model files, {len(all_download_links)} are new.")
    
    if not all_download_links:
        print("[*] All models already downloaded! Nothing to do.")
        return
    
    # Step 3: Download all new .mpd files
    print(f"\n[*] Step 3: Downloading {len(all_download_links)} model files...")
    downloaded = 0
    failed = 0
    total_bytes = 0
    
    for i, url in enumerate(all_download_links, 1):
        filename = url.split("/")[-1]
        dest_path = os.path.join(DEST_DIR, filename)
        
        if os.path.exists(dest_path):
            continue
        
        for attempt in range(MAX_RETRIES):
            try:
                req = urllib.request.Request(url, headers={
                    "User-Agent": "BrickGenius/1.0"
                })
                response = urllib.request.urlopen(req, timeout=30)
                data = response.read()
                
                with open(dest_path, "wb") as f:
                    f.write(data)
                
                downloaded += 1
                total_bytes += len(data)
                if i % 100 == 0 or i <= 5 or i == len(all_download_links):
                    print(f"    [{i}/{len(all_download_links)}] Downloaded: {filename} ({len(data)} bytes) [Total: {total_bytes/(1024*1024):.1f} MB]")
                
                time.sleep(REQUEST_DELAY)
                break
            except Exception as e:
                if attempt < MAX_RETRIES - 1:
                    time.sleep(2 ** attempt)
                else:
                    print(f"    [{i}/{len(all_download_links)}] FAILED: {filename}: {e}")
                    failed += 1
    
    # Summary
    print(f"\n{'=' * 60}")
    print(f"  Download Complete!")
    print(f"  Downloaded: {downloaded} new model files ({total_bytes/(1024*1024):.1f} MB)")
    print(f"  Failed:     {failed}")
    print(f"  Skipped:    {len(existing)} (already existed)")
    print(f"  Location:   {DEST_DIR}")
    print(f"{'=' * 60}")

    # Save manifest
    manifest = {
        "total_sets_crawled": len(all_set_ids),
        "total_models_found": total_models_found,
        "total_downloads": len(all_download_links),
        "downloaded": downloaded,
        "failed": failed,
        "total_bytes": total_bytes,
        "existing_skipped": len(existing),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    manifest_path = os.path.join(DEST_DIR, "_download_manifest.json")
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"[+] Manifest saved to {manifest_path}")


if __name__ == "__main__":
    main()
