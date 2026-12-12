# Report · make_conditional splits in two: preconditions first, then the range · reader: reviewer

Change 671537e → 6b4134a · model: claude-cli (its default model)

| # | chapter | kind | words | citations | proof on head | proof on base | repairs | errors | time | cost |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | [01-if-match-meets-a-response-that-can-finally-refuse-.md](01-if-match-meets-a-response-that-can-finally-refuse-.md) | changed | 1427 | 23 | pass | fail: AttributeError("'Response' object has no attribute 'apply_conditions'") | 0 | 0 | 0s | $4.96 |
| 2 | [02-if-none-match-304-for-a-reader-412-for-a-writer.md](02-if-none-match-304-for-a-reader-412-for-a-writer.md) | changed | 1590 | 23 | pass | fail: AttributeError("'Response' object has no attribute 'apply_conditions'") | 0 | 0 | 0s | $4.87 |
| 3 | [03-apply-range-advertises-bytes-then-cuts-the-body.md](03-apply-range-advertises-bytes-then-cuts-the-body.md) | changed | 1255 | 28 | pass | fail: AttributeError("'Response' object has no attribute 'apply_range'") | 0 | 0 | 0s | $5.13 |
| 4 | [04-asking-past-the-end-which-clamp-is-actually-new.md](04-asking-past-the-end-which-clamp-is-actually-new.md) | changed | 1310 | 32 | pass | fail: AttributeError("'Response' object has no attribute 'apply_range'") | 0 | 0 | 0s | $5.08 |
| 5 | [05-the-quiet-exits-304-post-other-units-no-length-if-.md](05-the-quiet-exits-304-post-other-units-no-length-if-.md) | changed | 1452 | 31 | pass | fail: AttributeError("'Response' object has no attribute 'apply_range'") | 0 | 0 | 0s | $5.47 |
| 6 | [06-send-file-accepts-a-bare-file-object-and-finds-out.md](06-send-file-accepts-a-bare-file-object-and-finds-out.md) | changed | 1451 | 24 | pass | fail: TypeError("Unable to detect the MIME t...instead of a file, or set 'mimety | 0 | 0 | 0s | $5.56 |
| 7 | [07-one-file-on-disk-two-routes-the-old-etag-and-the-n.md](07-one-file-on-disk-two-routes-the-old-etag-and-the-n.md) | changed | 1251 | 22 | pass | fail: AssertionError('assert \'"1700000000.0...0-4"\n  + "1700000000.0-4-3656855 | 0 | 0 | 0s | $5.47 |
| 8 | [08-what-still-behaves-the-same-send-from-directory-an.md](08-what-still-behaves-the-same-send-from-directory-an.md) | preserved | 1224 | 23 | pass | pass | 0 | 0 | 255s | $5.33 |

**Total:** $41.86, 255s, 0 repairs


## 01-if-match-meets-a-response-that-can-finally-refuse-.md
- ! on the base the proof fails only because a name the change adds is missing (fail: AttributeError("'Response' object has no attribute 'apply_conditions'")); it shows the name is new, not the behaviour

## 02-if-none-match-304-for-a-reader-412-for-a-writer.md
- ! on the base the proof fails only because a name the change adds is missing (fail: AttributeError("'Response' object has no attribute 'apply_conditions'")); it shows the name is new, not the behaviour

## 03-apply-range-advertises-bytes-then-cuts-the-body.md
- ! on the base the proof fails only because a name the change adds is missing (fail: AttributeError("'Response' object has no attribute 'apply_range'")); it shows the name is new, not the behaviour

## 04-asking-past-the-end-which-clamp-is-actually-new.md
- ! on the base the proof fails only because a name the change adds is missing (fail: AttributeError("'Response' object has no attribute 'apply_range'")); it shows the name is new, not the behaviour

## 05-the-quiet-exits-304-post-other-units-no-length-if-.md
- ! on the base the proof fails only because a name the change adds is missing (fail: AttributeError("'Response' object has no attribute 'apply_range'")); it shows the name is new, not the behaviour
