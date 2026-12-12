from __future__ import annotations

import datetime as dt

import pytest

from werkzeug.datastructures.etag import ETag
from werkzeug.datastructures.etag import ETagSet
from werkzeug.datastructures.headers import Headers
from werkzeug.exceptions import PreconditionFailed
from werkzeug.http import http_date
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers.response import Response

modified = dt.datetime(2026, 9, 26, 8, 15, tzinfo=dt.timezone.utc)
before = modified - dt.timedelta(days=1)


def make_response(
    *,
    if_match: ETagSet | None = None,
    if_unmodified_since: dt.datetime | None = None,
    etag: ETag | None = None,
    last_modified: dt.datetime | None = None,
    exists: bool = True,
) -> Response:
    headers = Headers()

    if if_match is not None:
        headers["If-Match"] = if_match.to_header()

    if if_unmodified_since is not None:
        headers["If-Unmodified-Since"] = http_date(if_unmodified_since)

    request = EnvironBuilder(method="GET", headers=headers).get_request()
    response = Response("Hello, World!")
    response.etag = etag
    response.last_modified = last_modified
    # On the base this attribute does not exist: AttributeError.
    response.apply_conditions(request, exists=exists)
    return response


def test_matching_if_match_leaves_status_200() -> None:
    assert ETagSet(["a"]).to_header() == '"a"'
    response = make_response(if_match=ETagSet(["a"]), etag=ETag("a"))
    assert response.status_code == 200


def test_mismatched_if_match_raises_instead_of_setting_a_status() -> None:
    with pytest.raises(PreconditionFailed):
        make_response(if_match=ETagSet(["b"]), etag=ETag("a"))


def test_star_is_decided_by_exists_not_by_the_etag() -> None:
    # The response has no ETag in either call.
    response = make_response(if_match=ETagSet(star_tag=True), exists=True)
    assert response.status_code == 200

    with pytest.raises(PreconditionFailed):
        make_response(if_match=ETagSet(star_tag=True), exists=False)


def test_if_unmodified_since_same_instant_passes_and_a_day_before_raises() -> None:
    assert http_date(modified) == "Sat, 26 Sep 2026 08:15:00 GMT"
    assert http_date(before) == "Fri, 25 Sep 2026 08:15:00 GMT"

    response = make_response(if_unmodified_since=modified, last_modified=modified)
    assert response.status_code == 200

    with pytest.raises(PreconditionFailed):
        make_response(if_unmodified_since=before, last_modified=modified)


def test_matching_if_match_wins_over_stale_if_unmodified_since() -> None:
    response = make_response(
        if_match=ETagSet(["a"]),
        etag=ETag("a"),
        if_unmodified_since=before,
        last_modified=modified,
    )
    assert response.status_code == 200
