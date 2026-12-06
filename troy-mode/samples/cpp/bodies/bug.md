## Why

Reproduces B1: a curly apostrophe (U+2019) inside a word splits the word, so "Don't" written
with one counts as "don" and "t".

## What

The test of B1 in tests/counting_test.cc. It fails on the current code for that reason (R09).

## Checks

The sample's CI runs the tests, and runs them again with the model fix below (R27).

## Model fix

The fix that the test is checked against. It never merges: PR B holds the real fix.

```diff
diff --git a/src/counting.cc b/src/counting.cc
index 31c01e7..0fe7b40 100644
--- a/src/counting.cc
+++ b/src/counting.cc
@@ -9,6 +9,11 @@ namespace textstats {
 
 std::map<std::string, int> CountWords(std::string_view text) {
   std::string lower(text);
+  const std::string curly = "\u2019";
+  for (auto at = lower.find(curly); at != std::string::npos;
+       at = lower.find(curly, at + 1)) {
+    lower.replace(at, curly.size(), "'");
+  }
   std::transform(
       lower.begin(), lower.end(), lower.begin(),
       [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
```

## Soft-limit reason

None
