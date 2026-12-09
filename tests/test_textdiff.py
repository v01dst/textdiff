import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import textdiff


class TestTextdiff(unittest.TestCase):
    def test_identical_has_no_diff(self):
        self.assertEqual(textdiff.unified_diff("a\nb\n", "a\nb\n"), "")
        self.assertEqual(
            textdiff.diff_stats("a\nb\n", "a\nb\n"),
            {"added": 0, "removed": 0, "unchanged": 2})

    def test_unified_diff_marks_changes(self):
        out = textdiff.unified_diff("alpha\nbeta\ngamma\n", "alpha\nBETA\ngamma\ndelta\n")
        self.assertIn("-beta", out)
        self.assertIn("+BETA", out)
        self.assertIn("+delta", out)
        self.assertTrue(out.startswith("---"))

    def test_diff_stats_counts(self):
        stats = textdiff.diff_stats("a\nb\nc\n", "a\nx\nc\nd\n")
        self.assertEqual(stats, {"added": 2, "removed": 1, "unchanged": 2})

    def test_word_diff_reconstructs_both_sides(self):
        ops = textdiff.word_diff("the quick fox", "the slow fox jumps")
        old_back = "".join(t for tag, t in ops if tag in ("equal", "delete"))
        new_back = "".join(t for tag, t in ops if tag in ("equal", "insert"))
        self.assertEqual(old_back, "the quick fox")
        self.assertEqual(new_back, "the slow fox jumps")

    def test_render_word_diff_marks_changes(self):
        rendered = textdiff.render_word_diff(textdiff.word_diff("hello world", "hello there"))
        self.assertIn("[-world-]", rendered)
        self.assertIn("{+there+}", rendered)
        self.assertIn("hello", rendered)

    def test_side_by_side_shows_both_sides(self):
        out = textdiff.side_by_side("same\nold line\n", "same\nnew line\n", width=40)
        self.assertIn("same", out)
        self.assertIn("old line", out)
        self.assertIn("new line", out)
        self.assertIn("|", out)

    def test_ignore_blank_lines(self):
        old = "a\n\nb\n"
        new = "a\nb\n"
        self.assertNotEqual(textdiff.unified_diff(old, new), "")
        self.assertEqual(textdiff.unified_diff(old, new, ignore_blank=True), "")
        stats = textdiff.diff_stats(old, new, ignore_blank=True)
        self.assertEqual(stats, {"added": 0, "removed": 0, "unchanged": 2})

    def test_empty_inputs(self):
        self.assertEqual(textdiff.unified_diff("", ""), "")
        self.assertIn("+new", textdiff.unified_diff("", "new\n"))

    def test_cli_exit_codes_and_stat(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "a.txt"
            b = Path(tmp) / "b.txt"
            a.write_text("one\ntwo\n", encoding="utf-8")
            b.write_text("one\nTWO\nthree\n", encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(textdiff.main([str(a), str(a)]), 0)
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(textdiff.main([str(a), str(b)]), 1)
            self.assertIn("-two", out.getvalue())
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(textdiff.main(["--stat", str(a), str(b)]), 1)
            self.assertIn("added=2", out.getvalue())
            self.assertEqual(textdiff.main([str(a), str(Path(tmp) / "nope.txt")]), 2)


if __name__ == "__main__":
    unittest.main()
