"""Install only the hash-pinned local planner authorized for Auto prompts."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from genie3d_api.prompt_planner_runtime import install

if __name__ == '__main__':
    print(json.dumps(install(report=lambda message: print(message, flush=True))), flush=True)
