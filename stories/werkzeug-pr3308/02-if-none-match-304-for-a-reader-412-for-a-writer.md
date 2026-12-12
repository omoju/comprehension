# Chapter 2 · If-None-Match: 304 for a reader, 412 for a writer

> **Before:** The base again stops at `'Response' object has no attribute 'apply_conditions'` after identical setup. From the base code, `make_conditional` did nothing at all unless the method was GET or HEAD, so a POST carrying a matching If-None-Match came back 200. If-None-Match `*` only produced a 304 when the response had an ETag.

> **After:** With If-Match and If-Unmodified-Since absent, `apply_conditions` moves to If-None-Match. `"a"` against a strong ETag 'a' makes `contains_weak` return True; on GET the status is set to 304, on POST `PreconditionFailed` is raised. If-None-Match `*` with `exists=True` sets 304 even though the response has no ETag. Without If-None-Match, a GET with If-Modified-Since equal to the Last-Modified of 26 Sep 2026 08:15 sets 304; a POST with If-Modified-Since of 27 Sep returns 200 without reading the header. When If-None-Match `"b"` does not match ETag 'a', an If-Modified-Since that would give 304 alone is skipped and the status stays 200.

## What walks in

The same [`make_response` helper](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L16-L46) builds the pair again. The response is `Response("Hello, World!")`, 13 bytes, status 200. The request now carries the second pair of precondition headers.

In the first test the request is a GET with `If-None-Match: "a"`, and the response has `<ETag 'a' strong>` and no Last-Modified. The setup lines are unmarked on both sides, as before.

The base ends every test in this span with `AttributeError("'Response' object has no attribute 'apply_conditions'")`. So the "before" in this chapter is again read from the base code, not observed in the run.

## Through the first half, untouched

`apply_conditions` reads the response's ETag (`<ETag 'a' strong>`) and Last-Modified (`None`). It then asks for If-Match and gets `<ETagSet ''>`, which `ETagSet.__bool__` reports as False. One more request read returns `None`. By the code's order that read is If-Unmodified-Since, the first test in [the `else` branch](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L686-L692).

Neither header is present, so nothing is raised. The response arrives at [the second half](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L694-L695) still at 200.

## A match on GET: the status turns to 304

The request's If-None-Match comes back as `<ETagSet '"a"'>`, and `__bool__` says True. The trace shows the property read twice more: once for `star_tag`, once to call the comparison. The set has no star, so [the conditional expression](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L696-L700) hands the response's ETag to `contains_weak`. The trace records `ETagSet.contains_weak(etag=<ETag 'a' strong>) → True`.

The next line is `Response.status_code(code=304)`. The method is GET, so the code [sets the status and returns](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L704-L705). The test reads `status_code` back and gets 304.

`apply_conditions` does nothing else to the response here. It assigns the status and leaves. Its docstring says the response [clears data and content length for a 304 automatically](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L656-L659). This run does not reach that code.

The trace shows only this first case of [`test_if_none_match`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L108-L120) in detail. The other four pass on the head with their calls folded. Reading `contains_weak` explains each:

| Case | If-None-Match | Response ETag | Status | Why |
|---|---|---|---|---|
| `value1-etag1` | weak `a` | strong `a` | 304 | [both the weak and strong sets are searched](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/etag.py#L242-L243) |
| `value2-etag2` | strong `a` | weak `a` | 304 | only `etag.value` is compared; the weak flag is ignored |
| `value3-etag3` | strong `b` | strong `a` | 200 | the value is in neither set |
| `value4-None` | strong `a` | none | 200 | [a missing ETag returns False](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/datastructures/etag.py#L236-L237) |

This is the mirror of chapter 1. If-Match used the strong comparison, and a weak tag could never satisfy it. If-None-Match uses the weak comparison, and a weak tag matches as readily as a strong one.

By code reading, the GET outcomes in this table are not new. The base also compared If-None-Match [with `contains_weak` on the bare value](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/sansio/http.py#L78-L79), and `make_conditional` [set 304](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L783-L791) when no If-Match was present.

## The same match on POST: an exception

[`test_if_none_match_post`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L123-L125) changes one thing: the method. The trace's request reads `<Request 'http://localhost/' [POST]>`. The header and the ETag are the same as before.

Every read is identical up to `contains_weak`, which again returns True. Then the paths split. Where the GET run set the status, this run's next line is `HTTPException.__init__(self=<PreconditionFailed>)`. No status is assigned. The code checks the method and [raises for anything that is not GET or HEAD](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L701-L702).

That answers the question chapter 1 left open. A matched If-None-Match becomes a 304 for a reader and a 412 for a writer.

On the base, by code reading, this request passed through untouched. `make_conditional` [did nothing unless the method was GET or HEAD](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L775), and its docstring [said so](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/wrappers/response.py#L736-L737).

> **For the reviewer:** A POST, PUT or DELETE handler that reaches this logic now gets `PreconditionFailed` where the base did nothing. The trace shows this for POST only. The HEAD branch of the method check rests on the code alone: no test in this span sends HEAD.

## The star: `exists` decides, not the ETag

[`test_if_none_match_star`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L128-L131) sends `If-None-Match: *` to a response with no ETag and no Last-Modified. The trace shows both response reads return `None`.

If-None-Match comes back as `<ETagSet '*'>`, truthy. It is read once more for `star_tag`. `contains_weak` is never called. The next line is `Response.status_code(code=304)`, and the test reads back 304. The response had nothing to compare. The `exists=True` argument alone chose the branch.

The `exists=False` case passes on the head with its calls folded, and the test expects 200. By the code, the conditional expression yields `exists`, which is False, so neither the raise nor the 304 is reached.

This is a place the base differed, by code reading. Its tag comparison sat [inside `if etag:`](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/sansio/http.py#L69-L85), so a response without an ETag never produced a 304 from a star. And it had no way for a caller to say the resource does not exist.

> **For the reviewer:** `exists` defaults to True. A handler that uses `If-None-Match: *` on PUT to mean "create only if absent" must pass `exists=False` for a new resource, or every such request raises a 412. Ask the author whether the docs tell callers this. The run tests the star on GET only.

## No If-None-Match: the date takes over, for readers only

When If-None-Match is absent, the code takes [the second `else`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L706-L713). It sets 304 only when four things hold: the method is GET or HEAD, the response has a Last-Modified, the request has an If-Modified-Since, and `last_modified <= request.if_modified_since`.

The first case of [`test_if_modified_since`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L134-L147) sends `If-Modified-Since: Sat, 26 Sep 2026 08:15:00 GMT` to a response last modified at that instant. The trace shows the response's value read as `datetime(2026, 9, 26, 8, 15, tzinfo=utc)`. If-Match and If-None-Match both come back as `<ETagSet ''>`, False. Then the request's date is read twice, each time as the same `datetime`: once for the `is not None` test, once for the comparison. Equal satisfies `<=`, and `Response.status_code(code=304)` follows.

Three more cases pass with their calls folded. By the code:

- **A day later** (27 Sep against 26 Sep): `<=` holds, 304.
- **A day earlier** (25 Sep against 26 Sep): the response is newer, 200.
- **No Last-Modified on the response**: the `is not None` test fails, 200.

### POST never looks at the date

[`test_if_modified_since_post`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L150-L154) sends `If-Modified-Since: Sun, 27 Sep 2026 08:15:00 GMT` on a POST. Alone on a GET, that header gives 304, as the "day later" case shows.

Here the trace shows three request reads inside `apply_conditions`: `<ETagSet ''>`, `None`, `<ETagSet ''>`. By the code's order these are If-Match, If-Unmodified-Since and If-None-Match. Then the method returns. No read ever comes back with a `datetime` from the request, because [the method check comes first](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/src/werkzeug/wrappers/response.py#L708) and short-circuits the rest. The status reads 200.

So the two halves of this pair treat a writer differently. A matched If-None-Match on POST raises. An If-Modified-Since on POST is ignored.

## Both headers at once

[`test_if_none_match_precedence`](https://github.com/pallets/werkzeug/blob/6b4134a972fd3a4a57928d50c5ff7e1a37bc9c75/tests/test_apply_conditions.py#L157-L164) sends both. The environ in the trace holds `HTTP_IF_NONE_MATCH: '"b"'` and `HTTP_IF_MODIFIED_SINCE: 'Sat, 26 Sep 2026 08:15:00 GMT'`. The response has a strong ETag 'a' and was last modified at that same instant.

Alone, that date produced a 304 two tests ago. Here `apply_conditions` returns `None` and the status reads 200. The inner calls are folded, but the structure explains it. If-Modified-Since lives in the `else` of `if request.if_none_match:`. The header is present, so the date branch is never entered. `"b"` does not match 'a', so the 304 inside the `if` is not reached either. The function falls off the end.

By code reading, the base gave the same answer for this exact request on GET. Its date check [ran first and marked the response unmodified](https://github.com/pallets/werkzeug/blob/671537e0e5c7dcec4ac61ffc755dbd8936cefcfb/src/werkzeug/sansio/http.py#L66-L67), and the If-None-Match comparison then overwrote that result. That overwrite happened only when the response had an ETag.

> **For the reviewer:** All 14 tests here fail on the base only because the method is missing, so they prove the head's behaviour. By code reading, the tag-match and date outcomes on GET are carried over. The new behaviour is the raise on non-GET methods and the `exists`-driven star. Nothing in this span runs the deprecated `make_conditional` wrapper that existing callers still use.

## What walks out

Three things can leave this half of `apply_conditions`. A response at 200, unchanged, when nothing matched. A response whose status is now 304, body still in place, when a reader's cached copy is current. Or a `PreconditionFailed`, when a writer sent an If-None-Match that matched.

The 304 case leaves a question. `apply_conditions` sets the status and returns. If the same request also carries a Range header, will the range still be cut into a 206?
