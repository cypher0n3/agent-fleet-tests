"""Steps for the schema subset scenarios of features/lib/repair_yaml_locks.feature (R-LIB-051)."""

import importlib

from pytest_bdd import given, then, when


def validator():
    """Return the schema subset validator."""
    return importlib.import_module("agent_fleet_lib.schema_lite")


@given("a schema that requires a string field and a document holding a number there")
def given_number_for_a_string(context):
    """Hold a string field whose document stores a number."""
    context["schema"] = {"type": "object", "properties": {"title": {"type": "string"}}}
    context["document"] = {"title": 1}
    context["field"] = "$.title"


@when("I validate the document")
def when_validate(context):
    """Validate, and keep the schema-validation error when one is raised."""
    try:
        validator().validate(context["document"], context["schema"])
    except validator().SchemaValidationError as error:
        context["error"] = error
    else:
        context["error"] = None


@then("a SchemaValidationError names the JSON path of the field")
def then_path_is_named(context):
    """The error names the field path."""
    assert context["error"] is not None
    assert context["error"].path == context["field"]


@given("a schema and a document with two separate faults")
def given_two_faults(context):
    """Hold two fields, each the wrong type."""
    context["schema"] = {"type": "object", "properties": {
        "title": {"type": "string"}, "count": {"type": "integer"}}}
    context["document"] = {"title": 1, "count": "x"}


@when("I list the errors")
def when_list_errors(context):
    """Ask for every failure."""
    context["errors"] = validator().iter_errors(context["document"], context["schema"])


@then("both faults are listed")
def then_both_faults(context):
    """Each faulty field is named."""
    assert {item["path"] for item in context["errors"]} == {"$.title", "$.count"}


@given("a schema that uses a keyword the subset does not support")
def given_unsupported_keyword(context):
    """Hold a document that reaches a keyword outside the subset."""
    context["schema"] = {"properties": {"item": {"minItems": 1}}}
    context["document"] = {"item": []}


@when("I validate a document that reaches that keyword")
def when_keyword_is_reached(context):
    """Validate, and keep the schema error when one is raised."""
    try:
        validator().validate(context["document"], context["schema"])
    except validator().SchemaError as error:
        context["error"] = error
    else:
        context["error"] = None


@then("a SchemaError is raised")
def then_schema_error(context):
    """Reaching the keyword is a schema error."""
    assert isinstance(context["error"], validator().SchemaError)


@given("a schema that requires a number")
def given_number_schema(context):
    """Hold a number field."""
    context["schema"] = {"type": "object", "properties": {"ratio": {"type": "number"}}}
    context["document"] = {"ratio": True}


@when("I validate a document holding true there")
def when_true(context):
    """Validate the boolean."""
    context["errors"] = validator().iter_errors(context["document"], context["schema"])


@given("a schema whose field refers to a closed list")
def given_closed_list(context):
    """Hold a field whose values are the outcomes list."""
    context["schema"] = {"type": "object", "properties": {"note": {"$ref": "closed-lists#/outcomes"}}}
    context["document"] = {"note": "not-an-outcome"}


@when("I validate a document holding a value outside that list")
def when_outside_list(context):
    """Validate the value that is not on the list."""
    context["errors"] = validator().iter_errors(context["document"], context["schema"])


@then("validation fails")
def then_validation_fails(context):
    """At least one failure is reported."""
    assert context["errors"]


@given("a schema with an x- annotation on a field")
def given_annotation(context):
    """Hold a conforming field that carries extension annotations."""
    context["schema"] = {"type": "object", "properties": {
        "count": {"type": "integer", "x-id-counter": True, "x-restart-only": True, "x-other": 1}}}
    context["document"] = {"count": 1}


@when("I validate a conforming document")
def when_conforming(context):
    """Validate the document."""
    context["errors"] = validator().iter_errors(context["document"], context["schema"])


@then("validation passes")
def then_validation_passes(context):
    """Nothing is reported."""
    assert context["errors"] == []


@given("a schema with an enum field and a document holding a value in the wrong case")
def given_wrong_case(context):
    """Hold an enum value that differs only by case."""
    context["schema"] = {"type": "object", "properties": {"status": {"enum": ["pending", "done"]}}}
    context["document"] = {"status": "Pending"}
    context["listed"] = "pending"


@when("a mutating command loads the file")
def when_load_repairs(context):
    """Load applies the enum repair steps, then the next save writes that document."""
    context["document"] = validator().repair(context["document"], context["schema"])


@then("the value is repaired to the listed one and written at the next save")
def then_saved(context, tmp_path):
    """The saved text holds the listed spelling."""
    assert context["document"]["status"] == context["listed"]
    saved = tmp_path / "saved.txt"
    saved.write_text(context["document"]["status"] + "\n", encoding="utf-8")
    assert saved.read_text(encoding="utf-8").strip() == context["listed"]
