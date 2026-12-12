# Chapter 6 · send_file accepts a bare file object and finds out what it can

> **Before:** Handed an open `tests/res/test.txt` or a `BytesIO` with no mimetype and no download_name, base `send_file` creates its `Headers` and raises `TypeError`: "Unable to detect the MIME type because a file name is not available...". Nothing else runs.

> **After:** For the open file, `send_file` takes the path from `file.name`. The response gets Content-Disposition `'inline; filename=test.txt'`, mimetype `text/plain`, Content-Length 6 and a Last-Modified taken from the file descriptor. For `BytesIO(b'test')` there is no name: no Content-Disposition, mimetype `application/octet-stream`, Content-Length 4 found by seeking to the end, Last-Modified `None`. In both, `file.close` is registered with `call_on_close`, a `ResponseCacheControl` with `no-cache` is built and assigned, an ETag is set, a `Request` is made from the environ, and `apply_conditions` then `apply_range` run, leaving status 200.

## What walks in

Two file objects arrive with nothing beside them but a plain GET environ. [`test_file`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_send_file.py#L44-L49) passes `tests/res/test.txt`, already opened in `rb` mode. [`test_object`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_send_file.py#L52-L57) passes `io.BytesIO(b"test")`. Neither call gives a mimetype, a download name, or a modification time.

Chapter 5 asked what `send_file` puts on a response before it calls the two new methods. These two objects make it work that out from the least possible information.

## The base turns both away

On the base, both tests end the same way. The trace shows `send_file` entered, one unchanged call (the `Headers()` it creates), and then `TypeError("Unable to detect the MIME t...instead of a file, or set 'mimetype'.")`.

The base learned nothing from a file object. Its else-branch was [one assignment, `file = path_or_file`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L415-L416). With no path there was no name, and with no name and no mimetype it [raised](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L421-L427). The base even had [a test that expected this error](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/tests/test_send_file.py#L54-L56), which this change deletes.

So for these two calls there is a real before and after in the run: an exception before, a response after.

## The open file: a name, a size, a time

The head's else-branch [questions the object](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L421-L446). The trace cannot show these steps, because `seek`, `fileno` and `os.stat` are built-ins. The branch is read from the code, and the trace shows its results.

- It refuses a text-mode file [with a `ValueError`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L424-L425).
- If the object has a `name`, [that becomes `path`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L427-L428).
- If it is seekable, [the size is the offset of the end, and the position goes back to 0](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L430-L432).
- If size or modification time is still unknown, it [asks for a file descriptor and stats it](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L434-L446). An `OSError` from `fileno()` is swallowed.

From there the open file travels the road a path always travelled. The name's basename [becomes the download name](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L448-L449), and the mimetype is [guessed from it](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L451-L458). The trace shows what came of it:

- `Headers.set` is called for `'Content-Disposition'` with `'inline'`, and the header later reads back as `'inline; filename=test.txt'`.
- `Response.__init__` receives `mimetype='text/plain'` and `direct_passthrough=True`. Content-Type reads back as `'text/plain; charset=utf-8'`.
- `header_property.__set__` is called with `value=6`. Content-Length reads back as `'6'`, then `6`.
- A second `header_property.__set__` follows. Last-Modified reads back as `datetime.datetime(2026, 12, 11, 18, 22, 19, tzinfo=datetime.timezone.utc)`.

## The BytesIO: only a size

`BytesIO(b"test")` has no `name`, so `path` stays `None`. By the code, the seek gives 4, and `fileno()` raises an error that the `except OSError` absorbs. With no download name, the mimetype [falls back to `application/octet-stream`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L452-L453), which is exactly where the base raised.

The trace agrees at each step:

- `Response.__init__` receives `headers=Headers([])` and `mimetype='application/octet-stream'`.
- `header_property.__set__` is called once, with `value=4`. There is no second call, because there is no Last-Modified to set.
- The test's reads return `False` for `'Content-Disposition' in headers`, `'application/octet-stream'`, `4`, and `None` for Last-Modified.

The base also knew a `BytesIO`'s size, [from its buffer](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L465-L466), but it never moved the position. From the diff, a `BytesIO` left at offset 2 and sent with an explicit mimetype went out as `b"st"` under a Content-Length of 4. The head seeks to 0 first. The proof below checks the head half and expects `b"test"`.

## The shared tail

Both objects then pass through the same closing sequence, and the trace shows it call for call.

1. `wrap_file` returns the very object it was given. No server wrapper is in the environ, and the changelog says [the file is then returned as-is](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/CHANGES.rst#L118-L119).
2. `Response.call_on_close` is handed the file's own `close` method. [This registration is new](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L489-L490), and its comment says a server's `wsgi.file_wrapper` need not have a `close`.
3. A fresh `ResponseCacheControl` is created, `_set_directive` is called with `key='no-cache'`, and the object is assigned to the response. The base set `no_cache` directly on the response's own cache control. The head [builds one and assigns it](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L502-L518).
4. A second `structure_property.__set__` follows. By the code this is [the ETag](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L520-L534), joined from Last-Modified and size, whichever are known.
5. `Request.__init__` wraps the environ. Then come `Response.apply_conditions(request=<Request 'http://localhost/' [GET]>, exists=True)` and `Response.apply_range` on the same request. Both return `None`, and `status_code` reads `200`.

Step 5 is [the head's whole conditional block](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L536-L546). These requests carry no precondition and no Range, so the methods from chapters 1 to 5 have nothing to refuse and nothing to cut.

The ETag in step 4 deserves a closer look. The base gave a file object [no ETag at all, because it had no path](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L499-L503). The head always generates one. For the `BytesIO`, the only known part is the size, so by the code the header is `"4"`.

> **For the reviewer:** Two ETag behaviours rest on the diff, and no shipped test covers them. First, every nameless in-memory file of the same length gets the same ETag, so one can answer another's If-None-Match with a 304. Second, the signature now accepts an `ETag` object, but only `str` is special-cased, so a passed `ETag` falls into `elif etag:` and is replaced by a generated one. The proof below pins both on the head. Ask the author whether a size-only ETag should be set at all, and whether the `ETag` branch is missing.

## What the name now drags along

`path = file.name` feeds more than the download name. [X-Sendfile is sent whenever `path` is set](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L492-L494), and a [callable `max_age` receives it](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L507-L508).

On the base, `path` was set [only for a path argument](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L400-L410). A file object with `use_x_sendfile=True` was therefore read in Python. The base's own `test_object` [asserted that `X-Sendfile` was absent](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/tests/test_send_file.py#L41-L51). This change removes that test.

> **For the reviewer:** A named file object now produces an X-Sendfile header and an empty body, the opposite of what the deleted base test asserted. A file opened from a descriptor has an integer `name`, which goes to `os.path.basename` and raises `TypeError` unless `download_name` is passed. On the base the same call with only a mimetype returned a response. Both are read from the diff and pinned by the proof below. No shipped test covers either. Ask whether `file.name` should count as a path only when it is a `str` naming a real file.

> **For the reviewer:** `send_file` now calls `seekable()`, `seek()` and `close` on whatever it is given, and catches only `OSError` from `fileno()`. By code reading, a duck-typed object with just `read()` now fails with `AttributeError`, and a caller who positioned a file on purpose has it rewound. The changelog presents the rewind as a bug fix. Confirm that the stricter file interface is intended.

## A path string through the same tail

The span opens with a third run, `test_path` with a `str` path. It is listed as absent before only because its id contains the head checkout's directory. Its `Path` sibling, `test_path[path0]`, passes on both sides.

On the head it shows the path branch joining the same tail:

- `Headers.set` is called for Content-Disposition, and `Response.__init__` receives `'inline; filename=index.html'` and `mimetype='text/html'`.
- Content-Length is set with `value=124`.
- `call_on_close`, the cache control, the ETag, `Request.__init__`, `apply_conditions` and `apply_range` follow, and the status is `200`.
- `get_data` returns the whole file, from `b'<!doctype html>\n'` to `</html>\n`.

## What walks out

Chapter 5's question has its answer. Before calling the two methods, `send_file` sets:

- Content-Disposition, only when a name is known;
- the mimetype, falling back to `application/octet-stream`;
- Content-Length, from a stat or a seek to the end;
- Last-Modified, when a path or a descriptor can supply one;
- a `no-cache` Cache-Control and an ETag.

Then it builds a `Request` from the environ and calls `apply_conditions` followed by `apply_range`. The open file leaves as a 200 with `'inline; filename=test.txt'`, `text/plain`, length 6 and a modification time. The `BytesIO` leaves as a 200 with `application/octet-stream`, length 4, and neither a name nor a time.

The ETag no longer needs a path. What does it look like now for the same file on disk, and what else changes on the way to it?
