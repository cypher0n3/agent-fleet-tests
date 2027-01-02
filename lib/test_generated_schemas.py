"""Every generated schema file loads under the YAML subset reader and matches its Pydantic model.

Spec: docs/specs/agent-fleet-lib.md, YAML Lite and Schema Lite: a quoted scalar ends on its own line, so the
generator, scripts/gen_schemas.py, may not write a multi-line quoted scalar.
"""

import json
import subprocess
from pathlib import Path

import pytest

from agent_fleet_lib import yaml_subset

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "agent-fleet-lib" / "assets" / "schemas.yaml"

# Runs in uv with pydantic and pyyaml, which the test environment does not hold.
DUMP_MODEL_SCHEMAS = """
import json, sys
sys.path.insert(0, "scripts")
import gen_schemas, yaml
index = yaml.safe_load(open("agent-fleet-lib/assets/schemas.yaml", encoding="utf-8"))
out = {}
for entry in index["schemas"]:
    model = gen_schemas.load_model(entry["model"])
    out[entry["path"]] = model.model_json_schema(by_alias=True, schema_generator=gen_schemas.SubsetSchema)
json.dump(out, sys.stdout)
"""


@pytest.fixture(name="model_schemas", scope="module")
def _model_schemas():
    """Return each indexed schema path mapped to the schema its Pydantic model generates."""
    done = subprocess.run(["uv", "run", "--no-project", "--with", "pyyaml", "--with", "pydantic", "python3", "-c",
                           DUMP_MODEL_SCHEMAS], cwd=ROOT, capture_output=True, text=True, check=False, timeout=120)
    assert not done.returncode, done.stderr
    return json.loads(done.stdout)


def _indexed_paths():
    """Return the schema paths the index lists."""
    index = yaml_subset.load(INDEX.read_text(encoding="utf-8"))
    return [entry["path"] for entry in index["schemas"]]


@pytest.mark.parametrize("path", _indexed_paths())
def test_generated_schema_loads_and_equals_its_model_schema(path, model_schemas):
    """The reader accepts the generated file, and what it reads is the model's schema."""
    loaded = yaml_subset.load((ROOT / path).read_text(encoding="utf-8"))
    expected = model_schemas[path]
    expected.pop("$schema", None)
    loaded_copy = json.loads(json.dumps(loaded))
    loaded_copy.pop("$schema", None)
    assert loaded_copy == expected
