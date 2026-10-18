# config.py
import os

# Keep credentials outside source control.
REBRICKABLE_API_KEY = os.environ.get("REBRICKABLE_API_KEY", "")

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)
