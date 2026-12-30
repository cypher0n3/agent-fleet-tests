"""Shared fixtures for the lib tests."""
import sys
from pathlib import Path

# The library is shipped as a folder of scripts, not an installed package, so tests put it on the module path.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "agent-fleet-lib" / "scripts"))
