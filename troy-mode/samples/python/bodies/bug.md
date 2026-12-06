## Why

Reproduces B1: a curly apostrophe (U+2019) inside a word splits the word, so "Don't" written
with one counts as "don" and "t".

## What

The test of B1 in tests/test_counting.py. It fails on the current code for that reason (R09).

## Checks

The sample's CI runs the tests, and runs them again with the model fix below (R27).

## Model fix

The fix that the test is checked against. It never merges: PR B holds the real fix.

```diff
diff --git a/src/textstats/counting.py b/src/textstats/counting.py
index a0916ad..27b8ded 100644
--- a/src/textstats/counting.py
+++ b/src/textstats/counting.py
@@ -15,7 +15,7 @@ def count_words(text: str) -> dict[str, int]:
     Returns:
         Each word, in lowercase, mapped to how often it occurs.
     """
-    return dict(Counter(_WORD.findall(text.lower())))
+    return dict(Counter(_WORD.findall(text.lower().replace("\u2019", "'"))))
 
 
 def top_words(counts: dict[str, int], n: int) -> list[tuple[str, int]]:
```

## Soft-limit reason

None
