"""The schema subset validator (R-LIB-051).

The scenarios of features/lib/repair_yaml_locks.feature that carry R-LIB-051 run through the steps of steps/l05.py.
"""

import copy
import importlib
import time

import pytest
from pytest_bdd import scenario

FEATURE = "lib/repair_yaml_locks.feature"
pytest_plugins = ["tests.lib.steps.l05"]


def validator():
    """Return the schema subset validator."""
    return importlib.import_module("agent_fleet_lib.schema_lite")


@scenario(FEATURE, "A value that breaks a schema is reported with its JSON path")
def test_a_broken_value_is_reported_with_its_json_path():
    """Bind the scenario."""


@scenario(FEATURE, "All errors are listed by iter_errors")
def test_iter_errors_lists_every_fault():
    """Bind the scenario."""


@scenario(FEATURE, "A keyword outside the subset raises SchemaError when it is reached")
def test_a_keyword_outside_the_subset_raises_when_reached():
    """Bind the scenario."""


@scenario(FEATURE, "A boolean is never a number")
def test_a_boolean_is_never_a_number():
    """Bind the scenario."""


@scenario(FEATURE, "An enum reference to a closed list is checked")
def test_a_closed_list_reference_is_checked():
    """Bind the scenario."""


@scenario(FEATURE, "An extension annotation never raises an error")
def test_an_extension_annotation_never_raises():
    """Bind the scenario."""


@scenario(FEATURE, "An enum value in the wrong case goes through the repair steps before refusal")
def test_wrong_case_is_repaired_before_refusal():
    """Bind the scenario."""


def test_unsupported_keyword_raises_schema_error_when_reached():
    """A keyword the subset does not support raises SchemaError only when validation reaches it."""
    lite = validator()
    with pytest.raises(lite.SchemaError):
        lite.iter_errors({"a": []}, {"properties": {"a": {"minItems": 1}}})
    assert lite.iter_errors({}, {"properties": {"a": {"minItems": 1}}}) == []
    assert lite.iter_errors({}, {"$defs": {"unused": {"allOf": []}}}) == []


def test_a_satisfying_document_has_no_failures():
    """Annotations, refs, types, and a stored instant all pass together."""
    lite = validator()
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "local", "$comment": "c", "title": "t", "description": "d",
        "default": {}, "examples": [{}], "format": "unused",
        "$defs": {"name": {"type": "string", "minLength": 1, "maxLength": 8, "pattern": "^[a-z]+$"}},
        "type": "object", "additionalProperties": False, "required": ["id", "status"],
        "properties": {
            "id": {"type": "integer", "minimum": 0, "maximum": 10, "x-id-counter": True},
            "status": {"enum": ["a", "b"], "x-restart-only": True},
            "note": {"$ref": "closed-lists#/outcomes"},
            "by": {"type": "string", "x-format": "address"},
            "at": {"type": "string", "x-format": "instant"},
            "ratio": {"type": "number"},
            "name": {"$ref": "#/$defs/name"},
            "ok": {"type": "boolean"},
            "empty": {"type": "null"},
            "tags": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
            "scores": {"type": "object", "additionalProperties": {"type": "integer"}},
            "either": {"oneOf": [{"type": "string"}, {"type": "integer"}]},
            "mode": {"const": "fixed"},
            "free": {},
        },
    }
    document = {
        "id": 1.0, "status": "a", "note": "created", "by": "a@b", "at": "2026-12-27T15:04:05-05:00", "ratio": 1.5,
        "name": "abc", "ok": False, "empty": None, "tags": ["x"], "scores": {"k": 2}, "either": 3,
        "mode": "fixed", "free": [1],
    }
    assert lite.iter_errors(document, schema) == []
    assert lite.validate(document, schema) is None


def test_instant_values_must_be_in_the_stored_form():
    """x-format instant accepts only the exact stored form; other times are refused, and non-strings follow address."""
    lite = validator()
    schema = {"type": "string", "x-format": "instant"}
    for good in ("2026-12-27T15:04:05-05:00", "2026-12-27T20:04:05+00:00", "2026-12-27T15:04:05+05:30"):
        assert lite.iter_errors(good, schema) == []
    for bad in ("not-a-time", "Z", "2026-12-27", "2026-12-27T15:04:05Z", "2026-12-27T15:04:05.5-05:00",
                "2026-12-27 15:04:05-05:00", "2026-12-27T15:04-05:00", "2026-12-27T15:04:05-0500",
                "2026-02-30T15:04:05-05:00", "2026-12-27T15:04:05-05:00\n", " 2026-12-27T15:04:05-05:00", ""):
        assert lite.iter_errors(bad, schema) == [{"path": "$", "problem": "bad_instant"}], bad
    assert lite.iter_errors(1, {"x-format": "instant"}) == []
    assert lite.iter_errors(1, schema)[0]["problem"] == "wrong_type"
    with pytest.raises(lite.SchemaValidationError) as raised:
        lite.validate({"at": "soon"}, {"properties": {"at": schema}})
    assert (raised.value.path, raised.value.problem) == ("$.at", "bad_instant")


def test_address_format_is_checked():
    """x-format address accepts only a lowercase name@fleet."""
    lite = validator()
    assert lite.iter_errors("a@b", {"x-format": "address"}) == []
    assert lite.iter_errors("a-b@c_d", {"x-format": "address"}) == []
    long_name = "a" + "b" * 31
    assert lite.iter_errors(f"{long_name}@{long_name}", {"x-format": "address"}) == []
    too_long = "a" + "b" * 32
    problems = lite.iter_errors(f"{too_long}@ab", {"x-format": "address"})
    assert [item["problem"] for item in problems] == ["bad_address"]
    for value in ("A@b", "a@", "@b", "ab", "a@b@c", ""):
        assert lite.iter_errors(value, {"x-format": "address"})[0]["problem"] == "bad_address"
    assert lite.iter_errors(1, {"x-format": "address"}) == []
    assert lite.iter_errors(1, {"type": "string", "x-format": "address"})[0]["problem"] == "wrong_type"


def test_validate_raises_the_first_failure_path():
    """validate names the first failing path and iter_errors keeps every later one."""
    lite = validator()
    schema = {"type": "object", "properties": {"title": {"type": "string"}, "count": {"type": "integer"}}}
    with pytest.raises(lite.SchemaValidationError) as caught:
        lite.validate({"title": 1, "count": "x"}, schema)
    assert caught.value.path == "$.title"
    assert caught.value.problem == "wrong_type"


def test_types_and_bounds():
    """Each type, bound, and pattern failure names its path."""
    lite = validator()
    cases = [
        (True, {"type": "integer"}, "wrong_type"),
        (True, {"type": "number"}, "wrong_type"),
        (1.5, {"type": "integer"}, "wrong_type"),
        ("x", {"type": ["string", "null"]}, None),
        (None, {"type": ["string", "null"]}, None),
        (1, {"type": ["string", "null"]}, "wrong_type"),
        (1.0, {"type": ["integer", "string"]}, None),
        ("", {"minLength": 1}, "too_short"),
        ("a", {"minLength": 1}, None),
        ("ab", {"maxLength": 1}, "too_long"),
        ("a", {"maxLength": 1}, None),
        ("ba", {"pattern": "a"}, None),
        ("b", {"pattern": "^a"}, "pattern_mismatch"),
        (1, {"minLength": 1}, None),
        (-1, {"minimum": 0}, "too_small"),
        (0, {"minimum": 0}, None),
        (11, {"maximum": 10}, "too_large"),
        (10, {"maximum": 10}, None),
        (True, {"minimum": 0}, None),
        ("x", {"minimum": 0}, None),
    ]
    for value, schema, problem in cases:
        found = lite.iter_errors(value, schema)
        assert [item["problem"] for item in found] == ([] if problem is None else [problem])


def test_object_and_array_failures():
    """Missing fields, extra fields, items, and duplicates name their paths."""
    lite = validator()
    missing = lite.iter_errors({}, {"type": "object", "required": ["status"], "properties": {
        "status": {"minItems": 1}}})
    assert [item["path"] for item in missing] == ["$.status"]
    unknown = lite.iter_errors({"extra": 1}, {"additionalProperties": False, "properties": {}})
    assert unknown[0]["path"] == "$.extra"
    nested = lite.iter_errors({"scores": {"k": "v"}}, {"properties": {"scores": {
        "additionalProperties": {"type": "integer"}}}})
    assert nested[0]["path"] == "$.scores.k"
    items = lite.iter_errors(["x"], {"type": "array", "items": {"type": "integer"}})
    assert items[0]["path"] == "$[0]"
    assert lite.iter_errors([], {"items": {"minItems": 1}}) == []
    unique = lite.iter_errors([1, 1], {"type": "array", "uniqueItems": True})
    assert unique[0]["problem"] == "not_unique"
    assert lite.iter_errors([1, True], {"uniqueItems": True}) == []
    assert lite.iter_errors([1, 1.0], {"uniqueItems": True})[0]["problem"] == "not_unique"
    assert lite.iter_errors(["x"], {"properties": {"a": {"type": "string"}}}) == []
    allowed = lite.iter_errors({"a": 1, "b": 2}, {"required": ["b"], "properties": {"a": {"type": "integer"}}})
    assert allowed == []


def test_enum_and_const_use_json_equality():
    """A boolean is not an integer, and a whole float matches an integer enum."""
    lite = validator()
    assert lite.iter_errors(True, {"enum": [1]})[0]["problem"] == "not_in_list"
    assert lite.iter_errors(1.0, {"enum": [1]}) == []
    assert lite.iter_errors(True, {"const": 1})[0]["problem"] == "not_const"
    assert lite.iter_errors("a", {"const": "a"}) == []
    one = lite.iter_errors(True, {"oneOf": [{"type": "string"}, {"type": "integer"}]})
    assert one[0]["problem"] == "one_of"
    assert lite.iter_errors("a", {"oneOf": [{}, {}]})[0]["problem"] == "one_of"
    assert lite.iter_errors("a", {"oneOf": [{"type": "string"}, {"type": "integer"}]}) == []
    assert lite.iter_errors("a", {"oneOf": []})[0]["problem"] == "one_of"


@pytest.mark.parametrize("instance,schema", [
    ("x", {"type": "map"}),
    ("x", {"type": []}),
    ("x", {"type": 1}),
    ("x", {"type": ["string", "nope"]}),
    ("x", {"type": [1]}),
    ("x", {"enum": "abc"}),
    ("x", {"oneOf": {}}),
    ("x", {"oneOf": [1]}),
    ({}, {"properties": []}),
    ({}, {"required": "name"}),
    ([], {"items": []}),
    ({"a": 1}, {"additionalProperties": "no"}),
    ("x", {"x-format": "date"}),
    ("x", {"allOf": []}),
    ("x", {"$ref": "http://example.test/schema"}),
    ("x", {"$ref": "closed-lists#/missing"}),
    ("x", {"$ref": "#"}),
    ("x", {"$ref": "#/nope"}),
    ("x", {"$ref": "#/"}),
    ("x", {"$ref": 1}),
    ("x", {"$ref": "#/$defs/n", "$defs": {"n": 3}}),
    ("x", {"$ref": "#/$defs/loop", "$defs": {"loop": {"$ref": "#/$defs/loop"}}}),
    ({"a": 1}, {"$ref": "#/$defs/s", "$defs": {"s": {"type": "object"}}, "minItems": 1}),
])
def test_a_broken_schema_raises_schema_error(instance, schema):
    """A schema the subset cannot apply raises SchemaError when validation reaches it."""
    with pytest.raises(validator().SchemaError):
        validator().iter_errors(instance, schema)


def test_resolve_follows_local_and_closed_list_refs():
    """Local pointers unescape, siblings win, and a closed list becomes its enum."""
    lite = validator()
    root = {"$defs": {"a/b": {"$ref": "#/$defs/c~0d"}, "c~d": {"type": "string"}}}
    assert lite.resolve({"$ref": "#/$defs/a~1b"}, root) == {"type": "string"}
    listed = lite.resolve({"$ref": "closed-lists#/outcomes", "type": "string"}, {})
    assert listed["type"] == "string"
    assert "created" in listed["enum"]
    chain = {"$defs": {
        "outer": {"$ref": "#/$defs/inner", "title": "mid"},
        "inner": {"title": "deep", "type": "string"},
    }}
    assert lite.resolve({"$ref": "#/$defs/outer", "title": "top"}, chain) == {"title": "top", "type": "string"}
    plain = {"type": "string"}
    assert lite.resolve(plain, plain) == {"type": "string"}


def test_repair_maps_punctuation_case_and_separator():
    """Enum strings move to the one listed value those three steps select."""
    lite = validator()
    status = {"type": "object", "properties": {"status": {"enum": ["pending", "in_progress"]}}}
    assert lite.repair({"status": "Pending"}, status) == {"status": "pending"}
    assert lite.repair({"status": " pending "}, status) == {"status": "pending"}
    assert lite.repair({"status": "in-progress"}, status) == {"status": "in_progress"}
    assert lite.repair({"status": "in progress"}, status) == {"status": "in_progress"}
    assert lite.repair({"status": "pending"}, status) == {"status": "pending"}
    ambiguous = {"enum": ["ab", "Ab"]}
    assert lite.repair("AB", ambiguous) == "AB"
    assert lite.repair(1, {"enum": ["a", 1]}) == 1
    assert lite.repair("A", {"enum": [1, "a"]}) == "a"
    listed = {"properties": {"note": {"$ref": "closed-lists#/outcomes"}}}
    assert lite.repair({"note": "UPDATED"}, listed) == {"note": "updated"}
    items = {"type": "array", "items": {"enum": ["pending"]}}
    assert lite.repair(["Pending", "pending"], items) == ["pending", "pending"]
    extras = {"additionalProperties": {"enum": ["a"]}}
    assert lite.repair({"x": "A"}, extras) == {"x": "a"}
    kept = {"additionalProperties": False, "properties": {}}
    assert lite.repair({"x": "A"}, kept) == {"x": "A"}
    nullable = {"oneOf": [{"enum": ["pending", "done"]}, {"type": "null"}]}
    assert lite.repair("Pending", nullable) == "pending"
    assert lite.repair(None, nullable) is None
    assert lite.repair("nope", nullable) == "nope"
    both = {"oneOf": [{"enum": ["pending"]}, {"type": "string"}]}
    assert lite.repair("Pending", both) == "Pending"


def test_repair_raises_only_when_a_bad_keyword_is_reached():
    """Repair walks the same reached schemas as validation."""
    lite = validator()
    with pytest.raises(lite.SchemaError):
        lite.repair({"a": []}, {"properties": {"a": {"minItems": 1}}})
    assert lite.repair({}, {"properties": {"a": {"minItems": 1}}}) == {}
    with pytest.raises(lite.SchemaError):
        lite.repair([], {"items": []})
    with pytest.raises(lite.SchemaError):
        lite.repair({}, {"properties": []})
    with pytest.raises(lite.SchemaError):
        lite.repair("x", {"oneOf": {}})
    with pytest.raises(lite.SchemaError):
        lite.repair("x", {"oneOf": [1]})
    assert lite.repair("x", {"x-other": 1, "x-format": "instant"}) == "x"
    assert lite.repair([], {"type": "array"}) == []


def test_a_boolean_is_never_equal_to_a_number_at_any_depth():
    """enum, const, and uniqueItems compare containers recursively with the same boolean rule."""
    lite = validator()
    assert lite.iter_errors([True], {"enum": [[1]]})[0]["problem"] == "not_in_list"
    assert lite.iter_errors({"a": True}, {"const": {"a": 1}})[0]["problem"] == "not_const"
    assert lite.iter_errors([[1], [True]], {"uniqueItems": True}) == []
    assert lite.iter_errors([[1], [1.0]], {"uniqueItems": True})[0]["problem"] == "not_unique"
    assert lite.iter_errors({"a": [1.0]}, {"const": {"a": [1]}}) == []
    assert lite.iter_errors({"a": 1}, {"const": {"b": 1}})[0]["problem"] == "not_const"
    assert lite.iter_errors([1, 2], {"const": [1]})[0]["problem"] == "not_const"
    assert lite.iter_errors([None], {"uniqueItems": True}) == []
    assert lite.iter_errors(["1", 1], {"uniqueItems": True}) == []


def test_unique_items_is_linear():
    """20,000 integers finish quickly and still find a repeated value."""
    lite = validator()
    started = time.monotonic()
    assert lite.iter_errors(list(range(20000)), {"uniqueItems": True}) == []
    assert lite.iter_errors(list(range(20000)) + [5], {"uniqueItems": True})[0]["problem"] == "not_unique"
    assert time.monotonic() - started < 2


def test_nesting_ceiling_is_64_levels():
    """Document depth, $ref recursion, and oneOf recursion stop with a typed error that names the path."""
    lite = validator()
    schema = {"$defs": {"n": {"type": ["object", "null"], "additionalProperties": {"$ref": "#/$defs/n"}}},
              "$ref": "#/$defs/n"}

    def nested(levels):
        value = None
        for _ in range(levels):
            value = {"a": value}
        return value

    assert lite.iter_errors(nested(60), schema) == []
    with pytest.raises(lite.SchemaError, match=r"\$\.a\.a"):
        lite.iter_errors(nested(200), schema)
    recursive = {"$defs": {"a": {"oneOf": [{"$ref": "#/$defs/a"}]}}, "$ref": "#/$defs/a"}
    with pytest.raises(lite.SchemaError, match="64"):
        lite.iter_errors(1, recursive)
    deep = nested(5000)
    with pytest.raises(lite.SchemaError, match="64"):
        lite.iter_errors(deep, {"enum": [1]})
    with pytest.raises(lite.SchemaError, match="64"):
        lite.iter_errors([deep], {"uniqueItems": True})


@pytest.mark.parametrize("schema", [
    {"type": [["a"]]},
    {"type": [{}]},
    {"minLength": "1"},
    {"maxLength": 1.5},
    {"minLength": True},
    {"minLength": -1},
    {"minimum": "0"},
    {"maximum": None},
    {"pattern": "("},
    {"pattern": 1},
    {"properties": {"a": True}},
    {"properties": {"a": []}},
    {"items": True},
    {"oneOf": [True]},
    {"required": [[]]},
    {"required": [1]},
    {"uniqueItems": "yes"},
    True,
])
def test_a_malformed_keyword_value_raises_schema_error(schema):
    """A wrong-typed keyword value is a SchemaError, never TypeError or re.error; no boolean subschema."""
    with pytest.raises(validator().SchemaError):
        validator().iter_errors({"a": 1}, schema)
    with pytest.raises(validator().SchemaError):
        validator().iter_errors("text", schema)


def test_repair_returns_a_copy_and_leaves_the_input_unchanged():
    """The caller's document is never mutated; every changed value is an enum member."""
    lite = validator()
    schema = {"type": "object", "properties": {
        "status": {"enum": ["pending", "done"]},
        "tags": {"type": "array", "items": {"enum": ["a", "b"]}},
        "extra": {"additionalProperties": {"enum": ["x"]}}}}
    document = {"status": "Pending", "tags": ["A", "b"], "extra": {"k": "X"}}
    before = copy.deepcopy(document)
    fixed = lite.repair(document, schema)
    assert document == before
    assert fixed is not document
    assert fixed == {"status": "pending", "tags": ["a", "b"], "extra": {"k": "x"}}
    assert fixed["tags"] is not document["tags"]
    untouched = lite.repair(["x"], {"items": {}})
    assert untouched == ["x"]
    assert lite.repair("Pending", {"enum": ["pending"]}) == "pending"
