"""Rebuild the offline visit, the GLB scene and the Gaussian splats."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
for stage in ("prepare", "rectify", "materials", "scene", "splats"):
    subprocess.run([sys.executable, root / "src" / f"{stage}.py"], cwd=root, check=True)
subprocess.run(["npm", "run", "bundle"], cwd=root, check=True)
subprocess.run([sys.executable, root / "src" / "build.py"], cwd=root, check=True)
