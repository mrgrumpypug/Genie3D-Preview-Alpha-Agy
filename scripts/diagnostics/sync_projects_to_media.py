import zipfile, os, re
from pathlib import Path

def sync_projects_to_media():
    media_dir = Path("output/media_library")
    media_dir.mkdir(parents=True, exist_ok=True)
    projects_dir = Path.home() / "Documents" / "Genie 3D" / "Projects"
    if not projects_dir.is_dir():
        return 0

    synced = 0
    for project_path in projects_dir.glob("*.genie3d"):
        try:
            with zipfile.ZipFile(project_path) as archive:
                namelist = archive.namelist()
                safe_stem = re.sub(r'[<>:"/\\|?*\s]+', '_', project_path.stem)
                for entry in namelist:
                    if entry.startswith("source/original"):
                        ext = Path(entry).suffix or ".png"
                        dest = media_dir / f"{safe_stem}_source{ext}"
                        if not dest.exists():
                            dest.write_bytes(archive.read(entry))
                            synced += 1
                    elif entry.startswith("concepts/") and entry.endswith("/image.png"):
                        parts = entry.split("/")
                        cname = parts[1] if len(parts) > 2 else "concept"
                        dest = media_dir / f"{safe_stem}_{cname}.png"
                        if not dest.exists():
                            dest.write_bytes(archive.read(entry))
                            synced += 1
                    elif entry.startswith("multi/") and any(entry.endswith(x) for x in (".png", ".jpg", ".jpeg")):
                        fname = Path(entry).name
                        dest = media_dir / f"{safe_stem}_{fname}"
                        if not dest.exists():
                            dest.write_bytes(archive.read(entry))
                            synced += 1
        except Exception:
            continue
    return synced

if __name__ == "__main__":
    count = sync_projects_to_media()
    total = len(list(Path("output/media_library").glob("*.*")))
    print(f"Synced {count} images from projects. Total in media_library: {total}")
