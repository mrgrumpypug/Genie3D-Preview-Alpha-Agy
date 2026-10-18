# scripts/download_missing_parts.py
import os
import sys
import json
import urllib.request
import urllib.parse
import urllib.error
import time

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))

REPORT_PATH = os.path.join(ROOT_DIR, "datasets", "missing_parts_report.json")
LDRAW_DIR = os.path.join(ROOT_DIR, "ldraw")

# Standard LDraw libraries and LSynth GitHub mirror
BASE_OFFICIAL = "https://library.ldraw.org/library/official"
BASE_UNOFFICIAL = "https://library.ldraw.org/library/unofficial"
BASE_LSYNTH = "https://raw.githubusercontent.com/deeice/lsynth/master"

LDRAW_RATE_LIMITED = False

def download_part(part_name: str) -> bool:
    global LDRAW_RATE_LIMITED
    part_name_clean = part_name.strip().replace('\\', '/')
    
    # Do not download models or assemblies from the parts library
    if part_name_clean.lower().endswith(('.ldr', '.mpd')):
        return False
        
    # Target path determines destination directory
    is_primitive = False
    if part_name_clean.startswith('p/') or part_name_clean.startswith('48/') or part_name_clean.startswith('8/'):
        is_primitive = True
        dest_path = os.path.join(LDRAW_DIR, "p", part_name_clean.replace('p/', ''))
    else:
        dest_path = os.path.join(LDRAW_DIR, "parts", part_name_clean.replace('parts/', ''))
        
    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 0:
        return True

    # Candidate URLs to try
    candidates = []
    
    # If the user specified a prefix, preserve it or strip it for matching URL routes
    pure_name = part_name_clean.split('/')[-1]
    
    # URL encode filename to prevent space errors
    encoded_name = urllib.parse.quote(pure_name)
    
    is_lsynth_part = pure_name.lower().startswith('ls')
    
    if is_primitive:
        if is_lsynth_part:
            candidates.append(f"{BASE_LSYNTH}/p/{encoded_name}")
        candidates.extend([
            f"{BASE_OFFICIAL}/p/{encoded_name}",
            f"{BASE_UNOFFICIAL}/p/{encoded_name}",
            f"{BASE_UNOFFICIAL}/p/48/{encoded_name}",
            f"{BASE_UNOFFICIAL}/p/8/{encoded_name}"
        ])
        if not is_lsynth_part:
            candidates.append(f"{BASE_LSYNTH}/p/{encoded_name}")
    else:
        if is_lsynth_part:
            candidates.append(f"{BASE_LSYNTH}/parts/{encoded_name}")
        candidates.extend([
            f"{BASE_OFFICIAL}/parts/{encoded_name}",
            f"{BASE_UNOFFICIAL}/parts/{encoded_name}",
            f"{BASE_UNOFFICIAL}/parts/s/{encoded_name}",
            f"{BASE_OFFICIAL}/parts/s/{encoded_name}"
        ])
        if not is_lsynth_part:
            candidates.append(f"{BASE_LSYNTH}/parts/{encoded_name}")

    for url in candidates:
        if "ldraw.org" in url and LDRAW_RATE_LIMITED:
            continue

        # Polite base delay
        if "ldraw.org" in url:
            time.sleep(1.2)
        else:
            time.sleep(0.15)

        # Exponential backoff retry loop for 429
        max_retries = 4
        backoff = 5.0
        for attempt in range(max_retries):
            try:
                req = urllib.request.Request(
                    url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
                    }
                )
                with urllib.request.urlopen(req, timeout=8) as response:
                    content = response.read()
                    if len(content) > 10:
                        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                        with open(dest_path, "wb") as f:
                            f.write(content)
                        print(f"  [+] Downloaded {part_name_clean} from {url}", flush=True)
                        return True
                break  # got response, move to next candidate
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    wait = backoff * (2 ** attempt)
                    print(f"  [!] HTTP 429 on {url} (attempt {attempt+1}/{max_retries}). Waiting {wait:.0f}s...", flush=True)
                    time.sleep(wait)
                    if attempt == max_retries - 1:
                        # Give up on ldraw.org entirely for this session
                        LDRAW_RATE_LIMITED = True
                        print(f"  [!] Max retries reached. Disabling library.ldraw.org for remaining parts.", flush=True)
                elif e.code == 404:
                    # Try unofficial mirror if official 404'd
                    if BASE_OFFICIAL in url and BASE_UNOFFICIAL not in url:
                        fallback_url = url.replace(BASE_OFFICIAL, BASE_UNOFFICIAL)
                        try:
                            req2 = urllib.request.Request(
                                fallback_url,
                                headers={"User-Agent": "Mozilla/5.0"}
                            )
                            with urllib.request.urlopen(req2, timeout=8) as r2:
                                content2 = r2.read()
                                if len(content2) > 10:
                                    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                                    with open(dest_path, "wb") as f:
                                        f.write(content2)
                                    print(f"  [+] Downloaded {part_name_clean} via unofficial fallback", flush=True)
                                    return True
                        except Exception:
                            pass
                    break  # 404 is definitive — move to next candidate
                else:
                    print(f"  [!] HTTP {e.code} for {url}", flush=True)
                    break
            except Exception as e:
                print(f"  [!] Failed to connect to {url}: {e}", flush=True)
                break

    return False

def main():
    print("=" * 60)
    print("  LDraw Missing Parts Downloader & Catalog Auditor")
    print("=" * 60)
    
    if not os.path.exists(REPORT_PATH):
        print(f"[-] Missing parts report not found at {REPORT_PATH}. Running audit first...")
        from src.backend.generative_assembly.parts_audit import audit_omr_dataset
        audit_omr_dataset()
        
    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        report = json.load(f)
        
    # Get all unique missing parts from the report
    missing_parts = []
    
    # 1. From top_missing_parts
    for item in report.get("top_missing_parts", []):
        missing_parts.append(item["part"])
        
    # 2. From individual models
    for m, info in report.get("models", {}).items():
        for p in info.get("missing_parts_list", []):
            if p not in missing_parts:
                missing_parts.append(p)
                
    missing_parts = sorted(list(set(missing_parts)))
    print(f"[*] Audited OMR dataset: found {len(missing_parts)} unique missing parts.")
    
    from concurrent.futures import ThreadPoolExecutor, as_completed
    
    downloaded_count = 0
    failed_list = []
    
    # Throttled to 2 workers to avoid 429 rate-limiting from library.ldraw.org
    print(f"Starting sequential/throttled check/download for {len(missing_parts)} parts using 2 threads...", flush=True)
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = {executor.submit(download_part, part): part for part in missing_parts}
        for idx, future in enumerate(as_completed(futures), 1):
            part = futures[future]
            try:
                success = future.result()
                if success:
                    downloaded_count += 1
                    print(f"[{idx}/{len(missing_parts)}] Checked {part}: DOWNLOADED/RESOLVED", flush=True)
                else:
                    failed_list.append(part)
                    print(f"[{idx}/{len(missing_parts)}] Checked {part}: NOT FOUND/SKIPPED", flush=True)
            except Exception as e:
                failed_list.append(part)
                print(f"[{idx}/{len(missing_parts)}] Checked {part}: ERROR: {e}", flush=True)
            
    # Save the list of remaining missing pieces for future reference
    remaining_report_path = os.path.join(ROOT_DIR, "datasets", "missing_pieces_unresolved.json")
    with open(remaining_report_path, "w", encoding="utf-8") as f:
        json.dump({
            "total_unresolved": len(failed_list),
            "unresolved_parts": failed_list
        }, f, indent=2)
        
    print(f"\n=======================================================")
    print(f"            MISSING PARTS DOWNLOAD SUMMARY             ")
    print(f"=======================================================")
    print(f"Total Unique Missing Parts:  {len(missing_parts)}")
    print(f"Successfully Fetched:        {downloaded_count}")
    print(f"Unresolved (Missing Online): {len(failed_list)}")
    print(f"Saved Unresolved list to:    {remaining_report_path}")
    print(f"=======================================================\n")

if __name__ == "__main__":
    main()
