import sys
from pathlib import Path

# Add the project root directory to the python path to ensure src modules can be imported
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.pipeline import run_pipeline

if __name__ == "__main__":
    run_pipeline()
