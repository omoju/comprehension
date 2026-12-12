# Chapter 7 · One file on disk, two routes: the old ETag and the new

> **Before:** This is the one place the trace shows the old machinery run. For `tests/res/test.txt`, base `send_file` sets ETag `'1797013337.9751413-6-259007544'` (mtime, size, adler32 of the path), then calls `make_conditional(environ, accept_ranges=True, complete_length=6)`. That adds a Date header, calls `_process_range_request` (returns `False`), calls `is_resource_modified` with the quoted ETag and the Last-Modified string (returns `True`), and leaves status 200. The header has two hyphens, so the new assertion fails with `assert 2 == 1`.

> **After:** Head `send_file` builds the ETag from Last-Modified and size only: the header reads `"1797013339.582408-6"`, one hyphen. `make_conditional`, `_process_range_request` and `is_resource_modified` are not called. The head goes through `Request(environ)`, `apply_conditions` and `apply_range` instead, and no Date header is added. The test's other two calls follow: `etag=False` leaves no ETag header, and `etag='unique'` gives `"unique"`.

## What walks in

One file on disk, `tests/res/test.txt`, six bytes long, arrives as a `PosixPath` with a plain GET environ. [`test_etag`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_send_file.py#L148-L156) sends it three times: once with the default `etag=True`, once with `etag=False`, once with `etag="unique"`.

Chapter 6 asked what the ETag looks like now that it no longer needs a path. This file has a path on both sides, so the ETag can be compared directly.

## The one run where the old route is visible

In every earlier chapter the base stopped at a missing method or a `TypeError` before any old logic ran. Here it does not. Base `send_file` accepts a path and returns a 200 response. The test fails only at its assertion, which this change [edited from two hyphens](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/tests/test_send_file.py#L147-L149) to [one](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_send_file.py#L148-L150). So the trace holds a full base run of the route the change removes.

## The base route

The trace follows the file through base `send_file` call by call.

1. `Headers.set` builds `'inline; filename=test.txt'`, `wrap_file` returns the opened reader, and `Response.__init__` receives `mimetype='text/plain'`. Content-Length is set to `6`.
2. The response's own cache control is fetched and `no-cache` is set on it.
3. The ETag is set from the string `'1797013337.9751413-6-259007544'`. Those are the three parts of [the base formula](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L499-L503): the file's mtime, its size, and an adler32 checksum of its path.
4. [`make_conditional` is called](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L505-L512) with `accept_ranges=True, complete_length=6`.

Inside `make_conditional`, the trace shows [its whole body](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L774-L799) at work:

- `'Date' in headers` returns `False`, so `http_date()` produces `'Fri, 11 Dec 2026 18:25:28 GMT'` and [a Date header is written](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L780-L781).
- `_process_range_request` returns `False`. Its inner calls are folded. By the code, it [set Accept-Ranges and found no Range header](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L697-L706).
- The ETag and Last-Modified are read back out of the headers as strings: `'"1797013337.9751413-6-259007544"'` and `'Fri, 11 Dec 2026 18:22:17 GMT'`.
- `is_resource_modified` receives those two strings and returns `True`. The request carries no precondition, so [the 412-or-304 branch](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L783-L791) is skipped.
- `'Content-Length' in headers` returns `True`, so no length is calculated.

The status reads `200` and the response is returned.

## The head route

On the head the same file takes [the path branch](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L414-L418), which keeps the size and, when the caller gave none, takes `last_modified` from the stat. The ETag is then [joined from whichever of those two are known](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L520-L534). The path is no longer part of it. The changelog [says so](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/CHANGES.rst#L224).

The conditional step is now [a `Request` built from the environ, then `apply_conditions`, then `apply_range`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L536-L546). For this test the trace folds the head's inner calls and shows only each `send_file` call and its `<Response streamed [200 OK]>`. The same route for a path argument is shown call by call in chapter 6's `test_path` run. The run's list of functions the head never reaches includes `make_conditional`.

Every line from `make_conditional` down to `is_resource_modified` is base-only in the trace. On the head, nothing writes a Date header on the way to this response. That last point is read from the code, and the proof below checks it.

## The header that comes out

The test reads `headers['ETag']`, and the trace shows the two values on one call:

| | ETag header |
|---|---|
| base | `"1797013337.9751413-6-259007544"` |
| head | `"1797013339.582408-6"` |

The two mtimes differ by about two seconds. That is not the change. The paths in the trace name two separate checkouts, `werkzeug-671537e0e5` and `werkzeug-6b4134a972`, so by inference each has its own copy of the file. The third segment, `259007544`, is gone on the head, and that is the change.

On the base the `with` block exits carrying the `AssertionError`, and the test ends there. On the head it goes on to the other two calls:

- `send_file(..., etag=False)` returns a 200 response, and `'ETag' in headers` is `False`.
- `send_file(..., etag='unique')` returns a 200 response, and `headers['ETag']` is `'"unique"'`.

The base never reached these in this run. By the code, the [`str` and falsy branches](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L499-L501) behaved the same way there.

> **For the reviewer:** The ETag changes for every file served through `send_file`. A client holding an old three-part ETag gets one full 200 after the upgrade, then revalidates normally. A caller-supplied `last_modified` now feeds the ETag. On the base the ETag [always used the file's real mtime](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L501-L503). A caller who passes a fixed `last_modified` now gets an ETag that changes only when the size changes. Both points are read from the diff and pinned by the proof below. Ask the author whether the second is intended.

## What else changed on the way

The test sends no preconditions, so it cannot show how the two routes differ when a request does. The code can.

The base caught [only `RequestedRangeNotSatisfiable`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L506-L512). A failed If-Match never raised. `make_conditional` [set status 412](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L788-L789) and `send_file` returned the response.

The head wraps both new calls in [`except HTTPException`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L541-L546), which closes the response and re-raises. Chapter 1 showed that `apply_conditions` [raises `PreconditionFailed`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L679-L685) for a failed If-Match. So that exception now leaves `send_file`.

This answers chapter 1's question about what `send_file` calls now. It calls `apply_conditions`, then `apply_range`. Any HTTP exception from either closes the file and propagates to the caller.

Two things stay as they were, by the code:

- Accept-Ranges is still `bytes`. The base set it [inside `_process_range_request`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L700-L703). The head sets it [as `apply_range`'s first statement](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L735).
- A 304 still has its [X-Sendfile header removed](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L548-L549).

> **For the reviewer:** A request with a non-matching If-Match used to get a response object with status 412 back from `send_file`. It now gets a `PreconditionFailed` exception. A framework that turns HTTP exceptions into responses still answers 412, though with the exception's body and without the file's headers. A bare WSGI app calling `send_file` must now catch it. No shipped test sends If-Match through `send_file`. The proof below pins the raise.

> **For the reviewer:** `send_file` no longer adds a Date header. The trace shows the base writing `'Fri, 11 Dec 2026 18:25:28 GMT'`. The head's omission rests on the code and the proof. The base call recorded here was the last traced use of `make_conditional`. Nothing in the head run reaches it, and the change deleted its tests. Ask for one test through the deprecated wrapper.

## What walks out

Chapter 6's question has its answer. For `tests/res/test.txt` the ETag is `"1797013339.582408-6"`: modification time and size, with the path checksum gone. On the way there the head skips `make_conditional` entirely, so no Date header is added and `is_resource_modified` is never consulted. The response leaves as a 200 on both sides. The only header the trace shows changing is the ETag.

Two `send_file` tests are listed as absent before, and one wrappers test still fails after. Is any of that a regression?
