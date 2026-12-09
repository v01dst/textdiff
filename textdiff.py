"""textdiff — line diffs, word diffs, stats and side-by-side views. Stdlib only."""

import argparse
import difflib
import re
import sys
from pathlib import Path

__version__ = "0.2.0"
__all__ = [
    "unified_diff", "diff_stats", "word_diff", "render_word_diff",
    "side_by_side", "diff_files", "main", "__version__",
]

_TOKEN_RE = re.compile(r"\s+|\S+")


def _lines(text, ignore_blank=False):
    lines = text.splitlines()
    if ignore_blank:
        lines = [line for line in lines if line.strip()]
    return lines


def unified_diff(old, new, fromfile="old", tofile="new", context=3, ignore_blank=False):
    """Unified diff string (empty when the texts are identical)."""
    diff = difflib.unified_diff(
        [line + "\n" for line in _lines(old, ignore_blank)], [line + "\n" for line in _lines(new, ignore_blank)],
        fromfile=fromfile, tofile=tofile, n=context)
    return "".join(diff)


def diff_stats(old, new, ignore_blank=False):
    """Line counts: added / removed / unchanged."""
    matcher = difflib.SequenceMatcher(a=_lines(old, ignore_blank), b=_lines(new, ignore_blank))
    stats = {"added": 0, "removed": 0, "unchanged": 0}
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            stats["unchanged"] += i2 - i1
        else:
            stats["removed"] += i2 - i1
            stats["added"] += j2 - j1
    return stats


def word_diff(old, new):
    """Word-level ops: list of (tag, text) with tag in equal/delete/insert.

    Whitespace runs are tokens too, so joining the texts of any subset in
    order reconstructs the corresponding side.
    """
    old_tokens = _TOKEN_RE.findall(old)
    new_tokens = _TOKEN_RE.findall(new)
    matcher = difflib.SequenceMatcher(a=old_tokens, b=new_tokens)
    ops = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            ops.append(("equal", "".join(old_tokens[i1:i2])))
        if tag in ("delete", "replace"):
            ops.append(("delete", "".join(old_tokens[i1:i2])))
        if tag in ("insert", "replace"):
            ops.append(("insert", "".join(new_tokens[j1:j2])))
    return [(tag, text) for tag, text in ops if text]


def render_word_diff(ops):
    """Render word ops inline: deletions as [-x-], insertions as {+x+}."""
    out = []
    for tag, text in ops:
        if tag == "delete":
            out.append(f"[-{text}-]")
        elif tag == "insert":
            out.append(f"{{+{text}+}}")
        else:
            out.append(text)
    return "".join(out)


def side_by_side(old, new, width=100):
    """Two-column view: old lines left, new lines right, markers in the gutter."""
    left_w = max(1, (width - 5) // 2)
    matcher = difflib.SequenceMatcher(a=_lines(old), b=_lines(new))
    rows = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        old_slice = _lines(old)[i1:i2]
        new_slice = _lines(new)[j1:j2]
        if tag == "equal":
            for a_line, b_line in zip(old_slice, new_slice):
                rows.append((" ", a_line, b_line))
        elif tag == "delete":
            rows += [("-", a_line, "") for a_line in old_slice]
        elif tag == "insert":
            rows += [("+", "", b_line) for b_line in new_slice]
        else:  # replace: pair up, leftovers become delete/insert rows
            for k in range(max(len(old_slice), len(new_slice))):
                a_line = old_slice[k] if k < len(old_slice) else ""
                b_line = new_slice[k] if k < len(new_slice) else ""
                rows.append(("!" if a_line and b_line else ("-" if a_line else "+"), a_line, b_line))
    return "\n".join(
        f"{marker} {left:<{left_w}} | {right}" for marker, left, right in rows)


def _read(source):
    if source == "-":
        return sys.stdin.read()
    return Path(source).read_text(encoding="utf-8")


def diff_files(old_path, new_path):
    return _read(old_path), _read(new_path)


def build_parser():
    p = argparse.ArgumentParser(prog="textdiff", description=__doc__)
    p.add_argument("old", help="old file (or - for stdin)")
    p.add_argument("new", help="new file (or - for stdin)")
    p.add_argument("--context", type=int, default=3, help="unified diff context lines")
    p.add_argument("--ignore-blank-lines", action="store_true",
                   help="ignore blank lines when comparing")
    p.add_argument("--stat", action="store_true", help="print added/removed/unchanged counts only")
    p.add_argument("--word", action="store_true", help="word-level diff of the whole texts")
    p.add_argument("--side-by-side", action="store_true", help="two-column view")
    p.add_argument("--width", type=int, default=100)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        old, new = diff_files(args.old, args.new)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.ignore_blank_lines:
        def _eff(t):
            return "\n".join(line for line in t.splitlines() if line.strip())
        if _eff(old) == _eff(new):
            return 0
    if old == new:
        if args.stat:
            print("added=0 removed=0 unchanged=%d" % len(_lines(old)))
        return 0
    if args.stat:
        s = diff_stats(old, new, ignore_blank=args.ignore_blank_lines)
        print(f"added={s['added']} removed={s['removed']} unchanged={s['unchanged']}")
    elif args.word:
        print(render_word_diff(word_diff(old, new)))
    elif args.side_by_side:
        print(side_by_side(old, new, width=args.width))
    else:
        sys.stdout.write(unified_diff(old, new, args.old, args.new, context=args.context, ignore_blank=args.ignore_blank_lines))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
