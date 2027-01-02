"""The YAML subset reader (R-LIB-050, R-LIB-052).

Spec: docs/specs/agent-fleet-lib.md, YAML Lite and Schema Lite, the YAML subset.
Dump and round trip belong to L04. These tests cover `load` only.
"""

import math
import time
from pathlib import Path

import pytest
from pytest_bdd import scenario

from agent_fleet_lib import yaml_flow as flow
from agent_fleet_lib import yaml_scalars as scalars
from agent_fleet_lib import yaml_subset as yaml
from tests.lib.steps.l03 import yaml_package_importers

FEATURE = "lib/repair_yaml_locks.feature"
pytest_plugins = ["tests.lib.steps.l03"]


def _error(text):
    """Return the YamlLiteError `load` raises for `text`."""
    with pytest.raises(yaml.YamlLiteError) as caught:
        yaml.load(text)
    return caught.value


def test_anchor_is_rejected_with_its_line():
    """An anchor is outside the subset, and the error names its line (R-LIB-050)."""
    error = _error("name: demo\n&mark next: 1\n")
    assert error.line == 2
    assert "anchor" in str(error)


@pytest.mark.parametrize("text, fragment", [
    ("a: 1\na: 2\n", "duplicate key"),
    ("a: 1\n\tb: 2\n", "tabs"),
    ("a: 1\n\t\nb: 2\n", "tab"),
    ("a: &x 1\n", "not supported"),
    ("a: *x\n", "not supported"),
    ("a: !tag x\n", "not supported"),
    ("a: @x\n", "not supported"),
    ("a: `x\n", "not supported"),
    ("a: ?\n", "not supported"),
    ("a: ,x\n", "cannot start"),
    ("a: ]\n", "cannot start"),
    ("a: x: y\n", "cannot hold"),
    ("a: x:\n", "cannot hold"),
    ("? a\n", "expected"),
    ("%YAML 1.2\na: 1\n", "directives"),
    ("a: 1\n%YAML 1.1\n", "directives"),
    ("1: a\n", "not a string"),
    ("a: 1\n---\nb: 2\n", "`---`"),
    ("---\na: 1\n...\n", "`...`"),
    ("---\n---\na: 1\n", "`---`"),
    ("...\na: 1\n", "`...`"),
    ("a: 1\n... # c\n", "`...`"),
    ("- a\n---\n", "`---`"),
    ("a:\n  b: 1\n--- \n", "`---`"),
    (": :\n", "expected"),
    (": b:\n", "expected"),
    ("--- a\n", "directives"),
    ("a: |2\n  x\n", "indentation indicator"),
    ("a: |\n", "empty block"),
    ("a: |\nb: 1\n", "empty block"),
    ("a: |\n  x\n \t\n  y\n", "whitespace-only"),
    ("a: |\n   \n  x\n", "whitespace-only"),
    ("a: |\n\n  x\n", "whitespace-only"),
    ("a: |\n  x\n      \n  y\n", "whitespace-only"),
    ("a: 'open\n", "unterminated"),
    ('a: "x" y\n', "after a quoted"),
    ('a: "x\n', "unterminated"),
    ('a: "\\q"\n', "escape"),
    ('a: "\\u12"\n', "escape"),
    ('a: "\\U00110000"\n', "escape"),
    ("'k' x: 1\n", "expected"),
    ("a:\n  b: 1\n c: 2\n", "unexpected content"),
    ("- a\nb: 1\n", "unexpected content"),
    ("a: 1\n- b\n", "unexpected content"),
    ("a: 1\n  - b\n", "unexpected content"),
    ("a:\n  - x\n- y\n", "unexpected content"),
    ("a:\n  just text\n", "expected"),
    ("  a: 1\n", "column zero"),
    ("- - x\n", "directly inside a sequence"),
    ("-\n  - x\n", "directly inside a sequence"),
    ("- []\n", "directly inside a sequence"),
    ("a: \x01\n", "not printable"),
    ("a: x\ry\n", "not printable"),
    ("a: \u2028\n", "not printable"),
    ("a: \x7f\n", "not printable"),
    ("a: \x85\n", "not printable"),
    ('a: "\ufeff"\n', "not printable"),
    ("hello\n", "expected"),
    ("a: hello\n  world\n", "unexpected content"),
    ('"key" : 1\n', "expected"),
    ("key:value\n", "expected"),
    ("a # b: 1\n", "expected"),
    ("a: 1\nb # c: 2\n", "expected"),
    ("[1, 2]\n", "expected"),
])
def test_outside_the_subset_names_the_line(text, fragment):
    """Each construct outside the subset fails, and the error names a line (R-LIB-050)."""
    error = _error(text)
    assert fragment in str(error)
    assert error.line >= 1


def test_a_duplicate_key_names_both_lines():
    """The later line is the error line, and the message names both lines (R-LIB-050)."""
    error = _error("a: 1\nb: 2\na: 3\n")
    assert error.line == 3
    assert "line 1" in str(error)
    assert "line 3" in str(error)


def test_bytes_that_are_not_utf8_raise():
    """A file of bytes that is not UTF-8 text raises YamlLiteError (R-LIB-050)."""
    error = _error(b"\xff\xfe not text")
    assert error.line == 1
    assert "UTF-8" in str(error)


@pytest.mark.parametrize("text, value", [
    ("", None),
    ("# only a comment\n", None),
    ("---\n", None),
    ("---\n# only\n", None),
    ("key:\n", {"key": None}),
    ("key:\nnext: 1\n", {"key": None, "next": 1}),
    ("- # c\n  a: 1\n", [{"a": 1}]),
    ("-\n- x\n", [None, "x"]),
    ("'007': x\n", {"007": "x"}),
    ("v: 007\n", {"v": 7}),
    ("{}\n", {}),
    ("[]\n", []),
    ("{ }\n", {}),
    ("[ ]\n", []),
    ("key : spaced\n", {"key": "spaced"}),
    ("url: http://x/y\n", {"url": "http://x/y"}),
    ("'single key': 1\n\"double key\": 2\n", {"single key": 1, "double key": 2}),
    ("a: 'it''s'\n", {"a": "it's"}),
    ("same:\n- one\n- two\n", {"same": ["one", "two"]}),
    ("-   wide: 2\n", [{"wide": 2}]),
    ("-\n  k: v\n", [{"k": "v"}]),
    ("# head\n\na: 1  # trail\n\n# foot\n", {"a": 1}),
    ("a: 1\n\nb: 2\n", {"a": 1, "b": 2}),
    ("---\n# c\na: 1\n", {"a": 1}),
    ("a:\n  # note\n  b: 1\n", {"a": {"b": 1}}),
    ("- a  # c\n# before\n- b\n", ["a", "b"]),
    ("- {a: 1}\n", [{"a": 1}]),
    ("a: []\n", {"a": []}),
    ("a: [ ]\n", {"a": []}),
    ("nothing: # why\n", {"nothing": None}),
    ("a: 1", {"a": 1}),
    ("- \t#x\n", [None]),
    ("- \t# x\n- y\n", [None, "y"]),
    ("a: x\t\n", {"a": "x"}),
    ("a: x \t # c\n", {"a": "x"}),
    ("a\t: 1\n", {"a": 1}),
    ("- \ta\n", ["a"]),
    ("- a\t\n", ["a"]),
    ("- \tk: 1\n   j: 2\n", [{"k": 1, "j": 2}]),
    ("a:\t\nb: 1\n", {"a": None, "b": 1}),
    ("---a: 1\n", {"---a": 1}),
    ("...a: 1\n", {"...a": 1}),
    ("a: 1\n---a: 2\n", {"a": 1, "---a": 2}),
    ("--- # c\na: 1\n", {"a": 1}),
    ("---\t# c\na: 1\n", {"a": 1}),
    ("--- \n# c\na: 1\n", {"a": 1}),
    (":a: 1\n", {":a": 1}),
    ("a: [x#y]\n", {"a": ["x#y"]}),
    ("a: [-1, -x, ?y, '- z', '?']\n", {"a": [-1, "-x", "?y", "- z", "?"]}),
    ("a: {k: '#', j: \"x #\"}\n", {"a": {"k": "#", "j": "x #"}}),
])
def test_load_reads_the_subset(text, value):
    """Block mappings, sequences, scalars, and empty roots load as their values (R-LIB-050)."""
    assert yaml.load(text) == value


def test_bom_is_dropped_and_crlf_is_remembered():
    """A BOM is dropped. CRLF, including a file that also has LF, is remembered (R-LIB-050)."""
    crlf = yaml.load("\ufeffa: 1\r\nb: 2\r\n")
    mixed = yaml.load("a: 1\r\nb: 2\n")
    unix = yaml.load("a: 1\nb: 2\n")
    as_bytes = yaml.load(b"\xef\xbb\xbfa: 1\n")
    assert (crlf, crlf.yaml_newline) == ({"a": 1, "b": 2}, "\r\n")
    assert mixed.yaml_newline == "\r\n"
    assert unix.yaml_newline == "\n"
    assert as_bytes == {"a": 1}
    assert yaml.load(b"a: 1\n") == {"a": 1}
    assert yaml.load(b"") is None


def test_key_order_follows_the_document():
    """Keys load in the order the document writes them (R-LIB-050)."""
    assert list(yaml.load("b: 1\na: 2\nc: 3\n")) == ["b", "a", "c"]


def test_scalars_follow_the_yaml_1_2_core_schema():
    """Plain scalars use the YAML 1.2 core schema, and a date stays a string (R-LIB-050)."""
    text = (
        "a: True\nb: NULL\nc: 0x1F\nd: .inf\ne: 1e5\nf: 0o17\ng: +1\nh: -.5\ni: .NaN\n"
        "j: 1_000\nk: yes\nl: 2026-12-27\nm: '1'\nn: Null\no: -.inf\np: FALSE\nq: 1.\nr: ~\n"
    )
    data = yaml.load(text)
    assert [data[key] for key in "abcdefgh"] == [True, None, 31, math.inf, 100000.0, 15, 1, -0.5]
    assert math.isnan(data["i"])
    assert [data[key] for key in "jklmnopqr"] == [
        "1_000", "yes", "2026-12-27", "1", None, float("-inf"), False, 1.0, None,
    ]


@pytest.mark.parametrize("text, value", [
    ("a: |\n  x\n\nb: 1\n", {"a": "x\n", "b": 1}),
    ("a:\n  b: |\n    x\n  c: 1\n", {"a": {"b": "x\n", "c": 1}}),
    ("- |\n  x\n  y\n- z\n", ["x\ny\n", "z"]),
    ("a: |+\n  x\n\n\nb: 1\n", {"a": "x\n\n\n", "b": 1}),
    ("a: |+\n  x\n\n", {"a": "x\n\n"}),
    ("a: |-\n  x\n\nb: 1\n", {"a": "x", "b": 1}),
    ("a: |\n  x   \n  \n  y\n", {"a": "x   \n\ny\n"}),
    ("a: >\n  one\n  two\n\n  three\n    more\n  four\n", {"a": "one two\nthree\n  more\nfour\n"}),
    ("b: >-\n  x\n  y\n", {"b": "x y"}),
    ("c: >+\n  z\n\n", {"c": "z\n\n"}),
    ("a: | # kept\n  x\n", {"a": "x\n"}),
])
def test_block_scalars(text, value):
    """Literal and folded block scalars take chomping and no indentation indicator (R-LIB-050)."""
    assert yaml.load(text) == value


def test_flow_collections_list_each_outer_line_once():
    """A one-line flow collection is read, and only its own line is listed (R-LIB-050)."""
    text = (
        "a: [1, 'two', \"th,ree\", {k: v, 'q': [x, y]}, null]\n"
        "b: {x: 1, y: [], z:, }   # trailing\n"
        "c:\n  - {m: 1}\n  - { }\n"
        "d: [ ]\n"
        "e: []\n"
        "f: {}\n"
    )
    data = yaml.load(text)
    assert data["a"] == [1, "two", "th,ree", {"k": "v", "q": ["x", "y"]}, None]
    assert data["b"] == {"x": 1, "y": [], "z": None}
    assert data["c"] == [{"m": 1}, {}]
    assert data["d"] == []
    assert data.yaml_repairs == [1, 2, 4, 5, 6]
    nested = yaml.load("a: [1, {b: [2]}]\n")
    assert nested["a"] == [1, {"b": [2]}]
    assert nested.yaml_repairs == [1]


@pytest.mark.parametrize("text, fragment", [
    ("a: [1, 2\n", "close"),
    ("a: [[1]]\n", "directly inside a sequence"),
    ("a: [a: 1]\n", "indicator"),
    ("a: [1,, 2]\n", "empty entry"),
    ("a: [,]\n", "empty entry"),
    ("a: [x:y]\n", "indicator"),
    ("a: [{a]\n", "close"),
    ("a: {k v}\n", "key: value"),
    ("a: {k:v}\n", "space after the colon"),
    ("a: {k: 1, k: 2}\n", "duplicate"),
    ("a: {1: x}\n", "not a string"),
    ("a: {&x: 1}\n", "not supported"),
    ("a: [1] x\n", "text after"),
    ("a: ['it\n", "unterminated"),
    ("a: [\"\\q\"]\n", "escape"),
    ("a: [@x]\n", "not supported"),
    ("a: [x #]\n", "comment"),
    ("a: [x #c]\n", "comment"),
    ("a: {k: x\t#c}\n", "comment"),
    ("a: {? x: 1}\n", "not supported"),
    ("a: [- x]\n", "not supported"),
    ("a: [-]\n", "not supported"),
    ("a: [?]\n", "not supported"),
    ("a: {-: 1}\n", "not supported"),
    ("- [1, 2]\n", "directly inside a sequence"),
    ("- {a: 1}\n- [1]\n", "directly inside a sequence"),
])
def test_flow_collection_errors_name_the_line(text, fragment):
    """A flow collection outside the subset fails and names its line (R-LIB-050)."""
    error = _error(text)
    assert fragment in str(error)
    assert error.line >= 1


def _nest(levels, unit):
    """Return `levels` nested block levels, each opened by `unit` at a deeper indent."""
    return "".join(" " * (2 * level) + unit for level in range(levels))


@pytest.mark.parametrize("text, line", [
    (_nest(65, "a:\n") + " " * 130 + "b: 1\n", 65),
    (_nest(200, "a:\n"), 65),
    ("".join(" " * (4 * level) + "- a:\n" for level in range(300)), 33),
    (_nest(64, "a:\n") + " " * 128 + "- x\n", 65),
    ("a: " + "{a: " * 400 + "1" + "}" * 400 + "\n", 1),
    ("a: " + "{a: [" * 40 + "1" + "]}" * 40 + "\n", 1),
    ("- " + "{a: " * 70 + "1" + "}" * 70 + "\n", 1),
    ("x: 1\na: " + "{b: " * 70 + "1" + "}" * 70 + "\n", 2),
])
def test_nesting_deeper_than_64_levels_is_refused_with_the_line(text, line):
    """Hostile nesting raises YamlLiteError with the line, never RecursionError (R-LIB-050)."""
    error = _error(text)
    assert "nesting deeper than 64 levels" in str(error)
    assert error.line == line


def test_nesting_at_64_levels_loads():
    """The ceiling is 64 levels of block and of flow nesting, and 64 deep still loads (R-LIB-050)."""
    block = yaml.load(_nest(63, "a:\n") + " " * 126 + "b: 1\n")
    for _ in range(63):
        block = block["a"]
    assert block == {"b": 1}
    flow_map = yaml.load("a: " + "{a: " * 63 + "1" + "}" * 63 + "\n")
    for _ in range(64):
        flow_map = flow_map["a"]
    assert flow_map == 1
    both = yaml.load(_nest(63, "a:\n") + " " * 126 + "b: " + "{a: " * 64 + "1" + "}" * 64 + "\n")
    assert both is not None


class _SliceWatch(str):
    """A string that records the widest slice taken from it, to show a scan reads in place."""

    widest = 0

    def __getitem__(self, key):
        if isinstance(key, slice):
            stop = len(self) if key.stop is None else key.stop
            type(self).widest = max(type(self).widest, stop - (key.start or 0))
        return super().__getitem__(key)


def test_flow_scans_do_not_copy_the_rest_of_the_line():
    """A long flow sequence of quoted scalars is scanned in place, so the cost is linear (R-LIB-050)."""
    text = _SliceWatch("[" + ",".join(["'x'"] * 5000) + "]")
    _SliceWatch.widest = 0
    assert flow.flow_end(text) == len(text)
    assert flow.flow_end("ab" + text, 2) == len(text) + 2
    assert flow.flow_quote_end("ab'x'", 2) == 5
    assert len(flow.parse_flow(text, dict, list)) == 5000
    assert _SliceWatch.widest <= 16


@pytest.mark.parametrize("tail", ["b", ":b", "\t:b", "x" + " " * 5 + ":b"])
def test_a_key_search_over_a_long_line_is_linear(tail):
    """A long run of blanks before text with no key colon is refused quickly, in linear time (R-LIB-050)."""
    start = time.monotonic()
    error = _error("a" + " " * 100000 + tail + "\n")
    assert "expected" in str(error)
    assert time.monotonic() - start < 2


def test_a_long_flow_sequence_loads():
    """Hundreds of thousands of quoted items load (R-LIB-050)."""
    data = yaml.load("a: [" + ",".join(["'x'"] * 300000) + "]\n")
    assert len(data["a"]) == 300000


def test_scalar_edges():
    """Plain and escaped scalars cover the forms the core schema distinguishes (R-LIB-050)."""
    assert scalars.resolve("") is None
    assert scalars.resolve("+.inf") == math.inf
    assert scalars.resolve("0o") == "0o"
    assert scalars.resolve("0x") == "0x"
    assert scalars.unescape("\\x41\\u00e9\\U0001F600") == "A\u00e9\U0001F600"
    assert scalars.unescape("a\\ b") == "a b"
    with pytest.raises(scalars.ScalarError):
        scalars.unescape("\\")


def test_flow_bounds():
    """A flow collection's end stops at its closing bracket, quotes included (R-LIB-050)."""
    assert flow.flow_end("[1, ']' ] # c") == 9
    assert flow.flow_end("{a: ['x', {b: \"}\"}]}x") == 20
    assert flow.flow_end("['it''s']") == 9
    assert flow.flow_end("[\"a\\\"b\"]") == 8
    assert flow.flow_quote_end("'a''b' x") == 6
    assert flow.flow_quote_end('"a\\"b" x') == 6
    for text in ("[1, 2", "['x"):
        with pytest.raises(flow.FlowError):
            flow.flow_end(text)
    with pytest.raises(flow.FlowError):
        flow.flow_quote_end("'abc")


def test_parse_flow_accepts_nested_scalars_and_rejects_the_rest():
    """One-line flow collections hold scalars and nested flow, and reject the rest (R-LIB-050)."""
    assert flow.parse_flow("[1, 'a''b', \"c\\td\", {k: [x]}, ]", dict, list) == [
        1, "a'b", "c\td", {"k": ["x"]},
    ]
    assert flow.parse_flow("{ 'a': 1, b: , c: {} }", dict, list) == {"a": 1, "b": None, "c": {}}
    assert flow.parse_flow("[1,]", dict, list) == [1]
    rejected = ("x", "[1] x", "['a': 1]", "['a' 'b']", "[1,", "[\"\\q\"]", "{'a'}", "['abc]")
    for text in rejected:
        with pytest.raises(flow.FlowError):
            flow.parse_flow(text, dict, list)


def test_a_yaml_package_import_outside_the_reader_is_reported(tmp_path):
    """R-LIB-052: a shipped module that imports a YAML package is listed; the reader modules are the allowed set."""
    skill = tmp_path / "demo"
    scripts = skill / "scripts"
    scripts.mkdir(parents=True)
    (skill / "SKILL.md").write_text("skill\n", encoding="utf-8")
    (scripts / "tool.py").write_text("import yaml\n", encoding="utf-8")
    (scripts / "yaml_subset.py").write_text("def load(source):\n    return None\n", encoding="utf-8")
    (scripts / "note.py").write_text("x = 1\n", encoding="utf-8")
    found = [Path(path).name for path in yaml_package_importers(tmp_path)]
    assert found == ["tool.py", "yaml_subset.py"]


@scenario(FEATURE, "A flow collection is repaired to block style")
def test_a_flow_collection_is_repaired_to_block_style():
    """R-LIB-050: a one-line flow sequence loads as its items and lists its line."""


@scenario(FEATURE, "Anything outside the subset is rejected with the line")
def test_anything_outside_the_subset_is_rejected_with_the_line():
    """R-LIB-050: anchors, aliases, tags, a second document, a tab, and a duplicate key name line 2."""


@scenario(FEATURE, "A file that is not UTF-8 text is rejected")
def test_a_file_that_is_not_utf8_text_is_rejected():
    """R-LIB-050: bytes that are not UTF-8 text raise YamlLiteError."""


@scenario(FEATURE, "No suite code reads YAML except the in-repository reader")
def test_no_suite_code_reads_yaml_except_the_reader():
    """R-LIB-052: the only YAML and schema code is the in-repository reader and the schema validator."""
