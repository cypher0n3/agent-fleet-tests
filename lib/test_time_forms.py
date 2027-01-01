"""Stored instants use one local-offset form (R-LIB-012).

The scenarios of features/lib/file_envelope.feature that carry R-LIB-012 run through the steps of steps/l02.py.
`parse` reads the input forms specified for `parse_timestamp`.
"""

import importlib
import re

import pytest
from pytest_bdd import scenario

from .zone import host_zone

time_forms = importlib.import_module("agent_fleet_lib.time_forms")

pytest_plugins = ["tests.lib.steps.l02"]
FEATURE = "lib/file_envelope.feature"
STORED = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")


@scenario(FEATURE, "A stored instant has the local offset and whole seconds")
def test_stored_instant_has_local_offset_and_whole_seconds():
    """R-LIB-012: a stored moment is the host offset, to the second."""


@scenario(FEATURE, "Instants with different offsets compare as instants")
def test_instants_with_different_offsets_compare_as_instants():
    """R-LIB-012: two offsets of one instant compare equal."""


@scenario(FEATURE, "A time is read only from a timestamp field")
def test_a_time_is_read_only_from_a_timestamp_field():
    """R-LIB-012: the moment is the timestamp field, not the name or the id."""


@scenario(FEATURE, "A required time is never stored as null")
def test_a_required_time_is_never_stored_as_null():
    """R-LIB-012: a written required time is an instant."""


def test_now_has_local_offset_and_whole_seconds():
    """R-LIB-012: now() is the host offset to the whole second, never Z and never a fraction."""
    with host_zone("EST5"):
        text = time_forms.now()
    assert STORED.fullmatch(text)
    assert text.endswith("-05:00")
    assert "Z" not in text and "." not in text


@pytest.mark.parametrize("given, utc", [
    ("2026-03-04T05:06:07Z", "2026-03-04T05:06:07+00:00"),
    ("2026-03-04T05:06:07z", "2026-03-04T05:06:07+00:00"),
    ("2026-03-04 05:06", "2026-03-04T05:06:00+00:00"),
    ("2026-03-04t05:06:07.123456", "2026-03-04T05:06:07+00:00"),
    ("2026-03-04T05:06:07.999999999Z", "2026-03-04T05:06:07+00:00"),
    ("2026-03-04T05:06:07+0100", "2026-03-04T04:06:07+00:00"),
    ("2026-03-04T05:06:07+01", "2026-03-04T04:06:07+00:00"),
    ("2026-03-04T05:06:07-0500", "2026-03-04T10:06:07+00:00"),
    ("2026-03-04T05:06:07-05", "2026-03-04T10:06:07+00:00"),
    ("2026-03-04T05:06:07+00:00:00", "2026-03-04T05:06:07+00:00"),
    ("  2026-03-04T05:06:07Z", "2026-03-04T05:06:07+00:00"),
])
def test_parse_reads_input_forms_as_the_local_instant(given, utc):
    """R-LIB-012: parse_timestamp forms become the host's local offset, to the second, with a defaulted note."""
    with host_zone("UTC"):
        parsed = time_forms.parse(given)
    assert parsed.instant == utc
    assert parsed.note == {"code": "defaulted", "from": given, "to": utc}


def test_a_canonical_instant_with_the_host_offset_has_no_note():
    """R-LIB-012: no note only when the input text is exactly the stored text."""
    text = "2026-03-04T05:06:07+00:00"
    with host_zone("UTC"):
        parsed = time_forms.parse(text)
    assert parsed.instant == text
    assert parsed.note is None


def test_surrounding_whitespace_is_noted():
    """R-LIB-012: the stored text differs from the input text as given, so a defaulted note is returned."""
    text = "2026-03-04T05:06:07+00:00"
    with host_zone("UTC"):
        parsed = time_forms.parse(f"  {text}  ")
    assert parsed.instant == text
    assert parsed.note == {"code": "defaulted", "from": f"  {text}  ", "to": text}


def test_a_canonical_instant_in_another_offset_is_noted():
    """R-LIB-012: an offset converted to the host's is a normalized value and gets a note."""
    with host_zone("UTC"):
        parsed = time_forms.parse("2026-03-04T05:06:07-05:00")
    assert parsed.instant == "2026-03-04T10:06:07+00:00"
    assert parsed.note == {"code": "defaulted", "from": "2026-03-04T05:06:07-05:00", "to": parsed.instant}


def test_parse_converts_a_zulu_instant_to_the_host_offset():
    """R-LIB-012: Z is an input form; the stored form uses the host offset."""
    with host_zone("EST5"):
        parsed = time_forms.parse("2026-12-27T20:04:05Z")
    assert parsed.instant == "2026-12-27T15:04:05-05:00"
    assert parsed.note["code"] == "defaulted"


def test_different_offsets_of_one_instant_parse_equal():
    """R-LIB-012: instants compare as instants."""
    left = time_forms.parse("2026-12-27T15:04:05-05:00")
    right = time_forms.parse("2026-12-27T20:04:05+00:00")
    assert left.instant == right.instant


@pytest.mark.parametrize("text", [
    "2026-03-04", "yesterday", "", "   ", "2026-03-04T", "2026-02-30T00:00:00Z", "2026-03-04T25:00:00Z",
    "not-a-t", "2026 13",
])
def test_a_date_or_an_impossible_value_names_the_accepted_form(text):
    """R-LIB-012: a date alone or an impossible value is a usage error naming the accepted form."""
    with pytest.raises(ValueError, match="YYYY-MM-DDTHH:MM"):
        time_forms.parse(text)


@pytest.mark.parametrize("text", ["0001-01-01T00:30:00+02:00", "9999-12-31T23:30:00-02:00"])
def test_a_utc_year_outside_1_through_9999_is_a_usage_error(text):
    """R-LIB-012: a value whose UTC conversion falls outside years 1 through 9999 is a usage error."""
    with pytest.raises(ValueError, match="years 1 through 9999"):
        time_forms.parse(text)


@pytest.mark.parametrize("given, utc", [
    ("2026-10-01T09+02:00", "2026-10-01T07:00:00+00:00"),
    ("20261001T090000Z", "2026-10-01T09:00:00+00:00"),
    ("2026-W40-4T09:00Z", "2026-10-01T09:00:00+00:00"),
])
def test_parse_reads_the_fromisoformat_forms(given, utc):
    """R-LIB-012: parse_timestamp accepts anything datetime.fromisoformat accepts with a time part."""
    with host_zone("UTC"):
        parsed = time_forms.parse(given)
    assert parsed.instant == utc
    assert parsed.note["from"] == given


def test_a_fraction_without_seconds_is_refused():
    """R-LIB-012: a fraction follows seconds only."""
    with pytest.raises(ValueError, match="YYYY-MM-DDTHH:MM"):
        time_forms.parse("2026-12-27T15:04.5")


@pytest.mark.parametrize("zone", ["Europe/Paris", "Asia/Kolkata", "EST5"])
@pytest.mark.parametrize("text", ["9999-12-31T23:59:59Z", "0001-01-01T00:00:00Z", "0001-01-01T00:00:00-12:00"])
def test_boundary_instants_are_stored_exactly_or_refused(zone, text):
    """R-LIB-012: no boundary year escapes as OverflowError, and a stored value is always ±HH:MM."""
    with host_zone(zone):
        try:
            parsed = time_forms.parse(text)
        except ValueError as err:
            assert "YYYY-MM-DDTHH:MM" in str(err)
            return
    assert STORED.fullmatch(parsed.instant)


@pytest.mark.parametrize("zone, text", [
    ("Europe/Paris", "9999-12-31T23:59:59Z"),
    ("EST5", "0001-01-01T00:00:00Z"),
    ("Europe/Paris", "0001-01-01T00:00:00Z"),
    ("Asia/Kolkata", "0001-01-01T00:00:00Z"),
])
def test_an_instant_the_host_cannot_store_exactly_is_a_usage_error(zone, text):
    """R-LIB-012: a local year out of range, or a local offset with seconds, is refused naming the form."""
    with host_zone(zone), pytest.raises(ValueError, match="YYYY-MM-DDTHH:MM"):
        time_forms.parse(text)


def test_an_ordinary_instant_is_stored_under_a_half_hour_zone():
    """R-LIB-012: a whole-minute offset such as +05:30 is stored exactly."""
    with host_zone("Asia/Kolkata"):
        assert time_forms.parse("2026-12-27T20:04:05Z").instant == "2026-12-28T01:34:05+05:30"
