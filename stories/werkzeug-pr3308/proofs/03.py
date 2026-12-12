from __future__ import annotations

import inspect

from werkzeug.datastructures.headers import Headers
from werkzeug.datastructures.range import Range
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers.response import Response


def make_pair(range: Range | None = None):
    headers = Headers()

    if range is not None:
        headers["Range"] = range.to_header()

    request = EnvironBuilder(method="GET", headers=headers).get_request()
    response = Response("0123456789", status=200)
    response.etag = None
    response.last_modified = None
    return request, response


def test_no_range_header_only_advertises_bytes() -> None:
    request, response = make_pair()
    assert "Accept-Ranges" not in response.headers

    response.apply_range(request)

    assert response.status_code == 200
    assert response.headers["Accept-Ranges"] == "bytes"
    assert "Content-Range" not in response.headers
    assert not response.content_range
    assert response.get_data(as_text=True) == "0123456789"


def test_bytes_0_4_cuts_ten_bytes_to_five() -> None:
    request, response = make_pair(Range("bytes", [(0, 5)]))
    assert request.environ["HTTP_RANGE"] == "bytes=0-4"

    response.apply_range(request)

    assert response.status_code == 206
    assert response.accept_ranges == "bytes"
    assert response.content_range.to_header() == "bytes 0-4/10"
    assert response.content_length == 5
    assert response.get_data(as_text=True) == "01234"


def test_apply_range_takes_only_the_request() -> None:
    # The complete length is read from the response, not passed in.
    params = list(inspect.signature(Response.apply_range).parameters)
    assert params == ["self", "request"]
