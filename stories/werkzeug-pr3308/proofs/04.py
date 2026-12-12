from __future__ import annotations

import pytest

from werkzeug.datastructures.headers import Headers
from werkzeug.datastructures.range import Range
from werkzeug.exceptions import RequestedRangeNotSatisfiable
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers.response import Response


def build(range_: Range, expect_header: str) -> tuple[Response, object]:
    """The same pair tests/test_apply_range.py builds: a GET with a Range
    header, and a ten-byte 200 response."""
    headers = Headers()
    headers["Range"] = range_.to_header()
    assert headers["Range"] == expect_header
    request = EnvironBuilder(method="GET", headers=headers).get_request()
    response = Response("0123456789", status=200)
    return response, request


def test_stop_past_the_end_is_clamped() -> None:
    response, request = build(Range("bytes", [(7, 101)]), "bytes=7-100")
    response.apply_range(request)
    assert response.status_code == 206
    assert response.content_range.to_header() == "bytes 7-9/10"
    assert response.content_length == 3


def test_oversized_suffix_becomes_the_whole_body() -> None:
    response, request = build(Range("bytes", [(-100, None)]), "bytes=-100")
    response.apply_range(request)
    assert response.status_code == 206
    assert response.content_range.to_header() == "bytes 0-9/10"
    assert response.content_length == 10


def test_start_past_the_end_is_refused() -> None:
    response, request = build(Range("bytes", [(20, None)]), "bytes=20-")

    with pytest.raises(RequestedRangeNotSatisfiable) as exc_info:
        response.apply_range(request)

    assert exc_info.value.length == 10
    # The header was advertised before the raise; nothing else was applied.
    assert response.accept_ranges == "bytes"
    assert response.status_code == 200


def test_only_the_first_range_is_used() -> None:
    response, request = build(Range("bytes", [(0, 5), (5, 10)]), "bytes=0-4,5-9")
    response.apply_range(request)
    assert response.status_code == 206
    assert response.content_range.to_header() == "bytes 0-4/10"
    assert response.content_length == 5


def test_at_range_level_only_the_oversized_suffix_is_new() -> None:
    # By the base code these three already hold before the change.
    stop = Range("bytes", [(7, 101)]).make_content_range(10)
    assert stop is not None
    assert stop.to_header() == "bytes 7-9/10"
    assert Range("bytes", [(20, None)]).make_content_range(10) is None
    first = Range("bytes", [(0, 5), (5, 10)]).make_content_range(10)
    assert first is not None
    assert first.to_header() == "bytes 0-4/10"

    # This one returned None on the base (start -90 failed the validity check).
    suffix = Range("bytes", [(-100, None)]).make_content_range(10)
    assert suffix is not None
    assert (suffix.start, suffix.stop, suffix.length) == (0, 10, 10)
    assert suffix.to_header() == "bytes 0-9/10"


def test_suffix_on_empty_content_now_yields_a_zero_width_range() -> None:
    # Pins the head as it stands: the base returned None here.
    empty = Range("bytes", [(-5, None)]).make_content_range(0)
    assert empty is not None
    assert (empty.start, empty.stop, empty.length) == (0, 0, 0)
    assert empty.to_header() == "bytes 0--1/0"
