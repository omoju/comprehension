# Chapter 4 · Asking past the end: which clamp is actually new

> **Before:** The base stops at the missing `apply_range` in all four tests. Reading base `Range._private_range_for_length` for length 10: `bytes=7-100` already came out as (7, 10), because `is_byte_range_valid` accepted it and `min(stop, length)` clamped it. `bytes=20-` was already rejected. A multi-range header already used only the first range. `bytes=-100` was the exception: start became -90, `is_byte_range_valid` said no, and the caller got a 416.

> **After:** `bytes=7-100` gives Content-Range 'bytes 7-9/10' and length 3. `bytes=-100` gives 'bytes 0-9/10' and length 10: the suffix start is clamped with `max(0, start + length)`. `bytes=20-` makes `make_content_range(10)` return None and `RequestedRangeNotSatisfiable(10)` is raised. `bytes=0-4,5-9` gives 'bytes 0-4/10' and length 5; the second range is dropped.

## What walks in

The response is the same ten-byte `Response("0123456789", status=200)` as in chapter 3, and every request is a GET. What changes is the Range header. Each test builds a `Range` by hand, and the trace shows the header it becomes.

| Test | `Range` built | Header in the trace |
|---|---|---|
| [`test_clamp_stop`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L65-L68) | `[(7, 101)]` | `'bytes=7-100'` |
| [`test_clamp_suffix`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L71-L74) | `[(-100, None)]` | `'bytes=-100'` |
| [`test_start_too_large`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L77-L79) | `[(20, None)]` | `'bytes=20-'` |
| [`test_only_first`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_range.py#L82-L85) | `[(0, 5), (5, 10)]` | `'bytes=0-4,5-9'` |

A stored stop is exclusive, so [`to_header` writes one less](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L276). A `None` stop becomes [an open end or a bare negative number](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L273-L274).

On the base, all four tests end with `AttributeError("'Response' object has no attribute 'apply_range'")`. As in chapter 3, the base column of this chapter is read from the base code, not observed in the run.

## The one place the range meets the length

All four requests pass the guard at the top of `apply_range`. They arrive at [the line that asks the `Range` for a `ContentRange`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L750-L751), with a complete length of 10. That call ends in [`_private_range_for_length`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L160-L174), which the change rewrote. On the head it does three things, in this order:

1. It takes [the first pair in `ranges`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L164) and ignores the rest.
2. A negative start is a suffix, so it becomes [`max(0, start + length)`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L166-L167). A start [at or past the length](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L168-L169) returns `None`.
3. A stop that is missing or past the length [becomes the length](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L171-L172).

### `bytes=7-100`: the stop is pulled back

The pair is (7, 101). Seven is inside ten, and 101 is past it, so step 3 makes the stop 10.

The trace folds the calls inside `apply_range` for this test and shows what the test reads afterwards. The response prints as `<Response streamed [206 Partial Content]>`. Its `content_range` is `<ContentRange bytes 7-9/10>`, `to_header()` returns `'bytes 7-9/10'`, and `content_length` reads `3`. The 3 is [`stop - start`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L753-L756), which is 10 minus 7.

### `bytes=-100`: the last hundred of ten

The pair is (-100, None). Step 2 computes -100 + 10 = -90 and lifts it to 0. Step 3 fills the stop with 10.

The response again prints as `206 Partial Content`. The trace returns `<ContentRange bytes 0-9/10>`, `'bytes 0-9/10'`, and a `content_length` of `10`. The client asked for more than exists and received the whole body, marked as partial content.

### `bytes=20-`: nothing to clamp to

This is the one test whose inner calls the trace shows. They run in this order:

- `accept_ranges` is set to `'bytes'`, and `status_code` reads `200`.
- The request's range reads back as `<Range 'bytes=20-'>`, and `IfRange.__bool__` returns `False`. The guard is passed.
- `Range.make_content_range(length=10)` returns `None`. Step 2 saw a start of 20 against a length of 10.
- `RequestedRangeNotSatisfiable.__init__(length=10, units='bytes')` runs, and the test's `pytest.raises` passes.

The Accept-Ranges header was written before the exception. By the code, nothing else on the response was touched: the [`raise`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L750-L751) comes before any of the 206 assignments.

### `bytes=0-4,5-9`: the second range never gets a look

The `Range` holds two pairs. Step 1 reads only `(0, 5)`. The trace returns `<ContentRange bytes 0-4/10>`, `'bytes 0-4/10'`, and a `content_length` of `5`, on a response printed as `206 Partial Content`. These are the same values `test_range` produced in chapter 3 for a single `bytes=0-4`. The method's docstring [says as much](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L721-L722).

## The same four pairs through the base arithmetic

The base version of [`_private_range_for_length`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/datastructures/range.py#L138-L153) was shaped differently. It [filled a missing stop and shifted a negative start](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/datastructures/range.py#L144-L148) without a floor. It then [asked `is_byte_range_valid`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/datastructures/range.py#L150-L151), and finally returned [`start, min(stop, length)`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/datastructures/range.py#L153). Reading each pair through it for length 10 gives this:

| Header | Head, from the trace | Base, from the code |
|---|---|---|
| `bytes=7-100` | 206, `'bytes 7-9/10'`, length 3 | (7, 10). The validity check passes, and `min(101, 10)` clamps. **Same.** |
| `bytes=-100` | 206, `'bytes 0-9/10'`, length 10 | Start becomes -90, and [`0 <= start < length`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/http.py#L1474) is false, so `None`. **Different.** |
| `bytes=20-` | `None`, then `RequestedRangeNotSatisfiable(length=10)` | Stop becomes 10, and [`start >= stop`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/http.py#L1472-L1473) rejects it, so `None`. **Same.** |
| `bytes=0-4,5-9` | 206, `'bytes 0-4/10'`, length 5 | [`self.ranges[0]`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/datastructures/range.py#L142) is (0, 5). **Same.** |

A `None` on the base ended the same way it does now: `_process_range_request` [raised `RequestedRangeNotSatisfiable`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L713-L716). So only one of the four changes outcome, by code reading: an oversized suffix was a 416 and is now a 206 carrying the full body.

The base's own tests agree on the stop clamp. A test this change deletes [sent `bytes=6-666` against eleven bytes](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/tests/test_wrappers.py#L618-L627) through `make_conditional` and expected 206 with `bytes 6-10/11`. The base docstring also [already described the first-range rule](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/datastructures/range.py#L162-L167).

> **For the reviewer:** Relative to the base commit, the only outcome that changes here is the oversized suffix: `bytes=-N` with N larger than the body was a 416 and is now a 206 with the whole body. The [changelog entries](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/CHANGES.rst#L127-L130) list the stop clamp and the first-range rule beside it, but by the base code both were already in place. The four tests fail on the base only because `apply_range` is missing, so they cannot tell these cases apart. The proof below separates them at the `Range` level.

## What the rewrite dropped along the way

The head's `range.py` no longer imports `is_byte_range_valid`. [The base did](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/datastructures/range.py#L9), and [the head's import block](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L8-L10) is one line shorter. The base's calls to that function are not in the shown trace. It is not on the never-reached list either, so by inference one of the folded passing tests ran it on the base.

That function did two things the new arithmetic does not, by code reading.

- **Length 0 with a suffix.** [`make_content_range`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L176-L200) with a length of 0 now gets start `max(0, …) = 0` and stop 0, and returns a `ContentRange` of (0, 0). [`ContentRange.to_header`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L483) renders that as `bytes 0--1/0`. The base returned `None`. `apply_range` cannot reach this case, because [its guard exits on a zero length](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L742) first.
- **Start at or after stop.** The base rejected it. The head has no such check. A header cannot produce that pair, because [`from_header` refuses it](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/range.py#L258-L259). A `Range` constructed by hand is taken at its word.

> **For the reviewer:** Both gaps sit outside `apply_range`, on direct callers of `Range.make_content_range` and the deprecated methods built on it. No shipped test runs either one. The proof below pins the length-0 case as it stands on the head. Ask the author whether `make_content_range(0)` should return `None` for a suffix, as it did before.

## What walks out

Chapter 3 asked what the client gets when it asks past the end. A stop of 100 is clamped to the end: `'bytes 7-9/10'`, three bytes. The last 100 bytes of a ten-byte body become the whole body: `'bytes 0-9/10'`, as a 206. Only a start at or past the end is refused, with `RequestedRangeNotSatisfiable` carrying the length 10. A second range in the header is dropped without comment.

Every range so far was applied or refused outright. When does `apply_range` see a Range header and quietly leave the full body alone?
