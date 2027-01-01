"""Guard: no shipped reader applies a pattern match to message text (R-LIB-022)."""

import ast
import importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ("agent-fleet-lib", "agent-fleet", "herdr", "decision-log", "task-management", "work-log")
PATTERN_FUNCS = frozenset({
    "search", "match", "fullmatch", "findall", "finditer", "sub", "subn", "split", "compile", "fnmatch",
    "fnmatchcase", "filter"})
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


def _scope_nodes(scope):
    """Return the nodes of one scope, leaving out the bodies of functions defined inside it."""
    found = []
    pending = list(ast.iter_child_nodes(scope))
    while pending:
        node = pending.pop()
        found.append(node)
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            pending.extend(ast.iter_child_nodes(node))
    return found


def _exception_names(scope):
    """Return the names an `except ... as name` clause binds in the scope."""
    return {node.name for node in _scope_nodes(scope) if isinstance(node, ast.ExceptHandler) and node.name}


def _carries_message(node, tainted, exceptions):
    """Return whether an expression is, wraps, or is built from message text.

    A wrapper (`.lower()`, `str()`, an f-string, `or ""`, concatenation) keeps the text; `str(exc)` of a caught
    exception is its message; a name assigned from such an expression is tainted.
    """
    for part in ast.walk(node):
        if _is_message(part):
            return True
        if isinstance(part, ast.Name) and part.id in tainted:
            return True
        if (isinstance(part, ast.Call) and isinstance(part.func, ast.Name) and part.func.id == "str"
                and any(isinstance(arg, ast.Name) and arg.id in exceptions for arg in part.args)):
            return True
        if (isinstance(part, ast.FormattedValue) and isinstance(part.value, ast.Name)
                and part.value.id in exceptions):
            return True
    return False


def _tainted_names(scope, exceptions):
    """Return the names the scope assigns from message text, following assignments until none is new."""
    tainted = set()
    assigns = [node for node in _scope_nodes(scope)
               if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.NamedExpr)) and node.value]
    changed = True
    while changed:
        changed = False
        for node in assigns:
            if not _carries_message(node.value, tainted, exceptions):
                continue
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                for name in ast.walk(target):
                    if isinstance(name, ast.Name) and name.id not in tainted:
                        tainted.add(name.id)
                        changed = True
    return tainted


def _pattern_names(tree):
    """Return the names that call a pattern function, including `from re import search as s`."""
    names = set(PATTERN_FUNCS)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module in {"re", "fnmatch"}:
            names.update(item.asname for item in node.names if item.asname and item.name in PATTERN_FUNCS)
    return names


def _is_pattern_call(node, names):
    """Return whether the call is a pattern function, as an attribute or a bare (maybe renamed) name."""
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr in PATTERN_FUNCS
    if isinstance(func, ast.Name):
        return func.id in names
    return False


def message_patterns(path):
    """Return `path:line` for each call that applies a pattern function to message text."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = _pattern_names(tree)
    scopes = [tree, *(node for node in ast.walk(tree)
                      if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)))]
    lines = set()
    for scope in scopes:
        exceptions = _exception_names(scope)
        tainted = _tainted_names(scope, exceptions)
        for node in _scope_nodes(scope):
            if isinstance(node, ast.Call) and _is_pattern_call(node, names) and any(
                    _carries_message(arg, tainted, exceptions)
                    for arg in (*node.args, *(item.value for item in node.keywords))):
                lines.add(node.lineno)
    return [f"{path}:{line}" for line in sorted(lines)]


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


def _flagged(tmp_path, source):
    """Return the line numbers the guard reports for a source text."""
    sample = tmp_path / "sample.py"
    sample.write_text(source, encoding="utf-8")
    return [int(hit.rsplit(":", 1)[1]) for hit in message_patterns(sample)]


def test_the_guard_flags_one_step_aliases_and_wrappers(tmp_path):
    """Each way of hiding message text behind a local, a wrapper, a renamed import, or a compile is caught."""
    cases = {
        "local alias": "def f(record):\n    text = record['message']\n    re.search('a', text)\n",
        "alias then alias": "def f(record):\n    a = record.message\n    b = a\n    re.match('a', b)\n",
        "lower": "def f(message):\n    re.search('a', message.lower())\n",
        "str": "def f(message):\n    re.search('a', str(message))\n",
        "f-string": "def f(message):\n    re.search('a', f'x {message}')\n",
        "alias wrapper": "def f(r):\n    t = r['message'].strip()\n    re.search('a', t)\n",
        "str of exception": "def f():\n    try:\n        go()\n    except OSError as exc:\n"
                            "        re.search('a', str(exc))\n",
        "f-string of exception": "def f():\n    try:\n        go()\n    except OSError as exc:\n"
                                 "        re.search('a', f'{exc}')\n",
        "renamed import": "from re import search as s\n\ndef f(message):\n    s('a', message)\n",
        "compile of message": "def f(message):\n    r = re.compile(message)\n",
        "get or empty": "def f(r):\n    re.search('a', r.get('message') or '')\n",
        "alias get or empty": "def f(r):\n    t = r.get('message') or ''\n    re.search('a', t)\n",
        "fnmatch": "def f(message):\n    fnmatch.fnmatch(message, 'a*')\n",
        "fnmatch filter": "def f(r):\n    fnmatch.filter([r['message']], 'a*')\n",
        "keyword": "def f(message):\n    re.search(pattern='a', string=message)\n",
    }
    for name, source in cases.items():
        assert len(_flagged(tmp_path, source)) == 1, name


def test_the_guard_passes_a_reader_that_uses_codes(tmp_path):
    """A reader that matches codes, paths, and ids, and only prints messages, is clean."""
    source = (
        "from re import search as s\n\n"
        "def read(record, path, exc):\n"
        "    code = record['code']\n"
        "    label = code.lower()\n"
        "    s('^a', path)\n"
        "    re.match('b', label)\n"
        "    fnmatch.fnmatch(path, '*.yaml')\n"
        "    text = record['message']\n"
        "    print(text.lower(), str(exc), f'{text}')\n"
        "    return re.compile('x').search(code)\n")
    assert _flagged(tmp_path, source) == []


def test_an_alias_in_one_function_does_not_taint_another(tmp_path):
    """A name assigned from a message in one function is not a message in the next."""
    source = (
        "def a(record):\n    text = record['message']\n    return text\n\n"
        "def b(record):\n    text = record['code']\n    return re.search('x', text)\n")
    assert _flagged(tmp_path, source) == []
