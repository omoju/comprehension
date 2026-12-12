# Chapter 5 · The quiet exits: 304, POST, other units, no length, If-Range

> **Before:** The base stops at the missing `apply_range` in every test here. From the base code, a Range request was processed before the precondition check and for HEAD as well as GET. If-Range matched an ETag by value, so a weak response tag matched. An If-Range date matched whenever Last-Modified was at or before it.

> **After:** Each of these requests carries `Range: bytes=0-4`, and most leave the body whole. A response already at 304 gets Accept-Ranges and nothing else; the Range header is never read. A POST exits after the status check. `other=0-4` is read and dropped, status 200. Content-Length None or 0 exits with 200. With If-Range `"a"`, only a strong ETag 'a' yields 206; ETag 'b', a weak 'a', or no ETag yield 200. With an If-Range date of 26 Sep 2026 08:15, only an identical Last-Modified yields 206; a day earlier, a day later, or none yield 200.

## What walks in

The response is still the ten-byte `"0123456789"`. Almost every request carries the same header, built from [`five = Range("bytes", [(0, 5)])`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L53), which the trace shows as `'bytes=0-4'`. Chapter 3 watched that exact header cut the body to `'01234'`. Here each test changes one other thing, and the cut mostly does not happen.

On the base, every test ends with `AttributeError("'Response' object has no attribute 'apply_range'")`. The base column below is read from the base code, not observed in the run.

## One guard, six ways out

`apply_range` first [sets Accept-Ranges to `"bytes"`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L735). Then comes [a single `if` with six conditions](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L737-L748), tried in order. The first one that holds ends the method with a bare `return`. The trace shows how far each request got.

### A response that already said 304

[`test_precondition_applied`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L88-L90) builds the response with `status=304`. Inside `apply_range` the trace has two calls:

- `header_property.__set__` on `<Response 10 bytes [304 Not Modified]>` with the value `'bytes'`.
- `Response.status_code` returns `304`.

Then the method returns. [The status check](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L738) comes first, so the request's Range header is never read. The test reads the status back as `304`.

This answers chapter 2's question. `apply_conditions` sets 304 and returns, `apply_range` runs next, and a Range header on the same request changes nothing.

The base ran these in the opposite order. `make_conditional` [tried the range first, and only checked the preconditions when no range had been applied](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L782-L791). By that code, a GET with both a matching If-None-Match and a satisfiable Range came back 206.

### POST

[`test_post`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L93-L95) sends the same header on `<Request 'http://localhost/' [POST]>`. The trace again has two calls: Accept-Ranges is set to `'bytes'`, and `status_code` returns `200`. [The method check](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L739) ends it there, with no header read on the request. The test reads `200`.

By the base code a POST also kept its full body, because `make_conditional` [did nothing outside GET and HEAD](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L775). That gate also skipped the Accept-Ranges header, which the head now writes on a POST response.

HEAD is where the methods part ways. The base gate let HEAD through, and `_process_range_request` [had no method check of its own](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L697-L706). The head's guard is `request.method != "GET"`, so a HEAD request exits like the POST did.

### A unit that is not bytes

[`test_other_unit`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L98-L100) is the one test with a different header, `'other=0-4'`. This request gets further. After the status read, the trace shows two reads of the request's range, both returning `<Range 'other=0-4'>`. The first serves [`request.range is None`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L740), the second [`request.range.units != "bytes"`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L741). The method returns, and the status reads `200`.

So the header is parsed and then dropped without an error. On the base nothing stood between the parsed range and the arithmetic. `_process_range_request` [went from the parsed header to `make_content_range`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L708-L716), which [builds a range whatever the unit](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/datastructures/range.py#L159-L160).

> **For the reviewer:** By code reading, three outcomes differ from the base in this group. A request with both a matched precondition and a Range was 206 and is now 304. A HEAD with a Range was 206 and is now 200. A non-bytes unit was applied and is now ignored. The shipped tests fail on the base only because `apply_range` is missing, and none sends HEAD. The proof below pins HEAD on the head. It also drives the first case through `send_file`, the one caller that exists on both sides, so that case fails on the base with a 206.

### No length to measure against

[`test_no_length`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L103-L106) [sets the response's Content-Length to `None`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L37-L38) before the call. The trace shows:

- Accept-Ranges set, status `200`.
- The request's range read as `<Range 'bytes=0-4'>`.
- One more folded line of header reads with mixed return values.
- A return, and a status of `200`.

By the code, the folded reads are the second look at the range and [the response's own `content_length`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L742). The `[0]` case is recorded but not shown; it passes with the same expected 200.

Nothing changes in outcome here. The base made [the same truthiness test](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L705-L706) on the `complete_length` argument it was handed.

### If-Range: only an exact validator lets the range through

The last condition is new code. If the request has an If-Range, [`IfRange.check` must approve the response's ETag and Last-Modified](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L743-L746), or the full body stays.

The trace shows one ETag case and one date case, both ending in a 206.

- [`test_if_range_etag[etag0-206]`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L109-L120): the environ carries `'HTTP_IF_RANGE': '"a"'`, the response's ETag is set to `<ETag 'a' strong>`, and `status_code` returns `206`.
- [`test_if_range_date[last_modified0-206]`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L128-L141): If-Range and Last-Modified are both `'Sat, 26 Sep 2026 08:15:00 GMT'`, and `status_code` returns `206`.

The calls inside `apply_range` are folded for these tests, so `IfRange.check`'s own calls are not on display. It is not on the never-reached list, so it did run. The six other parameter cases are recorded and not shown; each passes with the status its parameter list expects.

[`check`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L37-L55) is short:

- With an ETag in the header, the response's tag must be [present, not weak, and equal](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L49-L50).
- With a date in the header, Last-Modified must be [present and `==` that date](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L52-L53).

The base answered the same question through `is_resource_modified`. It compared the If-Range tag [to the response tag's bare value](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/sansio/http.py#L72-L73), and it treated an If-Range date [as a modified-since date, matched with `<=`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/sansio/http.py#L61-L67).

| If-Range | Response has | Head | Base, from the code |
|---|---|---|---|
| `"a"` | strong ETag 'a' | 206 (trace) | 206 |
| `"a"` | strong ETag 'b' | 200 | 200 |
| `"a"` | weak ETag 'a' | 200 | **206**, value equality |
| `"a"` | no ETag | 200 | 200 |
| 26 Sep 08:15 | Last-Modified 26 Sep 08:15 | 206 (trace) | 206 |
| 26 Sep 08:15 | Last-Modified 25 Sep 08:15 | 200 | **206**, `<=` |
| 26 Sep 08:15 | Last-Modified 27 Sep 08:15 | 200 | 200 |
| 26 Sep 08:15 | no Last-Modified | 200 | 200 |

> **For the reviewer:** Two If-Range outcomes change by code reading, and both now send the full body where the base sent a slice. `test_if_range_etag[etag2-200]` and `test_if_range_date[last_modified1-200]` are the tests for them, but on the base they stop at the missing method. The proof below sends the older-date case through `send_file` and gets 200 on the head, where the base returns 206.

One more If-Range case is not in any test, and it moves the other way. `IfRange.from_header` [returns an empty `IfRange` for a weak or unparseable tag](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L70-L71), and [an empty one is false](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L85-L86). The changelog says [`Request.if_range` discards such a header](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/CHANGES.rst#L193-L194). The guard's `request.if_range and …` then never calls `check`, and the range goes ahead as if no If-Range had been sent. The base asked [whether the header was present at all](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L662-L670), found nothing to match, and kept the full body.

> **For the reviewer:** This is inference from the code. No test sends `If-Range: W/"a"` or a malformed value. Ask the author whether an If-Range that fails to parse should apply the range (the head) or block it (the base).

## What walks out

Chapter 4 asked when `apply_range` sees a Range header and quietly leaves the full body alone. It does so in these cases:

- The status is not 200.
- The method is not GET.
- The unit is not bytes.
- The response has no Content-Length, or a length of 0.
- An If-Range header does not match exactly: strong ETag equality, or an identical Last-Modified.

In every one, Accept-Ranges is still written, the status stays as it was, and nothing is raised.

`send_file` is the library's own caller of these two methods. What does it put on the response before calling them, especially when handed a file object and no path?
