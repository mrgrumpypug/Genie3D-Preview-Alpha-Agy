# scripts/create_backup.py
import os
import shutil

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKUP_DIR = os.path.join(ROOT_DIR, "backups", "pre-phase18")

os.makedirs(BACKUP_DIR, exist_ok=True)

core_files = [
    "ui/api_server.py",
    "scripts/batch_ingest_ldr.py",
    "scripts/LEGO_Builder_DAG_Scraper.py",
    "src/backend/generative_assembly/ldraw_parser.py",
    "src/backend/generative_assembly/parts_audit.py",
    "src/backend/generative_assembly/ldraw_color_registry.py",
    "ARCHITECTURAL_MASTER_DOC.md"
]

print("[*] Initiating backup of core structure...")
for rel_path in core_files:
    src_path = os.path.join(ROOT_DIR, rel_path)
    dst_path = os.path.join(BACKUP_DIR, rel_path)
    
    if os.path.exists(src_path):
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        shutil.copy2(src_path, dst_path)
        print(f"  [+] Backed up: {rel_path} -> backups/pre-phase18/{rel_path}")
    else:
        print(f"  [!] File not found: {rel_path}")

print("[SUCCESS] Core backup complete.")
