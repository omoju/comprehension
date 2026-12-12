from __future__ import annotations

import datetime as dt
import pathlib

import pytest

from werkzeug.datastructures import ETag
from werkzeug.datastructures.headers import Headers
from werkzeug.datastructures.range import IfRange
from werkzeug.datastructures.range import Range
from werkzeug.http import http_date
from werkzeug.test import create_environ
from werkzeug.test import EnvironBuilder
from werkzeug.utils import send_file
from werkzeug.wrappers.response import Response

txt_path = pathlib.Path(__file__).resolve().parent.parent / "res" / "test.txt"

five = Range("bytes", [(0, 5)])
modified = dt.datetime(2026, 9, 26, 8, 15, tzinfo=dt.timezone.utc)
before = modified - dt.timedelta(days=1)
after = modified + dt.timedelta(days=1)


def make_response(
    *,
    method: str = "GET",
    if_range: IfRange | None = None,
    range: Range | None = None,
    status: int = 200,
    length: int | None = -1,
    etag: ETag | None = None,
    last_modified: dt.datetime | None = None,
) -> Response:
    headers = Headers()

    if if_range is not None:
        headers["If-Range"] = if_range.to_header()

    if range is not None:
        headers["Range"] = range.to_header()

    request = EnvironBuilder(method=method, headers=headers).get_request()
    response = Response("0123456789", status=status)

    if length != -1:
        response.content_length = length

    response.etag = etag
    response.last_modified = last_modified
    response.apply_range(request)
    return response


def assert_left_alone(response: Response, status: int = 200) -> None:
    assert response.status_code == status
    assert response.accept_ranges == "bytes"
    assert not response.content_range
    assert response.get_data(as_text=True) == "0123456789"


def assert_cut(response: Response) -> None:
    assert response.status_code == 206
    assert response.content_range.to_header() == "bytes 0-4/10"
    assert response.content_length == 5
    assert response.get_data(as_text=True) == "01234"


def test_already_304_is_left_alone() -> None:
    assert_left_alone(make_response(range=five, status=304), status=304)


@pytest.mark.parametrize("method", ["POST", "HEAD"])
def test_only_get_is_cut(method: str) -> None:
    assert_left_alone(make_response(method=method, range=five))


def test_other_unit_is_ignored() -> None:
    assert_left_alone(make_response(range=Range("other", [(0, 5)])))


@pytest.mark.parametrize("length", [None, 0])
def test_no_length_is_left_alone(length: int | None) -> None:
    assert_left_alone(make_response(range=five, length=length))


def test_if_range_strong_etag_match_is_cut() -> None:
    assert_cut(make_response(range=five, if_range=IfRange(etag="a"), etag=ETag("a")))


@pytest.mark.parametrize("etag", [ETag("b"), ETag("a", weak=True), None])
def test_if_range_etag_mismatch_is_left_alone(etag: ETag | None) -> None:
    assert_left_alone(
        make_response(range=five, if_range=IfRange(etag="a"), etag=etag)
    )


def test_if_range_identical_date_is_cut() -> None:
    assert_cut(
        make_response(
            range=five, if_range=IfRange(date=modified), last_modified=modified
        )
    )


@pytest.mark.parametrize("last_modified", [before, after, None])
def test_if_range_other_date_is_left_alone(
    last_modified: dt.datetime | None,
) -> None:
    assert_left_alone(
        make_response(
            range=five, if_range=IfRange(date=modified), last_modified=last_modified
        )
    )


def test_if_range_check_directly() -> None:
    assert IfRange(etag="a").check(ETag("a"), None) is True
    assert IfRange(etag="a").check(ETag("a", weak=True), None) is False
    assert IfRange(etag="a").check(ETag("b"), None) is False
    assert IfRange(etag="a").check(None, modified) is False
    assert IfRange(date=modified).check(None, modified) is True
    assert IfRange(date=modified).check(None, before) is False
    assert IfRange(date=modified).check(None, after) is False
    assert IfRange().check(ETag("a"), modified) is False


def test_send_file_not_modified_wins_over_range() -> None:
    # send_file exists on both sides. The base applied the range first and
    # answered 206; the head checks the precondition first and stays at 304.
    environ = create_environ(
        headers={"If-None-Match": '"cs-tag"', "Range": "bytes=0-4"}
    )

    with send_file(txt_path, environ, etag="cs-tag") as rv:
        assert rv.status_code == 304
        assert rv.accept_ranges == "bytes"
        assert not rv.content_range


def test_send_file_if_range_date_must_match_exactly() -> None:
    environ = create_environ(
        headers={"If-Range": http_date(modified), "Range": "bytes=0-4"}
    )

    # Last-Modified a day older than the If-Range date: the base's "<=" applied
    # the range (206); the head requires equality and keeps the full body.
    with send_file(txt_path, environ, last_modified=before) as rv:
        assert rv.status_code == 200
        assert not rv.content_range
        assert rv.content_length == 6

    # Control: an identical date still gets the slice.
    with send_file(txt_path, environ, last_modified=modified) as rv:
        assert rv.status_code == 206
        assert rv.content_range.to_header() == "bytes 0-4/6"
