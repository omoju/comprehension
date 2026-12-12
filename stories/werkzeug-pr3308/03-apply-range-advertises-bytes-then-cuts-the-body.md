# Chapter 3 · apply_range advertises bytes, then cuts the body

> **Before:** After identical setup the base stops at `'Response' object has no attribute 'apply_range'`. From the base code, range handling lived inside `make_conditional`, ran before the precondition check, took the complete length as an argument, and let the caller choose the Accept-Ranges value.

> **After:** With no Range header, `apply_range` sets Accept-Ranges to 'bytes', reads status 200, finds `request.range` is None and returns; Content-Range stays empty. With `Range: bytes=0-4` on the ten-byte body '0123456789', the response comes back as 206 with Content-Range 'bytes 0-4/10', Content-Length 5 and data '01234'. The complete length comes from the response's own Content-Length.

## What walks in

A new [`make_response` helper](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L16-L43) builds the pair for this half of the story. The response is `Response("0123456789", status=200)`, and the trace prints it as `<Response 10 bytes [200 OK]>`. Its ETag and Last-Modified are both set to `None`. The helper touches Content-Length only when a test passes `length`, and [neither test here does](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L37-L38).

The request is a GET. In the first test it has no headers at all: the trace shows `headers=Headers([])`. In the second it carries `Range: bytes=0-4`.

The base ends both tests with `AttributeError("'Response' object has no attribute 'apply_range'")`. So the "before" here is read from the base code, not observed in the run.

Chapter 2 left a question about a response that is already at 304. Both responses in this span arrive at 200, so that question waits for a later chapter.

## No Range header: one header written, then out

[`test_advertise`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L46-L50) is the simplest case. The trace shows exactly three calls inside `apply_range`.

1. `header_property.__set__(obj=<Response 10 bytes [200 OK]>, value='bytes')`. This is [the first statement of the method](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L735), `self.accept_ranges = "bytes"`. It runs before any check.
2. `Response.status_code → 200`. This is the first condition of [the guard](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L737-L748), and the response passes it.
3. One read from the request, which returns `None`. By the guard's order this is [`request.range is None`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L740). The method check between steps 2 and 3 does not appear as a traced call.

The guard is an `or` chain, so the `None` ends it. `apply_range` returns without touching anything else.

The test then looks at what was left behind:

- **Status:** `status_code` reads 200.
- **Accept-Ranges:** `Headers.__getitem__(key='Accept-Ranges')` returns `'bytes'`.
- **Content-Range:** `Headers.get(key='Content-Range')` returns `None`. [`ContentRange.from_header`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L431-L432) turns that into an empty `<ContentRange >`, and `ContentRange.__bool__` reports False.

So the response leaves with one new header and nothing else changed.

By code reading, the base could produce the same headers, but only on request. `_process_range_request` [returned at once when `accept_ranges` was falsy](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L697-L703), and `make_conditional` [defaulted it to False](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L728). When the caller passed a string, the base used that string as the header value. The head writes the literal `"bytes"` and has no parameter for anything else.

> **For the reviewer:** Calling `apply_range` always advertises `Accept-Ranges: bytes`. The header is written before the guard, so it also lands on calls that then exit. The deprecated `make_conditional` still [gates the call on `accept_ranges`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L821-L825). By that code, a caller who passed a custom string now gets `bytes`. No test in this run goes through the wrapper.

## `bytes=0-4`: ten bytes become five

[`test_range`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L56-L62) sends the module's [`five`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L53), which is `Range("bytes", [(0, 5)])`. A `Range` stores its stop [exclusive](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L117-L122), and `to_header` [subtracts one](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L276) for the wire. The trace shows the header set as `'bytes=0-4'` and the environ holding `HTTP_RANGE: 'bytes=0-4'`.

The calls inside `apply_range` are folded in the trace for this test. The trace shows the call returning `None` and then what the test reads back. The response's repr has changed from `<Response 10 bytes [200 OK]>` to `<Response streamed [206 Partial Content]>`.

| The test reads | The trace returns |
|---|---|
| `status_code` | `206` |
| `accept_ranges` | `'bytes'` |
| `content_range` | `<ContentRange bytes 0-4/10>` |
| `content_range.to_header()` | `'bytes 0-4/10'` |
| `content_length` | `5` |
| `get_data(as_text=True)` | `'01234'` |

The code after the guard explains each row.

- **The range is resolved.** [`request.range.make_content_range(complete_length)`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L750-L751) turns the request's `(0, 5)` into a `ContentRange` for a length of 10. Nothing needs adjusting, because 0 to 5 fits inside 10.
- **The headers are rewritten.** [Four assignments](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L753-L756) follow. Content-Length becomes `stop - start`, which is 5. Content-Range becomes the new object. The status becomes 206.
- **The body is wrapped.** The response's iterable is [replaced by a `_RangeWrapper`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L757-L761) around the old one, starting at 0 for 5 bytes. The body is not sliced on the spot. The repr turning to `streamed` is consistent with that, and reading the data through the wrapper gives `'01234'`.

### Where the 10 came from

The `/10` in the Content-Range is the complete length. The test never supplied it. `apply_range` [takes only the request](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L715). The guard reads the length off the response itself with [`complete_length := self.content_length`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L742).

By inference, the response carried Content-Length 10 from the moment its ten-character body was assigned. The trace prints it as `10 bytes` before the call, and nothing in the helper set a length.

The same line of the guard also exits when that value is missing or zero. The docstring states the contract: [`content_length` must already be set for the complete data](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L718-L719).

The base worked the other way round, by code reading. `_process_range_request` [received `complete_length` as a parameter](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L672-L677) and [skipped the range when it was falsy](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L705-L706). The response's own Content-Length played no part in that decision.

> **For the reviewer:** The complete length now comes from the response's Content-Length header. A caller must set it to the size of the whole body before calling `apply_range`. Ask the author what a streamed response without Content-Length should do: by the guard, a Range request on it is ignored and the client gets a 200.

## What the base did with the same request

There is no base run of this logic in the trace, so the base's behaviour is known here only from its code. That code shows the same last steps. After its own checks, `_process_range_request` [set the same three headers and the 206](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L718-L723), and a private helper [did the wrapping](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L653-L656).

The base's test file asserted that shape through `make_conditional`:

- [No Range header](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/tests/test_wrappers.py#L597-L603) with `accept_ranges=True` gave 200 and `Accept-Ranges: bytes`.
- [`bytes=0-4`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/tests/test_wrappers.py#L606-L615) with `complete_length=11` on "Hello World" gave 206, `bytes 0-4/11` and `b"Hello"`.

The change deletes both tests, and this run does not include them.

What differs is the position of this step. On the base, `make_conditional` [processed the range first](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L782-L783) and consulted the preconditions only when no 206 came out. On the head the two are separate calls, and the docstring tells the caller to [run `apply_conditions` first](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L724-L725). Nothing in `apply_range` enforces that order beyond the status check at the top of its guard.

> **For the reviewer:** Both tests fail on the base only because `apply_range` does not exist. They show what the head does with a plain range. By code reading, the outcome for this request is not new. What is new is that the range step is a separate call that reads the length from the response. The claim that existing `make_conditional` callers still get this result rests on code alone.

## What walks out

Two shapes leave this span. With no Range header the response is at 200, with its full ten bytes and `Accept-Ranges: bytes` added. With `bytes=0-4` it is a 206 with `Content-Range: bytes 0-4/10`, `Content-Length: 5` and a body that reads `'01234'`.

Bytes 0-4 fit inside ten. What does the client get when it asks past the end: a stop of 100, or the last 100 bytes?
