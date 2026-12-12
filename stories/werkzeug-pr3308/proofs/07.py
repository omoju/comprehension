from __future__ import annotations

import datetime
import os
from zlib import adler32

import pytest

from werkzeug.exceptions import PreconditionFailed
from werkzeug.test import create_environ
from werkzeug.utils import send_file
from werkzeug.wrappers.response import Response

MTIME = 1_700_000_000
NEW_ETAG = '"1700000000.0-4"'


def make_file(directory, name="test.txt", data=b"test"):
    directory.mkdir(exist_ok=True)
    path = directory / name
    path.write_bytes(data)
    os.utime(path, (MTIME, MTIME))
    return path


def test_etag_is_mtime_and_size_with_no_path_part(tmp_path):
    first = make_file(tmp_path / "a")
    second = make_file(tmp_path / "b")

    with send_file(first, create_environ()) as rv:
        first_etag = rv.headers["ETag"]
        assert rv.status_code == 200

    with send_file(second, create_environ()) as rv:
        second_etag = rv.headers["ETag"]

    # mtime and size only: one hyphen, and the directory no longer matters.
    assert first_etag == NEW_ETAG
    assert first_etag.count("-") == 1
    assert second_etag == first_etag

    with send_file(first, create_environ(), etag=False) as rv:
        assert "ETag" not in rv.headers

    with send_file(first, create_environ(), etag="unique") as rv:
        assert rv.headers["ETag"] == '"unique"'


def test_send_file_takes_the_new_route(tmp_path, monkeypatch):
    path = make_file(tmp_path / "a")
    calls = []
    real_conditions = Response.apply_conditions
    real_range = Response.apply_range

    def spy_conditions(self, request, **kwargs):
        calls.append("apply_conditions")
        return real_conditions(self, request, **kwargs)

    def spy_range(self, request):
        calls.append("apply_range")
        return real_range(self, request)

    def spy_make_conditional(self, *args, **kwargs):
        calls.append("make_conditional")
        return self

    monkeypatch.setattr(Response, "apply_conditions", spy_conditions)
    monkeypatch.setattr(Response, "apply_range", spy_range)
    monkeypatch.setattr(Response, "make_conditional", spy_make_conditional)

    with send_file(path, create_environ()) as rv:
        assert calls == ["apply_conditions", "apply_range"]
        assert rv.status_code == 200
        assert rv.accept_ranges == "bytes"


def test_no_date_header_is_added(tmp_path):
    path = make_file(tmp_path / "a")

    with send_file(path, create_environ()) as rv:
        assert "Date" not in rv.headers
        assert rv.headers["Content-Length"] == "4"


def test_failed_if_match_raises_out_of_send_file(tmp_path):
    path = make_file(tmp_path / "a")
    environ = create_environ(headers={"If-Match": '"something-else"'})

    with pytest.raises(PreconditionFailed):
        send_file(path, environ)


def test_new_etag_is_the_validator_clients_must_send(tmp_path):
    path = make_file(tmp_path / "a")

    with send_file(path, create_environ(headers={"If-Match": NEW_ETAG})) as rv:
        assert rv.status_code == 200

    with send_file(path, create_environ(headers={"If-None-Match": NEW_ETAG})) as rv:
        assert rv.status_code == 304


def test_old_three_part_etag_no_longer_revalidates(tmp_path):
    path = make_file(tmp_path / "a")
    check = adler32(os.path.abspath(path).encode()) & 0xFFFFFFFF
    old_etag = f'"1700000000.0-4-{check}"'

    with send_file(path, create_environ(headers={"If-None-Match": old_etag})) as rv:
        assert rv.status_code == 200
        assert rv.headers["ETag"] == NEW_ETAG


def test_caller_last_modified_feeds_the_etag(tmp_path):
    path = make_file(tmp_path / "a")
    stamp = datetime.datetime(1999, 1, 1, tzinfo=datetime.timezone.utc)

    with send_file(path, create_environ(), last_modified=stamp) as rv:
        assert rv.last_modified == stamp
        assert rv.headers["ETag"] == '"915148800.0-4"'
