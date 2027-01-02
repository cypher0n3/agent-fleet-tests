"""Guard: kind names a file format, and herdr_kind is the one other kind field (R-LIB-015).

A contract field named kind is a file format from the closed list. herdr_kind is the harness field that
maps to herdr's program switch. Any other field whose name ends in kind is a category named with the
wrong word.
"""

import ast
import importlib
from pathlib import Path

ids = importlib.import_module("agent_fleet_lib.ids")
closed_lists = importlib.import_module("agent_fleet_lib.closed_lists")

ROOT = Path(__file__).resolve().parents[2]


def _strings(node):
    """Yield the string constants under an annotation."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.value
        return
    for child in ast.iter_child_nodes(node):
        yield from _strings(child)


def kind_problems(tree):
    """Return problem labels and the file-format values declared as kind."""
    problems = []
    found = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        for statement in node.body:
            if not isinstance(statement, ast.AnnAssign) or not isinstance(statement.target, ast.Name):
                continue
            name = statement.target.id
            if name == "herdr_kind":
                continue
            label = f"{node.name}.{name}"
            if name != "kind":
                if name.endswith("kind"):
                    problems.append(label)
                continue
            literals = list(_strings(statement.annotation))
            if not literals or any(not item.startswith("agent-fleet-") for item in literals):
                problems.append(label)
                continue
            found.update(literals)
    return problems, found


def test_contract_kind_fields_are_file_formats():
    """R-LIB-015: every contract kind is a closed file format, and herdr_kind is the only other kind field."""
    problems = []
    found = set()
    for path in sorted((ROOT / "contracts").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path.name))
        file_problems, file_found = kind_problems(tree)
        problems.extend(file_problems)
        found.update(file_found)
    assert not problems
    assert found == set(closed_lists.KINDS)


def test_a_decision_card_category_field_is_type():
    """R-LIB-015: a decision card has type and does not have kind."""
    tree = ast.parse((ROOT / "contracts" / "decision_log.py").read_text(encoding="utf-8"))
    card = next(node for node in ast.walk(tree) if isinstance(node, ast.ClassDef) and node.name == "Card")
    names = [
        statement.target.id for statement in card.body
        if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name)]
    assert "type" in names
    assert "kind" not in names


def test_herdr_program_switch_is_kind_and_the_reference_says_so():
    """R-LIB-015: herdr names an agent program with --kind, and the safe-send reference says so."""
    assert ids.herdr_program_switch() == "--kind"
    text = (ROOT / "herdr" / "references" / "safe-send.md").read_text(encoding="utf-8")
    assert "--kind" in text


def test_kind_guard_reports_a_category_named_kind():
    """R-LIB-015: a kind field that is not a file format, and any other *_kind field, are reported."""
    category = ast.parse("class Card:\n    kind: Literal['decision']\n")
    problems, found = kind_problems(category)
    assert problems == ["Card.kind"]
    assert found == set()
    bare = ast.parse("class Card:\n    kind: str\n")
    assert kind_problems(bare)[0] == ["Card.kind"]
    other = ast.parse("class Card:\n    card_kind: str\n")
    assert kind_problems(other)[0] == ["Card.card_kind"]
    allowed = ast.parse(
        "class Harness:\n    herdr_kind: str | None\n    kind: Literal['agent-fleet-harnesses']\n")
    assert kind_problems(allowed) == ([], {"agent-fleet-harnesses"})
