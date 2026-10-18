# scripts/ingest_eurobricks.py
# =============================================================================
# EUROBRICKS LDraw MODEL SCRAPER â€” LOUD, VERBOSE, ZERO SILENT FAILURES
# =============================================================================
print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!", flush=True)
print("!!! STARTING EUROBRICKS SCRAPER â€” TOP OF FILE REACHED !!!", flush=True)
print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!", flush=True)

import os
import re
import sys
import zipfile
import io
import asyncio
import sqlite3
import shutil
import httpx
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Path bootstrap
# ---------------------------------------------------------------------------
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR    = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

print(f"[INIT] ROOT_DIR = {ROOT_DIR}", flush=True)

from scripts.batch_ingest_ldr import batch_ingest_datasets

DB_PATH    = os.path.join(ROOT_DIR, "brickgenius_graph.db")
RAW_DIR    = os.path.join(ROOT_DIR, "datasets", "eurobricks_raw")
MODELS_DIR = os.path.join(ROOT_DIR, "datasets", "eurobricks_models")

os.makedirs(RAW_DIR,    exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)

print(f"[INIT] RAW_DIR    = {RAW_DIR}",    flush=True)
print(f"[INIT] MODELS_DIR = {MODELS_DIR}", flush=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Connection": "keep-alive",
}

# ---------------------------------------------------------------------------
# Rebrickable metadata helpers
# ---------------------------------------------------------------------------

def load_rebrickable_cache():
    """Load sets and themes from SQLite for fast lookup."""
    print(f"[DB] Connecting to database: {DB_PATH}", flush=True)
    conn   = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    sets = {}
    cursor.execute("SELECT set_num, name, year, theme_id FROM Rebrickable_Sets")
    for set_num, name, year, theme_id in cursor.fetchall():
        sets[set_num] = {"name": name, "year": year, "theme_id": theme_id}
    print(f"[DB] Loaded {len(sets)} sets from Rebrickable_Sets.", flush=True)

    themes = {}
    cursor.execute("SELECT id, name, parent_id FROM Rebrickable_Themes")
    for tid, name, parent_id in cursor.fetchall():
        themes[tid] = {"name": name, "parent_id": parent_id}
    print(f"[DB] Loaded {len(themes)} themes from Rebrickable_Themes.", flush=True)

    conn.close()
    return sets, themes


def lookup_metadata(filename, sets_cache, themes_cache):
    """Parse set_id from filename and match against Rebrickable metadata."""
    m = re.search(r'\b(\d{3,7})\b', filename)
    if not m:
        return None
    set_id = m.group(1)

    match = None
    for key in [set_id, f"{set_id}-1"]:
        if key in sets_cache:
            match = (key, sets_cache[key])
            break

    if not match:
        for key, val in sets_cache.items():
            if key.startswith(f"{set_id}-"):
                match = (key, val)
                break

    if match:
        set_num, sdata = match
        theme_id      = sdata["theme_id"]
        theme_name    = ""
        subtheme_name = ""

        if theme_id in themes_cache:
            theme_name = themes_cache[theme_id]["name"]
            parent_id  = themes_cache[theme_id]["parent_id"]
            if parent_id in themes_cache:
                subtheme_name = theme_name
                theme_name    = themes_cache[parent_id]["name"]

        return {
            "set_num":  set_id,
            "name":     sdata["name"],
            "year":     sdata["year"],
            "theme":    theme_name,
            "subtheme": subtheme_name,
        }
    return None


def get_standardized_filename(filename, meta):
    """Normalize filename to  #<set> <name> (<year>) ; <theme>.ext"""
    ext = os.path.splitext(filename)[1].lower()
    if not meta:
        m = re.search(r'\b(\d{3,7})\b', filename)
        if m:
            return f"#{m.group(1)} {os.path.splitext(filename)[0]}{ext}"
        return filename

    set_id   = meta["set_num"]
    name     = meta["name"]
    year     = meta["year"]
    theme    = meta["theme"]
    subtheme = meta["subtheme"]

    if theme and subtheme:
        formatted = f"#{set_id} {name} ({year}) ; {theme} - {subtheme}"
    elif theme:
        formatted = f"#{set_id} {name} ({year}) ; {theme}"
    else:
        formatted = f"#{set_id} {name} ({year})"

    for char in ['<', '>', ':', '"', '/', '\\', '|', '?', '*']:
        formatted = formatted.replace(char, '')
    return f"{formatted}{ext}"


# ---------------------------------------------------------------------------
# Core download â€” NO silent failures, raise_for_status enforced
# ---------------------------------------------------------------------------

async def download_file(client: httpx.AsyncClient, url: str, dest_folder: str) -> list:
    """
    Download *url* into *dest_folder*.
    - ZIP files are extracted in-memory via BytesIO; only .mpd/.ldr members are kept.
    - Any non-200 response raises an HTTPStatusError (raise_for_status).
    Returns a list of saved local file paths.
    """
    print(f"\n[DL] >>> Attempting URL: {url}", flush=True)

    # Determine a safe local filename from the URL
    raw_name = url.split("/")[-1].split("?")[0]
    if not raw_name.lower().endswith(('.mpd', '.ldr', '.zip')):
        # Attachment-style URL â€” treat the whole thing as a potential ZIP
        raw_name = "attachment_" + re.sub(r'\W+', '_', url[-40:]) + ".zip"
    print(f"[DL]     Local filename will be: {raw_name}", flush=True)

    # --- Perform the actual HTTP GET ------------------------------------------
    response = await client.get(url, headers=HEADERS, timeout=30.0)
    print(f"[DL]     HTTP status: {response.status_code} | Content-Length header: "
          f"{response.headers.get('content-length', 'unknown')} bytes", flush=True)

    # This will raise httpx.HTTPStatusError for 4xx/5xx â€” NO silent swallowing
    response.raise_for_status()

    content       = response.content
    content_bytes = len(content)
    print(f"[DL]     Actual body received: {content_bytes:,} bytes", flush=True)

    if content_bytes == 0:
        raise RuntimeError(f"Server returned 0 bytes for URL: {url}")

    # --- ZIP: extract on the fly via io.BytesIO --------------------------------
    is_zip = (
        raw_name.lower().endswith('.zip')
        or content[:4] == b'PK\x03\x04'          # ZIP magic bytes
    )

    if is_zip:
        print(f"[DL]     ZIP magic detected â€” extracting .mpd/.ldr members in memory â€¦", flush=True)
        extracted = []
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            members = zf.infolist()
            print(f"[DL]     ZIP contains {len(members)} total members:", flush=True)
            for zi in members:
                print(f"[DL]       â€˘ {zi.filename}  ({zi.file_size:,} bytes)", flush=True)

            for zi in members:
                if zi.filename.lower().endswith(('.mpd', '.ldr')):
                    out_name = os.path.basename(zi.filename)
                    out_path = os.path.join(dest_folder, out_name)
                    data     = zf.read(zi)
                    print(f"[DL]     Extracting: {out_name} â†’ {out_path} "
                          f"({len(data):,} bytes)", flush=True)
                    with open(out_path, 'wb') as fh:
                        fh.write(data)
                    extracted.append(out_path)

        if not extracted:
            print(f"[DL]     WARNING: ZIP had no .mpd/.ldr files inside.", flush=True)
        return extracted

    # --- Plain .mpd / .ldr file ------------------------------------------------
    dest_path = os.path.join(dest_folder, raw_name)
    print(f"[DL]     Writing {content_bytes:,} bytes â†’ {dest_path}", flush=True)
    with open(dest_path, 'wb') as fh:
        fh.write(content)
    print(f"[DL]     âś“ Saved {raw_name}", flush=True)
    return [dest_path]


# ---------------------------------------------------------------------------
# Post-download: standardise filename and copy to MODELS_DIR
# ---------------------------------------------------------------------------

def process_downloaded_file(file_path: str, sets_cache: dict, themes_cache: dict):
    """Standardise filename and register in DB. Crash if anything is wrong."""
    print(f"\n[PROCESS] Processing: {file_path}", flush=True)

    # If it's still a ZIP on disk (shouldn't be after BytesIO path, but guard anyway)
    files_to_process = []
    if file_path.lower().endswith('.zip'):
        print(f"[PROCESS]   Unzipping disk file: {file_path}", flush=True)
        with zipfile.ZipFile(file_path, 'r') as zf:
            for zi in zf.infolist():
                if zi.filename.lower().endswith(('.mpd', '.ldr')):
                    out_name = os.path.basename(zi.filename)
                    out_path = os.path.join(RAW_DIR, out_name)
                    data     = zf.read(zi)
                    print(f"[PROCESS]     Extracting {out_name} ({len(data):,} bytes)", flush=True)
                    with open(out_path, 'wb') as fh:
                        fh.write(data)
                    files_to_process.append(out_path)
    else:
        files_to_process.append(file_path)

    for path in files_to_process:
        base_name   = os.path.basename(path)
        meta        = lookup_metadata(base_name, sets_cache, themes_cache)
        std_name    = get_standardized_filename(base_name, meta)
        target_path = os.path.join(MODELS_DIR, std_name)

        file_size = os.path.getsize(path)
        print(f"[PROCESS]   {base_name} â†’ {std_name}  ({file_size:,} bytes)", flush=True)
        shutil.copy2(path, target_path)
        print(f"[PROCESS]   âś“ Copied to MODELS_DIR", flush=True)

        register_in_taxonomy(std_name, meta)
        print(f"[PROCESS]   âś“ Registered in DB", flush=True)


def register_in_taxonomy(model_name: str, meta):
    conn   = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    if meta:
        set_id     = meta["set_num"]
        clean_name = meta["name"]
        year       = meta["year"]
        theme      = meta["theme"]
        subtheme   = meta["subtheme"]
    else:
        set_id     = None
        clean_name = os.path.splitext(model_name)[0]
        year       = None
        theme      = "Eurobricks"
        subtheme   = None

    cursor.execute("""
        INSERT OR REPLACE INTO Model_Taxonomy (
            model_name, set_id, parent_set_id, clean_name, year, theme, subtheme,
            category_broad, category_medium, category_specific, build_style,
            custom_tags, complexity_score, is_downloaded, omr_available, omr_url,
            source_engine, coordinate_matrix
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        model_name, set_id, None, clean_name, year, theme, subtheme,
        "Other", "Other", "Other", "System",
        "Eurobricks", 0.0, 1, 0, None,
        "EUROBRICKS", "IDENTITY",
    ))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Link extraction — the critical part that was returning empty lists
# ---------------------------------------------------------------------------

def extract_ldraw_links(soup: BeautifulSoup, base_url: str) -> list:
    """
    Parse ALL <a href> tags from the page and collect any that look like
    LDraw model files or Eurobricks attachment links.
    Returns a deduplicated list of absolute URLs.
    """
    found = []
    all_anchors = soup.find_all("a", href=True)
    print(f"[PARSE] Total <a> tags on page: {len(all_anchors)}", flush=True)

    for a in all_anchors:
        href = a["href"].strip()
        if not href:
            continue

        # Make relative URLs absolute
        if href.startswith("//"):
            href = "https:" + href
        elif href.startswith("/"):
            from urllib.parse import urlparse
            parsed = urlparse(base_url)
            href = f"{parsed.scheme}://{parsed.netloc}{href}"

        href_lower = href.lower()

        # 1) Direct file extension match
        if href_lower.endswith(('.mpd', '.ldr', '.zip')):
            print(f"[PARSE]   + Direct extension match: {href}", flush=True)
            found.append(href)
            continue

        # 2) All known Eurobricks attachment URL patterns
        if any(pattern in href_lower for pattern in [
            "storagebackend/attachments",
            "attachment.php",
            "section=attach",
            "attach_id=",
            "/uploads/",
            "?do=download",
            "module=system",
            "app=core",
        ]):
            print(f"[PARSE]   + Attachment URL match: {href}", flush=True)
            found.append(href)

    unique = list(dict.fromkeys(found))  # deduplicate preserving order
    print(f"[PARSE] Extracted {len(unique)} unique download candidates.", flush=True)
    return unique


# ---------------------------------------------------------------------------
# Main scraper loop
# ---------------------------------------------------------------------------

async def scrape_eurobricks(topic_url: str, max_pages: int = 5):
    """Scrape paginated Eurobricks topic and download all LDraw attachments."""
    print(f"\n{'='*60}", flush=True)
    print(f"[SCRAPER] Starting scrape of: {topic_url}", flush=True)
    print(f"[SCRAPER] Max pages: {max_pages}", flush=True)
    print(f"{'='*60}\n", flush=True)

    sets_cache, themes_cache = load_rebrickable_cache()
    total_downloaded = 0

    async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
        current_url = topic_url
        page = 1

        while current_url and page <= max_pages:
            print(f"\n{'-'*60}", flush=True)
            print(f"[PAGE {page}] Fetching: {current_url}", flush=True)

            # ---- Fetch the forum page ----------------------------------------
            response = await client.get(current_url, headers=HEADERS)
            print(f"[PAGE {page}] HTTP {response.status_code} | "
                  f"Body size: {len(response.content):,} bytes", flush=True)

            # Raise loudly on non-200 â€” no silent swallowing
            response.raise_for_status()

            soup  = BeautifulSoup(response.text, "html.parser")
            title = soup.title.string if soup.title else "(no title)"
            print(f"[PAGE {page}] Page title: {title}", flush=True)

            # ---- Extract download links from this page -----------------------
            links = extract_ldraw_links(soup, current_url)
            print(f"[PAGE {page}] Links to download: {len(links)}", flush=True)

            if not links:
                print(f"[PAGE {page}] ! No download links found on this page. "
                      f"Check selectors or login requirement.", flush=True)

            for idx, link in enumerate(links, 1):
                print(f"\n[PAGE {page} / LINK {idx}/{len(links)}] >>> Processing: {link}", flush=True)
                # download_file raises on HTTP error â€” no try/except here
                saved_paths = await download_file(client, link, RAW_DIR)
                for path in saved_paths:
                    process_downloaded_file(path, sets_cache, themes_cache)
                    total_downloaded += 1

            # ---- Pagination --------------------------------------------------
            # IPBoard 4.x: <li class="ipsPagination_next"><a href="...">
            next_li = soup.find("li", class_="ipsPagination_next")
            if next_li:
                next_a = next_li.find("a", href=True)
                if next_a and "disabled" not in next_li.get("class", []):
                    next_href = next_a["href"]
                    print(f"[PAGE {page}] Next page link found: {next_href}", flush=True)
                    current_url = next_href
                    page += 1
                    continue

            # IPBoard 3.x fallback: ?page=N style or /page/N/ path style
            if page == 1:
                # Build a page-2 URL and keep going
                if "?page=" in current_url:
                    current_url = re.sub(r'\?page=\d+', f'?page={page+1}', current_url)
                elif "/page/" in current_url:
                    current_url = re.sub(
                        r'/page/(\d+)',
                        lambda m: f"/page/{int(m.group(1))+1}",
                        current_url,
                    )
                else:
                    current_url = current_url.rstrip("/") + "/page/2/"
                page += 1
            else:
                # Increment whatever page marker is in the URL
                if "/page/" in current_url:
                    current_url = re.sub(
                        r'/page/(\d+)',
                        lambda m: f"/page/{int(m.group(1))+1}",
                        current_url,
                    )
                elif "?page=" in current_url:
                    current_url = re.sub(r'page=\d+', f'page={page+1}', current_url)
                else:
                    print(f"[PAGE {page}] No next-page link and no pagination pattern found. Stopping.", flush=True)
                    break
                page += 1

    print(f"\n{'='*60}", flush=True)
    print(f"[SCRAPER] DONE. Total files downloaded and processed: {total_downloaded}", flush=True)
    print(f"{'='*60}\n", flush=True)
    return total_downloaded


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

async def main():
    default_url = (
        "https://www.eurobricks.com/forum/index.php"
        "?/topic/41226-official-lego-sets-made-in-ldraw/"
    )
    url = sys.argv[1] if len(sys.argv) > 1 else default_url
    print(f"[MAIN] Target URL: {url}", flush=True)

    downloaded = await scrape_eurobricks(url, max_pages=5)

    if downloaded > 0:
        print(f"\n[MAIN] Ingesting {downloaded} new Eurobricks models into database â€¦", flush=True)
        batch_ingest_datasets(
            target_dirs=[MODELS_DIR],
            db_path="brickgenius_graph.db",
            purge=False,
            source_engine="EUROBRICKS",
        )
        print("[MAIN] Ingestion complete.", flush=True)
    else:
        print("[MAIN] No new files were downloaded â€” skipping ingestion.", flush=True)


if __name__ == "__main__":
    asyncio.run(main())

