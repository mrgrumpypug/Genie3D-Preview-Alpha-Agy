# scripts/safe_omr_downloader.py
# =============================================================================
# LDraw OMR + Parts Library Downloader â€” LOUD, VERBOSE, ZERO SILENT FAILURES
# =============================================================================
print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!", flush=True)
print("!!! STARTING SAFE_OMR_DOWNLOADER â€” TOP OF FILE REACHED !!!", flush=True)
print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!", flush=True)

import os
import sys
import sqlite3
import zipfile
import time
import io
import httpx

# ---------------------------------------------------------------------------
# Paths â€” use dynamic root derived from this file's location
# ---------------------------------------------------------------------------
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR    = os.path.abspath(os.path.join(CURRENT_DIR, ".."))

DB_PATH     = os.path.join(ROOT_DIR, "brickgenius_graph.db")
LDRAW_DIR   = os.path.join(ROOT_DIR, "ldraw")
OMR_RAW_DIR = os.path.join(ROOT_DIR, "datasets", "omr_raw")

os.makedirs(OMR_RAW_DIR, exist_ok=True)
os.makedirs(LDRAW_DIR,   exist_ok=True)

print(f"[INIT] ROOT_DIR    = {ROOT_DIR}",    flush=True)
print(f"[INIT] DB_PATH     = {DB_PATH}",     flush=True)
print(f"[INIT] LDRAW_DIR   = {LDRAW_DIR}",   flush=True)
print(f"[INIT] OMR_RAW_DIR = {OMR_RAW_DIR}", flush=True)

HEADERS = {"User-Agent": "Mozilla/5.0"}


# ---------------------------------------------------------------------------
# 1. Download and extract the official LDraw parts library (complete.zip)
# ---------------------------------------------------------------------------

def download_and_extract_complete_zip():
    zip_url  = "https://library.ldraw.org/library/updates/complete.zip"
    temp_zip = os.path.join(LDRAW_DIR, "complete.zip")

    parts_dir = os.path.join(LDRAW_DIR, "parts")
    if os.path.exists(parts_dir) and len(os.listdir(parts_dir)) > 100:
        print(f"[LDraw] Parts library already present at {parts_dir} "
              f"({len(os.listdir(parts_dir))} files). Skipping complete.zip download.", flush=True)
        return

    print(f"\n[LDraw] >>> Fetching URL: {zip_url}", flush=True)

    # Stream download so we can report progress
    with httpx.stream("GET", zip_url, headers=HEADERS, timeout=120.0, follow_redirects=True) as r:
        print(f"[LDraw]     HTTP status: {r.status_code}", flush=True)
        # Raise loudly on any non-2xx status â€” no silent pass
        r.raise_for_status()

        total  = int(r.headers.get("content-length", 0))
        done   = 0
        block  = 1024 * 1024  # 1 MB chunks

        print(f"[LDraw]     Total size: {total / (1024*1024):.1f} MB", flush=True)
        print(f"[LDraw]     Writing to: {temp_zip}", flush=True)

        with open(temp_zip, "wb") as fh:
            for chunk in r.iter_bytes(chunk_size=block):
                fh.write(chunk)
                done += len(chunk)
                pct = (done / total * 100) if total else 0
                print(
                    f"[LDraw]     Progress: {done/(1024*1024):.1f} MB "
                    f"/ {total/(1024*1024):.1f} MB  ({pct:.1f}%)",
                    end="\r", flush=True,
                )

    on_disk = os.path.getsize(temp_zip)
    print(f"\n[LDraw] Download complete. File on disk: {on_disk:,} bytes", flush=True)

    if on_disk == 0:
        raise RuntimeError(f"Downloaded file is 0 bytes! URL was: {zip_url}")

    print(f"[LDraw] Extracting to {LDRAW_DIR} â€¦", flush=True)
    with zipfile.ZipFile(temp_zip, 'r') as zf:
        members = zf.infolist()
        print(f"[LDraw]   ZIP contains {len(members)} members.", flush=True)
        zf.extractall(LDRAW_DIR)
    print(f"[LDraw] Extraction complete.", flush=True)

    os.remove(temp_zip)
    print(f"[LDraw] Temp zip removed.", flush=True)


# ---------------------------------------------------------------------------
# 2. Download missing OMR model files from Model_Taxonomy
# ---------------------------------------------------------------------------

def download_missing_omr_models():
    print(f"\n[OMR] Checking database: {DB_PATH}", flush=True)

    # Hard crash if the DB doesn't exist â€” no silent return
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"[OMR] FATAL: Database not found at '{DB_PATH}'. "
            "Run mass_omr_ingestion.py first."
        )

    conn   = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Verify table exists
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='Model_Taxonomy'"
    )
    if not cursor.fetchone():
        raise RuntimeError(
            "[OMR] FATAL: Table 'Model_Taxonomy' does not exist in the database. "
            "Run mass_omr_ingestion.py first."
        )

    cursor.execute("""
        SELECT model_name, omr_url
        FROM Model_Taxonomy
        WHERE omr_url IS NOT NULL
          AND (is_downloaded = 0 OR is_downloaded IS NULL)
        ORDER BY model_name ASC
    """)
    missing = cursor.fetchall()

    print(f"[OMR] Found {len(missing)} models with omr_url that are not yet downloaded.",
          flush=True)

    if len(missing) == 0:
        print("[OMR] Nothing to download. All OMR models already marked as downloaded.", flush=True)
        conn.close()
        return

    downloaded_count = 0
    failed_count     = 0

    for i, (model_name, omr_url) in enumerate(missing, 1):
        raw_filename = omr_url.split('/')[-1]
        dest_path    = os.path.join(OMR_RAW_DIR, raw_filename)

        print(f"\n[OMR {i}/{len(missing)}] â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€", flush=True)
        print(f"[OMR {i}] Model  : {model_name}", flush=True)
        print(f"[OMR {i}] URL    : {omr_url}",    flush=True)
        print(f"[OMR {i}] Target : {dest_path}",  flush=True)

        # Polite delay â€” be nice to the LDraw servers
        time.sleep(1.5)

        # --- Perform GET with raise_for_status â€” NO try/except wrapping ------
        print(f"[OMR {i}] Sending GET request â€¦", flush=True)
        response = httpx.get(omr_url, headers=HEADERS, timeout=20, follow_redirects=True)

        print(f"[OMR {i}] HTTP status  : {response.status_code}", flush=True)
        print(f"[OMR {i}] Content-Type : {response.headers.get('content-type', 'unknown')}",
              flush=True)

        # Raises httpx.HTTPStatusError for 4xx/5xx â€” crashes with full traceback
        response.raise_for_status()

        body_bytes = len(response.content)
        print(f"[OMR {i}] Body received: {body_bytes:,} bytes", flush=True)

        if body_bytes == 0:
            raise RuntimeError(
                f"[OMR {i}] Server returned 0 bytes for {omr_url}. Cannot save empty file."
            )

        # --- Write file to disk â€” explicit filepath, explicit write call -----
        filepath = dest_path
        print(f"[OMR {i}] Writing {body_bytes:,} bytes â†’ {filepath}", flush=True)
        with open(filepath, 'wb') as f:
            f.write(response.content)

        written = os.path.getsize(filepath)
        print(f"[OMR {i}] Verified on disk: {written:,} bytes", flush=True)

        if written != body_bytes:
            raise RuntimeError(
                f"[OMR {i}] Size mismatch! Got {body_bytes} bytes but only "
                f"{written} bytes written to disk for {filepath}."
            )

        # --- Mark as downloaded in DB ----------------------------------------
        cursor.execute(
            "UPDATE Model_Taxonomy SET is_downloaded = 1 WHERE model_name = ?",
            (model_name,),
        )
        conn.commit()
        downloaded_count += 1
        print(f"[OMR {i}] âś“ Downloaded and marked in DB.", flush=True)

    conn.close()

    print(f"\n{'='*60}", flush=True)
    print(f"[OMR] DONE. Downloaded: {downloaded_count}  |  Failed: {failed_count}", flush=True)
    print(f"{'='*60}\n", flush=True)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60, flush=True)
    print("   LDraw OMR and Parts Library Safe Ingestion Provisioner", flush=True)
    print("=" * 60, flush=True)

    download_and_extract_complete_zip()
    download_missing_omr_models()

    print("\n[DONE] safe_omr_downloader.py finished successfully.", flush=True)

