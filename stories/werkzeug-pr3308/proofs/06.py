from __future__ import annotations

import io
import os
import pathlib

import pytest

from werkzeug.datastructures import ETag
from werkzeug.test import create_environ
from werkzeug.utils import send_file

res_path = pathlib.Path(__file__).parent.parent / "res"
txt_path = res_path / "test.txt"
environ = create_environ()


def test_bytesio_alone_gets_octet_stream_and_its_size() -> None:
    # Base: TypeError, no name to detect a MIME type from.
    with send_file(io.BytesIO(b"test"), environ) as response:
        assert response.status_code == 200
        assert response.mimetype == "application/octet-stream"
        assert "Content-Disposition" not in response.headers
        assert response.content_length == 4
        assert response.last_modified is None


def test_open_file_supplies_name_size_and_mtime() -> None:
    # Base: the same TypeError; a file object's name was never consulted.
    mtime = os.stat(txt_path).st_mtime

    with txt_path.open("rb") as f, send_file(f, environ) as response:
        assert response.status_code == 200
        assert response.headers["Content-Disposition"] == "inline; filename=test.txt"
        assert response.mimetype == "text/plain"
        assert response.content_length == 6
        assert response.last_modified is not None
        assert abs(response.last_modified.timestamp() - mtime) <= 1


def test_position_is_reset_before_sending() -> None:
    # Base: the position is left at 2, so the body is b"st" under a length of 4.
    f = io.BytesIO(b"test")
    f.seek(2)

    with send_file(f, environ, mimetype="text/plain") as response:
        response.direct_passthrough = False
        assert response.content_length == 4
        assert response.get_data() == b"test"


def test_named_file_object_now_sets_x_sendfile() -> None:
    # Base: path is None for file objects, so no X-Sendfile header is set.
    with txt_path.open("rb") as f:
        with send_file(
            f, environ, mimetype="text/plain", use_x_sendfile=True
        ) as response:
            assert response.headers.get("X-Sendfile") == f.name
            assert not response.response


def test_equal_length_buffers_share_an_etag() -> None:
    # Base: TypeError on the first call; file objects never got an ETag.
    with send_file(io.BytesIO(b"abcd"), environ) as first:
        tag = first.headers["ETag"]

    assert tag == '"4"'
    revalidate = create_environ(headers={"If-None-Match": tag})

    with send_file(io.BytesIO(b"wxyz"), revalidate) as second:
        assert second.status_code == 304


def test_passed_etag_object_is_replaced_by_a_generated_one() -> None:
    # Only str is special-cased; an ETag object falls into the generate branch.
    with send_file(io.BytesIO(b"test"), environ, etag=ETag("custom")) as response:
        assert response.headers["ETag"] == '"4"'


def test_descriptor_backed_file_needs_a_download_name() -> None:
    # Base: with a mimetype given, this call returns a 200 response.
    fd = os.open(txt_path, os.O_RDONLY)

    with os.fdopen(fd, "rb") as f:
        assert f.name == fd

        with pytest.raises(TypeError):
            send_file(f, environ, mimetype="text/plain")

        with send_file(
            f, environ, mimetype="text/plain", download_name="test.txt"
        ) as response:
            assert response.status_code == 200
            assert response.content_length == 6
