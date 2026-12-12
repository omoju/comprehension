from __future__ import annotations

import datetime
import pathlib

from werkzeug.datastructures import Headers
from werkzeug.http import http_date
from werkzeug.test import EnvironBuilder
from werkzeug.test import create_environ
from werkzeug.utils import send_file
from werkzeug.utils import send_from_directory
from werkzeug.wrappers import Request

# This file lives in tests/codestory/, the fixtures in tests/res/.
res_path = pathlib.Path(__file__).parent.parent / "res"
html_path = res_path / "index.html"


def test_send_from_directory_with_str_arguments_serves_the_file() -> None:
    # The "absent before" case: a str directory and a str name.
    with send_from_directory(str(res_path), "test.txt", create_environ()) as rv:
        assert rv.status_code == 200
        assert rv.headers["Content-Disposition"] == "inline; filename=test.txt"
        assert rv.mimetype == "text/plain"
        assert rv.content_length == 6
        assert rv.headers["Accept-Ranges"] == "bytes"
        assert "no-cache" in rv.headers["Cache-Control"]
        assert "ETag" in rv.headers
        assert rv.direct_passthrough
        rv.direct_passthrough = False
        assert rv.data == b"FOUND\n"


def test_send_file_with_str_path_serves_the_file() -> None:
    # The other "absent before" case: test_path with a str path.
    with send_file(str(html_path), create_environ()) as rv:
        assert rv.status_code == 200
        assert rv.mimetype == "text/html"
        assert rv.content_length == html_path.stat().st_size
        rv.direct_passthrough = False
        assert rv.data == html_path.read_bytes()


def test_send_from_directory_still_answers_304_to_if_modified_since() -> None:
    # Same request as the shipped test_no_cache_conditional_default, sent
    # through send_from_directory. Old route and new route both end at 304.
    environ = create_environ(
        headers={"If-Modified-Since": http_date(datetime.datetime(2020, 7, 12))}
    )

    with send_from_directory(
        str(res_path),
        "test.txt",
        environ,
        last_modified=datetime.datetime(2020, 7, 11),
    ) as rv:
        assert rv.status_code == 304
        assert "no-cache" in rv.headers["Cache-Control"]


def test_environ_builder_headers_forms_build_the_same_environ() -> None:
    # The only edit to EnvironBuilder.__init__ is the annotation on `headers`.
    # A Headers object, a list of pairs and a mapping all behave as before.
    forms = (
        Headers([("X-Test", "1")]),
        [("X-Test", "1")],
        {"X-Test": "1"},
    )

    for headers in forms:
        builder = EnvironBuilder(headers=headers)

        try:
            environ = builder.get_environ()
        finally:
            builder.close()

        assert environ["HTTP_X_TEST"] == "1"
        assert environ["REQUEST_METHOD"] == "GET"
        assert environ["PATH_INFO"] == "/"


def test_from_values_builds_the_same_request() -> None:
    # The setup of the test that fails on both sides: the request it builds
    # is the one the trace shows, before and after.
    request = Request.from_values("/bar?foo=baz", "http://example.com/test")
    assert request.url == "http://example.com/test/bar?foo=baz"
    assert request.method == "GET"

    secure = Request.from_values("/bar?foo=baz", "https://example.com/test")
    assert secure.url == "https://example.com/test/bar?foo=baz"
