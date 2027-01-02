"""Steps for the stored-time scenarios of features/lib/file_envelope.feature (R-LIB-012)."""

import importlib
from datetime import datetime

from pytest_bdd import given, then, when

from ..zone import host_zone

time_forms = importlib.import_module("agent_fleet_lib.time_forms")

_EXAMPLE = "2026-12-27T20:04:05Z"


@given("a host with a local offset of minus five hours")
def given_offset(context):
    """The host zone for this scenario is five hours west of UTC, with no daylight saving."""
    context["zone"] = "EST5"


@when("a tool stores a moment")
def when_store(context):
    """Store the specification's example instant in the host's local offset."""
    with host_zone(context["zone"]):
        context["stored"] = time_forms.parse(_EXAMPLE).instant


@then("the stored value has the form 2026-12-27T15:04:05-05:00")
def then_form(context):
    """The stored text is that instant at the host offset, to the second."""
    assert context["stored"] == "2026-12-27T15:04:05-05:00"


@then("the value has no Z and no fraction")
def then_plain(context):
    """A stored instant has a numeric offset and whole seconds."""
    assert "Z" not in context["stored"] and "." not in context["stored"]


@given("one file with two times written with different offsets for the same instant")
def given_pair(context):
    """Two stored writings of 2026-12-27 20:04:05 UTC."""
    context["times"] = ("2026-12-27T15:04:05-05:00", "2026-12-27T20:04:05+00:00")


@when("a tool compares them")
def when_compare(context):
    """Compare the instants, not the offset text."""
    left, right = context["times"]
    context["equal"] = time_forms.parse(left).instant == time_forms.parse(right).instant


@then("they are equal")
def then_equal(context):
    """The two writings are one instant."""
    assert context["equal"] is True


@given("a file whose name and id hold a compact time that differs from its timestamp field")
def given_file(context):
    """The name and the id carry one compact time; the timestamp field carries another instant."""
    context["file"] = {
        "name": "20261227T120000-0500",
        "id": "20261227T120000-0500",
        "timestamp": "2026-12-27T15:04:05-05:00",
    }


@when("a tool reads the moment of the file")
def when_read(context):
    """Read the moment from the record's timestamp field through parse; the name and the id are not read."""
    context["moment"] = time_forms.parse(context["file"]["timestamp"]).instant


@then("the moment is the value of the timestamp field")
def then_field(context):
    """The moment is the timestamp field, not the name or the id."""
    record = context["file"]
    assert datetime.fromisoformat(context["moment"]) == datetime.fromisoformat(record["timestamp"])
    assert context["moment"] != record["name"]
    assert context["moment"] != record["id"]


@given("a record with a required time field")
def given_required(context):
    """A record whose required time is not yet stored."""
    context["record"] = {"timestamp": None}


@when("a tool writes the record")
def when_write(context):
    """Write the current instant into the required field."""
    context["record"]["timestamp"] = time_forms.now()


@then("the time field holds an instant and is not null")
def then_written(context):
    """The written field is a stored instant."""
    value = context["record"]["timestamp"]
    assert value is not None
    assert time_forms.parse(value).instant == value
