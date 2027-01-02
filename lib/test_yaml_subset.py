"""The YAML subset reader and writer (R-LIB-050, R-LIB-052).

Spec: docs/specs/agent-fleet-lib.md, YAML Lite and Schema Lite, the YAML subset and round trip.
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
pytest_plugins = ["tests.lib.steps.l03", "tests.lib.steps.l04"]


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


_ROUND = [
    "a: 1\n",
    "- a\n- b\n",
    "---\n# c\na: 1\n# end\n",
    "a:   1   # gap\n",
    "a: 'x'\nb: \"y\"\n",
    "a:\n  - 1\n  - 2\nb:\n- 3\n",
    "a:\n    b:\n        c: 1\n",
    "- k: 1\n  j: 2\n-   k: 3\n    j: 4\n",
    "a: |\n    four\n",
    "a: >\n  x\n  y\n",
    "a: |+\n  x\n\n",
    "{}\n",
    "[]\n",
    "k: {}\nl: []\n",
    "# only\na: 1\n\n\n# many\n\nb: 2\n",
    "a: 1e5\nb: 0x1F\nc: True\nd: ~\ne: NULL\n",
    "'a': 1\n\"b\": 2\nc : 3\n",
    "- # note\n  k: v\n-\n- x # y\n",
    "k:   # c only\n  - 1\n",
    "# head\nb: 1   # one\na: two\n\n# foot\n",
    "a: .NaN\n",
    "nothing:\n",
    "a: | # kept\n  x\n",
]


def test_unchanged_document_dumps_byte_identical():
    """R-LIB-050: loading then dumping an unchanged document gives the same bytes."""
    document = "# head\nb: 1   # one\na: two\n\n# foot\n"
    assert yaml.dump(yaml.load(document)) == document


@pytest.mark.parametrize("text", _ROUND)
def test_unchanged_documents_dump_byte_identical(text):
    """R-LIB-050: comments, spelling, and key order survive an unchanged dump."""
    assert yaml.dump(yaml.load(text)) == text


def test_whitespace_only_lines_become_empty_and_a_final_newline_is_written():
    """R-LIB-050: a whitespace-only line becomes empty, and a dump ends with a newline."""
    assert yaml.dump(yaml.load("a: 1\n   \nb: 2")) == "a: 1\n\nb: 2\n"
    assert yaml.dump(yaml.load("a: 1")) == "a: 1\n"
    assert yaml.dump(yaml.load("\ufeffa: 1\n")) == "a: 1\n"


def test_crlf_is_written_back_and_a_mixed_file_is_crlf_throughout():
    """R-LIB-050: CRLF is remembered and written back, and a mixed file is written with CRLF."""
    data = yaml.load("a: 1\r\n# c\r\nb: |\r\n  x\r\n")
    assert yaml.dump(data) == "a: 1\r\n# c\r\nb: |\r\n  x\r\n"
    mixed = yaml.load("a: 1\r\nb: 2\nc: 3\n")
    assert yaml.dump(mixed) == "a: 1\r\nb: 2\r\nc: 3\r\n"


def test_a_changed_value_is_canonical_and_other_comments_stay():
    """R-LIB-050: a changed value is canonical, a new key goes last, and other comments stay."""
    data = yaml.load("# top\na: 'old'   # why\nb: 2\nc:\n  - x   # item\n  - y\n")
    data["a"] = "it's"
    data["c"][0] = "z"
    data["new"] = {"k": [1, 2]}
    assert yaml.dump(data) == "# top\na: it's   # why\nb: 2\nc:\n  - z\n  - y\nnew:\n  k:\n    - 1\n    - 2\n"


def test_removing_a_key_drops_its_comments_and_a_new_key_is_fresh():
    """R-LIB-050: del, pop, popitem, and clear drop comments, and a re-added key is written fresh."""
    data = yaml.load("a: 1   # one\n# about b\nb: 'x'   # two\nc: 3\n")
    del data["b"]
    assert yaml.dump(data) == "a: 1   # one\nc: 3\n"
    data["b"] = "x"
    assert yaml.dump(data) == "a: 1   # one\nc: 3\nb: x\n"
    fresh = yaml.load("a: 1   # one\nb: 'x'   # two\n")
    fresh.pop("a")
    fresh["a"] = 1
    assert yaml.dump(fresh).splitlines()[-1] == "a: 1"
    cleared = yaml.load("a: 1   # one\nb: 'x'\n")
    assert cleared.pop("missing", None) is None
    with pytest.raises(KeyError):
        cleared.pop("missing")
    assert cleared.pop("b") == "x"
    assert "b" not in cleared.entries
    cleared["b"] = "x"
    cleared.clear()
    cleared["a"] = 1
    assert yaml.dump(cleared) == "a: 1\n"
    last = yaml.load("a: 1   # one\nb: 'x'   # two\n")
    assert last.popitem() == ("b", "x")
    assert yaml.dump(last) == "a: 1   # one\n"


def test_a_scalar_keeps_its_spelling_only_while_its_position_holds_it():
    """R-LIB-050: inserting or removing a sequence item does not move a scalar's spelling or comment."""
    data = yaml.load("- 'a'   # first\n- \"b\"   # second\n- c\n")
    data.insert(0, "new")
    assert yaml.dump(data) == "- new\n- a\n- b\n- c\n"
    data = yaml.load("- 'a'   # first\n- 'b'   # second\n")
    data.pop(0)
    assert yaml.dump(data) == "- b\n"


def test_a_mapping_item_keeps_its_comments_when_it_moves():
    """R-LIB-050: a mapping item keeps its comments when it moves to another sequence."""
    data = yaml.load("# h\nitems:\n  # one\n  - k: 1   # a\n  # two\n  - k: 2\nother: []\n")
    data["other"].append(data["items"].pop(0))
    assert yaml.dump(data) == "# h\nitems:\n  # two\n  - k: 2\nother:\n  # one\n  - k: 1   # a\n"


def test_a_new_sequence_matches_the_loaded_sequence_indent():
    """R-LIB-050: a new sequence uses the nearest loaded sequence's indent, else two spaces."""
    data = yaml.load("a:\n- 1\nb:\n    - 2\n")
    data["c"] = ["x"]
    assert yaml.dump(data) == "a:\n- 1\nb:\n    - 2\nc:\n    - x\n"
    assert yaml.dump({"a": ["x"], "b": [{"k": [1]}]}) == "a:\n  - x\nb:\n  - k:\n      - 1\n"


def test_canonical_scalars_and_a_repaired_flow_comment():
    """R-LIB-050: new strings, numbers, and bools are canonical, and a flow comment stays on its line."""
    data = {
        "a": 1, "b": [{"x": "hi: there", "y": [1, {"z": None}]}, "s", {}],
        "m": "multi\nline\n", "n": "no\ntrailing", "e": "", "t": True, "f": 1.5,
        "i": "2026-12-27T10:00:00-05:00", "yes": "yes", "k": {}, "l": [],
    }
    text = yaml.dump(data)
    assert "  - x: 'hi: there'" in text
    assert "m: |\n  multi\n  line\n" in text
    assert "'n': |-\n  no\n  trailing\n" in text
    assert "i: '2026-12-27T10:00:00-05:00'" in text
    assert "'yes': 'yes'" in text
    assert yaml.load(text) == data
    assert yaml.dump(yaml.load("b: {x: 1, y: []}   # trailing\n")) == "b:   # trailing\n  x: 1\n  'y': []\n"
    assert yaml.dump({"a": math.inf, "b": -math.inf, "c": math.nan}) == "a: .inf\nb: -.inf\nc: .nan\n"
    assert yaml.dump({"k": "a\u2028b\x85\x7f\x80\x00\u2029\ufeff"}) == (
        'k: "a\\u2028b\\u0085\\u007F\\u0080\\u0000\\u2029\\uFEFF"\n')
    assert yaml.dump({"k": 'q"\\\n\t\r\b\f'}) == 'k: "q\\"\\\\\\n\\t\\r\\b\\f"\n'


def test_strings_round_trip_and_bad_roots_are_refused():
    """R-LIB-050: a string round-trips, and a root that is not a mapping or sequence is refused."""
    samples = (
        "", " lead", "trail ", "- x", "a: b", "a #b", "ends:", "yes", "NULL", "~", "12", "1.5e3", "0x1F",
        "2026-12-27", "tab\there", "line\nbreak\n\n", "\nlead", " x\ny\n", "a\n \nb", ".5", "@x",
        "quote\"s", "it's", "\x01", "back\\slash", "é", "<<", "=", "1_000", "0o17", ".inf", "-.nan",
        "a\u2028b", "a\x85b", "x\x7fy", "a\x0cb", "line1\nline\u2028two\n", "a\nb   \n", "#x\ny\n",
        "\ufeff", "a\r\nb", "\x80", "\u2029", "1:30", "y", "On", "true", "a\nb\n", "a\n\nb\n",
    )
    for text in samples:
        assert yaml.load(yaml.dump({"k": text, text: 1})) == {"k": text, text: 1}
    assert yaml.dump(("a", "b")) == "- a\n- b\n"
    for bad in ("text", 3, None, {1: "x"}, {"a": object()}, [[1]]):
        with pytest.raises(yaml.YamlLiteError):
            yaml.dump(bad)


def test_quote_and_literal_block_rules():
    """R-LIB-050: quoting and the literal-block rule follow the canonical scalar rules."""
    assert scalars.quote("' x") == "''' x'"
    assert scalars.quote("a\nb") == '"a\\nb"'
    assert scalars.literal_ok("single line") is False
    assert scalars.literal_ok("a\n\n") is False
    assert scalars.literal_ok("a\nb\r") is False
    assert scalars.literal_ok("a\n  b\n") is True
    assert scalars.number_text(math.nan) == ".nan"
    assert scalars.number_text(math.inf) == ".inf"
    assert scalars.number_text(-math.inf) == "-.inf"
    assert scalars.number_text(1e20) == "1.0e+20"
    assert "." in scalars.number_text(1.5)


def test_changed_spelling_falls_back_to_canonical_form():
    """R-LIB-050: a changed scalar drops its old spelling, and an empty value stays empty."""
    number = yaml.load("a: 1\n")
    number["a"] = True
    assert yaml.dump(number) == "a: true\n"
    missing = yaml.load("a: .NaN\n")
    assert yaml.dump(missing) == "a: .NaN\n"
    missing["a"] = 1.0
    assert yaml.dump(missing) == "a: 1.0\n"
    assert yaml.dump(yaml.load("nothing:\n")) == "nothing:\n"
    assert yaml.dump({"a": None, "flag": False}) == "a: null\nflag: false\n"
    block = yaml.load("a: |\n  x\n")
    block["a"] = "one"
    assert yaml.dump(block) == "a: one\n"
    nested = yaml.load("a:\n  - 1\n")
    nested["a"] = []
    assert yaml.dump(nested) == "a: []\n"
    spelled = yaml.load("'a': 1\n")
    spelled.entries["a"].style.key_text = "'b'"
    assert yaml.dump(spelled) == "a: 1\n"


@scenario(FEATURE, "Comments and key order survive a load and an unchanged dump")
def test_comments_and_key_order_survive_a_load_and_an_unchanged_dump():
    """R-LIB-050: comments and key order survive a load and an unchanged dump."""


@scenario(FEATURE, "A new key goes last and a changed value is written canonically")
def test_a_new_key_goes_last_and_a_changed_value_is_written_canonically():
    """R-LIB-050: a new key is last and the other entries keep their comments."""


@scenario(FEATURE, "CRLF is read as LF and written back as CRLF")
def test_crlf_is_read_as_lf_and_written_back_as_crlf():
    """R-LIB-050: a CRLF file is written back with CRLF after a value changes."""
