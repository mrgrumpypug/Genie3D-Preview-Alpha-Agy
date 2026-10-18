# scripts/teardown_tkinter.py
import os
import shutil

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))

LEGACY_UI_DIR = os.path.join(ROOT_DIR, "ui", "legacy_tkinter")
os.makedirs(LEGACY_UI_DIR, exist_ok=True)

# 1. Containerize Tkinter spaghetti wrapper
src_tkinter = os.path.join(ROOT_DIR, "frontend_wrapper.py")
dst_tkinter = os.path.join(LEGACY_UI_DIR, "frontend_wrapper.py")

if os.path.exists(src_tkinter):
    print(f"[*] Moving legacy Tkinter frontend: {src_tkinter} -> {dst_tkinter}")
    shutil.move(src_tkinter, dst_tkinter)
    print("[+] Successfully containerized legacy Tkinter UI code.")
else:
    print("[*] Legacy Tkinter frontend already containerized or not found.")

# 2. Establish run_backend.py in project root
run_backend_path = os.path.join(ROOT_DIR, "run_backend.py")
run_backend_content = """# run_backend.py
import os
import sys
import uvicorn

# Inject paths
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

if __name__ == "__main__":
    print("[BrickGenius Core] Initializing decoupled FastAPI API Daemon...")
    uvicorn.run("ui.api_server:app", host="127.0.0.1", port=8000, reload=False, log_level="info")
"""

with open(run_backend_path, "w", encoding="utf-8") as f:
    f.write(run_backend_content)
print(f"[+] Established API Bridge launch script at {run_backend_path}")

print("[SUCCESS] Legacy Tkinter UI teardown completed.")
