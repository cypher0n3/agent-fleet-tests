"""Guard: no shipped reader applies a pattern match to message text (R-LIB-022)."""

import ast
import importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ("agent-fleet-lib", "agent-fleet", "herdr", "decision-log", "task-management", "work-log")
PATTERN_FUNCS = frozenset({
    "search", "match", "fullmatch", "findall", "finditer", "sub", "subn", "fnmatch", "fnmatchcase"})
errors = importlib.import_module("agent_fleet_lib.errors")
records = importlib.import_module("agent_fleet_lib.records")


def _string(node):
    """Return the string constant of a node, or None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _is_message(node):
    """Return whether the node is message text: a name, attribute, item, or get of `message`."""
    if isinstance(node, ast.Name):
        return node.id == "message"
    if isinstance(node, ast.Attribute):
        return node.attr == "message"
    if isinstance(node, ast.Subscript):
        return _string(node.slice) == "message"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get":
        return any(_string(arg) == "message" for arg in node.args)
    return False


def _is_pattern_call(node):
    """Return whether the call is a pattern function, as an attribute or a bare name."""
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr in PATTERN_FUNCS
    if isinstance(func, ast.Name):
        return func.id in PATTERN_FUNCS
    return False


def message_patterns(path):
    """Return `path:line` for each call that applies a pattern function to message text."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [
        f"{path}:{node.lineno}"
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and _is_pattern_call(node)
        and any(_is_message(arg) for arg in (*node.args, *(item.value for item in node.keywords)))
    ]


def shipped_python():
    """Return the Python files under each skill's scripts folder."""
    files = []
    for name in SKILLS:
        root = ROOT / name / "scripts"
        if root.is_dir():
            files.extend(path for path in root.rglob("*.py") if path.is_file())
    return sorted(files)


def test_no_reader_applies_a_pattern_to_message_text():
    """Shipped code does not pattern-match message text (R-LIB-022)."""
    assert "session_pending" in errors.BY_CODE
    assert callable(records.service_log_line)
    assert [hit for path in shipped_python() for hit in message_patterns(path)] == []


def test_the_guard_flags_a_pattern_applied_to_message_text(tmp_path):
    """The guard reports each form of pattern match on message text and ignores the other calls."""
    sample = tmp_path / "reader.py"
    sample.write_text(
        "def read(message, record, line, pattern):\n"
        "    re.search('a', message)\n"
        "    re.match('b', record['message'])\n"
        "    re.findall('c', record.message)\n"
        "    pattern.search(line.get('message'))\n"
        "    fnmatch.fnmatch(message, 'e')\n"
        "    search(message)\n"
        "    re.search('f', record['code'])\n"
        "    message.endswith('z')\n",
        encoding="utf-8")
    found = message_patterns(sample)
    assert sorted(found) == [f"{sample}:{number}" for number in range(2, 8)]


def test_the_guard_ignores_a_pattern_on_other_text(tmp_path):
    """A pattern on text that is not a message is not the guarded case."""
    sample = tmp_path / "other.py"
    sample.write_text("def read(text):\n    return re.search('x', text)\n", encoding="utf-8")
    assert message_patterns(sample) == []
