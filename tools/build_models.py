"""Builds the models in tools/models into assets/models.

python tools/build_models.py            everything
python tools/build_models.py elf        ids starting with "elf"
"""
import importlib
import sys
from pathlib import Path

from models.meshkit import BUILDERS, Model
from models.sculpt import Sculpture

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "assets" / "models"

for file in sorted((ROOT / "models").glob("*.py")):
    importlib.import_module(f"models.{file.stem}")
OUT.mkdir(parents=True, exist_ok=True)
for name, (build, materials) in BUILDERS.items():
    if name.startswith(tuple(sys.argv[1:]) or ""):
        built = Model(name, materials) if materials else Sculpture(name)
        build(built)
        built.save(OUT / f"{name}.glb")
        print("built", name)
