# textdiff

Line diffs, word diffs, diff stats and side-by-side views for text files.
Pure Python 3 stdlib, zero dependencies. Exit codes like `diff(1)`:
0 = identical, 1 = different, 2 = error.

```bash
textdiff old.txt new.txt                  # unified diff
textdiff --context 5 old.txt new.txt      # more context lines
textdiff --stat old.txt new.txt           # added=N removed=N unchanged=N
textdiff --word old.txt new.txt           # word-level: [-deleted-] {+inserted+}
textdiff --side-by-side old.txt new.txt   # two columns
cat other.txt | textdiff old.txt -        # stdin supported with -
```

```python
import textdiff

textdiff.unified_diff(old, new)
textdiff.diff_stats(old, new)              # {"added": 2, "removed": 1, "unchanged": 9}
textdiff.word_diff(old, new)               # [("equal", "the "), ("delete", "quick"), ...]
textdiff.render_word_diff(ops)             # the [-quick-] {+slow+} fox
textdiff.side_by_side(old, new, width=100)
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see `LICENSE`.
