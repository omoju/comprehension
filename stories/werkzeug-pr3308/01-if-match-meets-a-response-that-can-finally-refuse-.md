# Chapter 1 · If-Match meets a response that can finally refuse it

> **Before:** The request and response are built the same way on both sides (the setup lines are unmarked), and then the base stops: `'Response' object has no attribute 'apply_conditions'`. There is no base run of this logic to compare. From the base code, `make_conditional` compared If-Match by the tag's bare value, skipped the check when the response had no ETag, never read If-Unmodified-Since, and signalled failure by setting status 412 on the response.

> **After:** `apply_conditions` reads the response's ETag and Last-Modified, then the request's If-Match. With If-Match `"a"` and a strong ETag 'a', `contains_strong` returns True and the status stays 200. With If-Match `"b"`, `contains_strong` returns False and `PreconditionFailed` is raised. With If-Match `*` the ETag is not consulted: `exists=True` passes, `exists=False` raises. Without If-Match, If-Unmodified-Since is checked: a response modified 26 Sep 2026 08:15 passes against the same instant and raises against 25 Sep. When both headers are sent, a matching If-Match `"a"` wins over a stale If-Unmodified-Since of 25 Sep, and the status is 200.

## What walks in

Every test in this span builds the same two objects with the [`make_response` helper](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L16-L46). The request is a GET to `/` with one or two precondition headers. The response is `Response("Hello, World!")`, 13 bytes, status 200, with an ETag and a Last-Modified that the test chooses.

In the first test the request carries `If-Match: "a"` and the response carries `<ETag 'a' strong>`. The trace shows this setup unmarked on both sides: the header set, the `EnvironBuilder`, the `Request`, the `Response`, the two property writes. Base and head arrive at the same pair of objects.

Then the helper makes [its last call](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L45), and the two sides part.

## The base: nothing to call

On the base the call fails before any logic runs, with `AttributeError("'Response' object has no attribute 'apply_conditions'")`. All twelve tests in this chapter end with that same message, so this run holds no "before" result to set against the head's.

What the base would have done with these headers can only be read from its code, through the old `make_conditional`:

- **GET and HEAD only.** It did nothing unless [the method was GET or HEAD](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L775).
- **Failure as a status.** When `is_resource_modified` said "unmodified" and an If-Match header was present, it [set `self.status_code = 412`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L783-L791) and returned the response.
- **No ETag, no check.** The tag comparison sat [inside `if etag:`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/sansio/http.py#L69-L85), so a response without an ETag was never tested against If-Match.
- **Weak tags could match.** The comparison passed `parsed_etag.value`, a bare string, to `contains_strong`, which [treats a bare string as strong](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/datastructures/etag.py#L227).
- **No If-Unmodified-Since.** The function's [parameters](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/sansio/http.py#L13-L23) and [the WSGI wrapper that fed it](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/http.py#L1172-L1182) never mention that header.

> **For the reviewer:** These twelve tests fail on the base only because the method does not exist. They are evidence for what the head does. Every statement about what a caller used to get from `make_conditional` rests on reading the base code. The run never enters `make_conditional` on the head, so nothing here tests the deprecated wrapper.

## The head: two reads, then a decision

On the head, `apply_conditions` first takes [the response's own two values](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L674-L675). In the first test the trace shows them come back as `<ETag 'a' strong>` and `None`.

Then it asks the request for If-Match. The header property returns `<ETagSet '"a"'>`, and `ETagSet.__bool__` says True, so the code enters [the If-Match branch](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L679-L685). The set has no star, so the response's ETag goes to `contains_strong`. The trace records `ETagSet.contains_strong(etag=<ETag 'a' strong>) → True`.

Nothing is raised. The code moves on to the second pair of headers, finds `<ETagSet ''>` for If-None-Match (False), and returns. The test reads `status_code` and gets 200. The response leaves as it came in.

### The same request, the wrong tag

Change the header to `If-Match: "b"` and keep the strong ETag 'a'. The reads are identical up to `contains_strong`, which now returns False. The next line in the trace is `HTTPException.__init__(self=<PreconditionFailed>)`. The method does not return a response with a new status. It [raises](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L685), and the docstring says this is how [a 412 is reported](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L667-L668).

The trace shows only this one case of [`test_if_match_fail`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L53-L64) in detail. The other three pass on the head, and their inner calls are folded. Reading `contains_strong` explains each one:

| Case | If-Match | Response ETag | Why it raises |
|---|---|---|---|
| `value1-etag1` | strong `a` | weak `a` | [a weak `ETag` object is never contained](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/etag.py#L217-L221) |
| `value2-etag2` | weak `a` | strong `a` | only the strong set is searched |
| `value3-None` | strong `a` | none | [an empty or missing ETag returns False](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/etag.py#L211-L212) |

The weak-tag row and the no-ETag row are the two cases the base, by code reading, let through. `apply_conditions` hands the whole `ETag` object to the comparison, weak flag included, where the base handed over a bare string.

> **For the reviewer:** A failed precondition is now an exception, not a status on a returned response. Code that adopts `apply_conditions` must let `PreconditionFailed` propagate or catch it. Check each caller the library itself switches over. This chapter's tests only call the method directly.

### The star

`If-Match: *` asks whether the resource exists at all. The tests send it to a response with no ETag. The trace shows `request.if_match` read twice, once for truthiness and once for `star_tag`. After that `contains_strong` is never called, because [the conditional expression picks `exists`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L680-L684).

With `exists=True` the code moves on and the status is 200. With `exists=False` the very next trace line is the `PreconditionFailed` constructor. The response's ETag, which is `None` in both runs, plays no part.

### No If-Match: the date takes over

When If-Match is absent, `ETagSet.__bool__` returns False for `<ETagSet ''>`, and the code takes [the `else` branch](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L686-L692). It raises only when both dates exist and `last_modified > request.if_unmodified_since`.

The tests fix [three instants](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L77-L79): 26 Sep 2026 08:15 UTC, a day before, and a day after. The trace shows two of the comparisons:

- **Same instant.** The request sends `If-Unmodified-Since: Sat, 26 Sep 2026 08:15:00 GMT` to a response last modified at that instant. The header is parsed back to `datetime(2026, 9, 26, 8, 15, tzinfo=utc)`. Equal is not greater, so nothing is raised and the status is 200.
- **A day stale.** The request sends `Fri, 25 Sep 2026 08:15:00 GMT` to the same response. The header is read as `datetime(2026, 9, 25, 8, 15, ...)`, the response is newer, and `PreconditionFailed` is constructed.

Two further cases pass on the head with their calls folded: a header a day after the modification time, and a response with no Last-Modified at all. By the code, the first fails the `>` test and the second fails the `is not None` test, so neither raises.

### Both headers at once

[`test_if_match_precedence`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L98-L105) sends both headers. The environ in the trace holds `HTTP_IF_MATCH: '"a"'` and `HTTP_IF_UNMODIFIED_SINCE: 'Fri, 25 Sep 2026 08:15:00 GMT'`. The response has a strong ETag 'a' and was modified on 26 Sep.

Alone, that date raised in the previous test. Here `apply_conditions` returns `None` and the status reads 200. The structure of the code is the reason: If-Unmodified-Since lives in the `else` of `if request.if_match:`, so it is reached only when If-Match is absent. The code [comments](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L677-L678) point to RFC 9110's precedence section for this ordering.

## Two starred functions that the run does not move

The trace marks two setup functions as edited. In both, every call is unmarked.

**`ETagSet.__init__`.** It now [keeps the strong tags unconditionally](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/etag.py#L132). The base [emptied them when `star_tag` was set](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/datastructures/etag.py#L132-L135). The two constructions in this span are `ETagSet(strong_etags=['a'], star_tag=False)` and `ETagSet(strong_etags=None, star_tag=True)`. Neither has both tags and a star, so the run never reaches the case that changed.

**`EnvironBuilder.__init__`.** Its only edit is [a wider type annotation on `headers`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/test.py#L298-L301). Nothing at runtime differs.

> **For the reviewer:** No test here builds an `ETagSet` with both tags and `star_tag=True`. The constructor's new behaviour for that input rests on the diff alone. Ask the author which caller needs it.

## What walks out

A request that satisfies its precondition leaves the response exactly as it arrived: 13 bytes, status 200. A request that fails raises `PreconditionFailed`, and the response never reaches the caller.

That leaves two questions for later chapters. A failed If-Match raises: does a *matched* If-None-Match raise too, or does it become a 304? And `send_file` used to call `make_conditional` and catch only a range error, so what does it call now, and what happens to this new exception?
