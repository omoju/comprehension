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
after = modified + dt.timedelta(days=1)


def make_response(
    *,
    method: str = "GET",
    if_none_match: ETagSet | None = None,
    if_modified_since: dt.datetime | None = None,
    etag: ETag | None = None,
    last_modified: dt.datetime | None = None,
    exists: bool = True,
) -> Response:
    headers = Headers()

    if if_none_match is not None:
        headers["If-None-Match"] = if_none_match.to_header()

    if if_modified_since is not None:
        headers["If-Modified-Since"] = http_date(if_modified_since)

    request = EnvironBuilder(method=method, headers=headers).get_request()
    response = Response("Hello, World!")
    response.etag = etag
    response.last_modified = last_modified
    response.apply_conditions(request, exists=exists)
    return response


def test_get_with_matching_if_none_match_becomes_304() -> None:
    response = make_response(if_none_match=ETagSet(["a"]), etag=ETag("a"))
    assert response.status_code == 304


def test_post_with_matching_if_none_match_raises() -> None:
    with pytest.raises(PreconditionFailed):
        make_response(method="POST", if_none_match=ETagSet(["a"]), etag=ETag("a"))


def test_star_is_decided_by_exists_not_by_the_etag() -> None:
    # The response has no ETag in either call.
    present = make_response(if_none_match=ETagSet(star_tag=True), exists=True)
    assert present.status_code == 304

    absent = make_response(if_none_match=ETagSet(star_tag=True), exists=False)
    assert absent.status_code == 200


def test_get_with_equal_if_modified_since_becomes_304() -> None:
    response = make_response(if_modified_since=modified, last_modified=modified)
    assert response.status_code == 304


def test_post_ignores_if_modified_since() -> None:
    # The same header on GET gives 304; on POST the status stays 200.
    get = make_response(if_modified_since=after, last_modified=modified)
    assert get.status_code == 304

    post = make_response(
        method="POST", if_modified_since=after, last_modified=modified
    )
    assert post.status_code == 200


def test_unmatched_if_none_match_shadows_if_modified_since() -> None:
    response = make_response(
        if_none_match=ETagSet(["b"]),
        etag=ETag("a"),
        if_modified_since=modified,
        last_modified=modified,
    )
    assert response.status_code == 200
