# Chapter 8 · What still behaves the same: send_from_directory, and a failure that was already there

> **Before:** The test id `test_from_directory[…/werkzeug-6b4134a972/tests/res-test.txt]` embeds the head checkout's directory, so the base has no test by that name; that is why it reads as absent. `test_url_request_descriptors_hosts` fails on the base with `DID NOT RAISE SecurityError`.

> **After:** `send_from_directory` joins the directory and `'test.txt'` with `safe_join` and hands the path to the new `send_file`. The response has `'inline; filename=test.txt'`, `text/plain`, Content-Length 6, status 200 after `apply_conditions` and `apply_range`, and the body reads `b'FOUND\n'`. `test_url_request_descriptors_hosts` fails in the same way with the same message; its three `EnvironBuilder.__init__` calls are unmarked.

## What walks in

Two things enter this last span, and neither is new.

The first is a directory as a `str`, `…/werkzeug-6b4134a972/tests/res`, with the file name `'test.txt'` and a plain GET environ. [`test_from_directory`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_send_file.py#L168-L175) sends them to `send_from_directory` and expects the body `FOUND`.

The second is a path and a base URL, `'/bar?foo=baz'` and `'http://example.com/test'`, handed to `Request.from_values` by a test that was failing before the change arrived.

Chapter 7 asked whether the two tests listed as absent before, or the one still failing after, are regressions. Neither is.

## Absent by name only

`test_from_directory` is parametrised with [`str(res_path)` as its first case](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_send_file.py#L168-L171). pytest writes that string into the test's id, and the string is the absolute path of the checkout. The head runs in `werkzeug-6b4134a972`. The base runs in `werkzeug-671537e0e5`, as chapter 7's `test_etag` paths showed. So the id listed here cannot exist on the base.

The base has [the same two cases](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/tests/test_send_file.py#L167-L170); the change did not edit them. By inference the `str` case runs there under a different name. The run's list does not show that name, so its base result is not in the evidence. The `Path` case has a stable id, `test_from_directory[directory1-path1]`, and passes before and after.

`test_path[…/index.html]` from chapter 6 is absent for the same reason. Its sibling `test_path[path0]` passes on both sides.

> **For the reviewer:** Do not count the two "absent before" tests as new coverage or as a gap. They are the existing `str`-argument cases under ids that carry the checkout path. This run has no base result for them under the base's own ids. The proof below runs both `str` cases on each side.

## The directory and the name, on the head

Every line of this test is head-only in the trace, because the id has no base run. This is what it shows.

1. [`send_from_directory`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L554) calls [`safe_join`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/security.py#L143), which returns `…/tests/res/test.txt`.
2. It calls `send_file` with that `str`, `conditional=True`, `etag=True`, and every other argument at its default.
3. `send_file` sets Content-Disposition, and `Response.__init__` receives `Headers([('Content-Disposition', 'inline; filename=test.txt')])`, `mimetype='text/plain'` and `direct_passthrough=True`.
4. `call_on_close` registers the reader's `close`. Content-Length is set to `6`. A `ResponseCacheControl` gets `no-cache` and is assigned.
5. A `Request` is built from the environ. `apply_conditions` returns `None`, `apply_range` returns `None`, and the status reads `200`.

The test then reads the data. The response is not yet a sequence, so `make_sequence` runs. `_iter_encoded` yields `b'FOUND\n'`, and that is what `get_data` returns. `__exit__` closes the response.

## Why the base gives the same answer

`send_from_directory` is not in the change. It still hands a `str` path to `send_file`, and for a `str` path the two sides do the same work in a different order.

| Step | Base | Head |
|---|---|---|
| Resolve the path, stat it, keep the size | [`abspath`, `os.stat`, `st_size`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L400-L414) | [the same, then open the file](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L404-L420) |
| Name from the path | [`os.path.basename`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L418-L419) | [`os.path.basename`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L448-L449) |
| Content-Disposition | [`inline` plus the name](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L451-L452) | [`inline` plus the name](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L475-L476) |
| Content-Length | [from the stat](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L476-L477) | [from the stat](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/utils.py#L496-L497) |

The base [opened the file later](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/utils.py#L463-L464), just before wrapping it. The head opens it inside the path branch. The file that reaches the response is the same.

The trace has base evidence for these values, from the same file in chapter 7's `test_etag` run. Base `send_file` built `'inline; filename=test.txt'`, passed `mimetype='text/plain'`, and set Content-Length to `6`. The head's values in this span match.

The conditional step differs in route and agrees in outcome. This request carries no precondition and no Range header. On the head, `apply_conditions` has nothing to refuse, and `apply_range` [returns at its guard](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L737-L748) once it finds no range. Chapter 7 showed the base's `make_conditional` reaching 200 for the same kind of request.

One conditional outcome is also pinned by a shipped test. [`test_no_cache_conditional_default`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_send_file.py#L123-L135) sends an If-Modified-Since later than the file's Last-Modified through `send_file` and expects 304. It passes before and after. The base got there through [`make_conditional`'s 304 branch](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L783-L791). The head gets there through [`apply_conditions`' last check](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L706-L713). That test's run is folded, so the two routes are read from the code. The proof sends the same request through `send_from_directory`.

What differs inside this response and is not asserted by the test is chapter 7's ground: the ETag's shape and the missing Date header.

## The failure that was already there

[`test_url_request_descriptors_hosts`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_wrappers.py#L139) fails before and after. Its run appears in the trace only because it passes through `EnvironBuilder.__init__`, a function the change edited.

[`Request.from_values`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/request.py#L168) is called three times. Each call builds an `EnvironBuilder` with `path='/bar?foo=baz'`, `method='GET'`, `headers=None`, and a base URL:

- `'http://example.com/test'` returns `<Request 'http://example.com/test/bar?foo=baz' [GET]>`
- `'https://example.com/test'` returns `<Request 'https://example.com/test/bar?foo=baz' [GET]>`
- `'http://example.com/test'` again returns the first form

Then the run ends: `raised DID NOT RAISE SecurityError`. That is the message `pytest.raises` gives when the code it wraps finishes without the expected exception. The trace does not show why the exception never comes.

It does show that the change has no part in it. No line of this run carries a `+`, `-` or `~` marker. The same calls happen with the same arguments and the same results on both sides. The only edit to `EnvironBuilder.__init__` is the `headers` annotation, which went from [`Headers | t.Iterable[tuple[str, str]] | None`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/test.py#L298) to [a form that also names `t.Mapping[str, str]`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/test.py#L298-L301). The test passes `headers=None`. The request modules, `wrappers/request.py` and `sansio/request.py`, are not in the diff.

> **For the reviewer:** `test_url_request_descriptors_hosts` is red on both sides with an identical, unmarked run. This change does not cause it. Ask the author to confirm that the test also fails on the target branch, and track it separately.

## What the passing count covers

493 other tests in these files pass before and after. Their runs are folded.

That count is taken over tests that exist on both sides. The change deleted tests, and they are not in it. The `is_resource_modified` tests are gone from [`tests/test_http.py`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/tests/test_http.py#L406-L462). The `make_conditional` tests are gone from `tests/test_wrappers.py`.

> **For the reviewer:** Do not read "493 pass on both sides" as evidence for the deprecated paths. `Response.make_conditional` and the rewritten `SharedDataMiddleware` are reached by no test in the head run. Ask for one test through each before approving.

## What walks out

Chapter 7's question is answered. The two absent tests have ids that contain the head checkout's directory, so they cannot exist under that name on the base. Their `Path` siblings pass on both sides. The wrappers test fails identically before and after, with no marked line in its run.

The data leaves as it would have before. A directory and a name become a 200 response with `'inline; filename=test.txt'`, `text/plain`, six bytes, and the body `b'FOUND\n'`. A path and a base URL become `<Request 'http://example.com/test/bar?foo=baz' [GET]>`.
