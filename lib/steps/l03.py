"""Steps for the YAML subset reader (R-LIB-050, R-LIB-052).

The scenarios live in features/lib/repair_yaml_locks.feature. Dump and round-trip scenarios belong to L04.
"""

import re
from pathlib import Path

from pytest_bdd import given, parsers, then, when

from agent_fleet_lib import yaml_subset as yaml

_IMPORT = re.compile(r"(?m)^\s*(?:from|import)\s+([A-Za-z_][\w.]*)")
_PACKAGES = {"yaml", "ruamel", "jsonschema", "strictyaml", "oyaml"}
_CALL = re.compile(r"\b(?:safe_load|safe_dump|unsafe_load|full_load)\s*\(")
_ALLOWED = {"yaml_subset.py", "yaml_scalars.py", "yaml_flow.py", "schema_lite.py"}
_OUTSIDE = {
    "an anchor": "a: 1\n&mark b: 2\n",
    "an alias": "a: 1\nb: *a\n",
    "a tag": "a: 1\nb: !tag x\n",
    "a second document": "a: 1\n---\nb: 2\n",
    "a tab in indentation": "a: 1\n\tb: 2\n",
    "a duplicate key": "a: 1\na: 2\n",
}


def yaml_package_importers(root: Path) -> list[str]:
    """Return the shipped modules that are YAML or schema code, relative to `root`.

    A module counts when it is the in-repository reader or schema validator, or when it imports a YAML or schema
    package or calls one to parse. The reader is `yaml_subset.py` with `yaml_scalars.py` and `yaml_flow.py`.
    """
    found = []
    for skill in sorted(root.glob("*/SKILL.md")):
        for path in sorted((skill.parent / "scripts").rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            if path.name in _ALLOWED or _imports_yaml(text):
                found.append(path.relative_to(root).as_posix())
    return found


def _imports_yaml(text: str) -> bool:
    """Return whether the source imports a YAML or schema package or calls one to parse."""
    if _CALL.search(text):
        return True
    return any(match.group(1).split(".")[0] in _PACKAGES for match in _IMPORT.finditer(text))


def _load(context):
    """Load the prepared source and keep either the value or the YamlLiteError."""
    try:
        context["result"] = yaml.load(context["source"])
        context["error"] = None
    except yaml.YamlLiteError as error:
        context["result"] = None
        context["error"] = error


@given("a YAML document with a one-line flow sequence")
def given_flow(context):
    """A flow sequence on the first line, which the reader repairs to block style."""
    context["source"] = "items: [one, two]\n"


@given(parsers.parse("a YAML document holding {feature} on line 2"))
def given_outside(context, feature):
    """A document whose second line is outside the subset."""
    context["source"] = _OUTSIDE[feature]


@given("a file of bytes that are not UTF-8 text")
def given_bytes(context):
    """Bytes that are not a UTF-8 document."""
    context["source"] = b"\xff\xfe: not-text"


@given("the shipped source of the suite")
def given_suite(context):
    """The repository that holds the skill folders."""
    context["root"] = Path(__file__).resolve().parents[3]


@when("I load it")
def when_load(context):
    """Load the document."""
    _load(context)


@when("I list the modules that import a YAML or schema package or parse YAML text")
def when_list(context):
    """List the shipped YAML and schema modules."""
    context["found"] = yaml_package_importers(context["root"])


@then("the data holds the sequence items")
def then_items(context):
    """The flow sequence was read as its items."""
    assert context["error"] is None
    assert context["result"]["items"] == ["one", "two"]


@then("the repairs list the line of the flow collection")
def then_repairs(context):
    """The repaired collection's line is recorded once."""
    assert context["result"].yaml_repairs == [1]


@then("a YamlLiteError names line 2")
def then_line_2(context):
    """The error is a YamlLiteError for line 2."""
    assert isinstance(context["error"], yaml.YamlLiteError)
    assert context["error"].line == 2


@then("a YamlLiteError is raised")
def then_raised(context):
    """Loading raised YamlLiteError."""
    assert isinstance(context["error"], yaml.YamlLiteError)


@then("the only such code is the in-repository yaml_lite and schema validator")
def then_only_reader(context):
    """Nothing outside the reader and the schema validator is YAML or schema code."""
    names = [Path(path).name for path in context["found"]]
    assert set(names) <= _ALLOWED
    assert "yaml_subset.py" in names
