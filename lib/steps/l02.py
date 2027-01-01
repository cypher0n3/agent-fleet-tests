"""Steps for the stored-time scenarios of features/lib/file_envelope.feature (R-LIB-012)."""

import os
import time
from contextlib import contextmanager
from datetime import datetime, timezone

from pytest_bdd import given, then, when

from agent_fleet_lib import time_forms

_EXAMPLE = datetime(2026, 12, 27, 20, 4, 5, tzinfo=timezone.utc)


@contextmanager
def host_zone(name):
    """Use one host zone for a step or a test, then put the previous zone back."""
    saved = os.environ.get("TZ")
    os.environ["TZ"] = name
    time.tzset()
    try:
        yield
    finally:
        if saved is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = saved
        time.tzset()


@given("a host with a local offset of minus five hours")
def given_offset(context):
    """The host zone for this scenario is five hours west of UTC, with no daylight saving."""
    context["zone"] = "EST5"


@when("a tool stores a moment")
def when_store(context):
    """Store the specification's example instant in the host's local offset."""
    with host_zone(context["zone"]):
        context["stored"] = time_forms.format_instant(_EXAMPLE)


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
    """Read the moment from the timestamp field."""
    context["moment"] = time_forms.read_moment(context["file"])


@then("the moment is the value of the timestamp field")
def then_field(context):
    """The moment is the timestamp field, not the name or the id."""
    record = context["file"]
    assert context["moment"] == record["timestamp"]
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
