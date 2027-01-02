"""Shared fixtures for the herdr tests."""
import sys
from pathlib import Path

# The skill ships as a folder of scripts, not an installed package, so tests put it on the module path.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "herdr" / "scripts"))
