"""Worktree sub-line (.swts): the state label shrinks and the name keeps a floor, so a 320px pinned column never scrolls sideways."""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def css(name):
    with open(os.path.join(ROOT, "web", "css", name), encoding="utf-8") as fh:
        return re.sub(r"/\*.*?\*/", "", fh.read(), flags=re.S)


def decl(src, selector):
    m = re.search(r"(?m)^" + re.escape(selector) + r"\{([^}]*)\}", src)
    assert m, selector
    return dict(
        (k.strip(), v.strip())
        for k, v in (p.split(":", 1) for p in m.group(1).split(";") if ":" in p)
    )


class WtSublineShrink(unittest.TestCase):
    def test_state_label_shrinks(self):
        # a fixed 102px state label left the worktree name 0px wide (scrollWidth 251 vs 210)
        d = decl(css("60-sessions.css"), ".swts .swtst")
        self.assertNotEqual(d["flex"].split()[1], "0", d)
        self.assertIn("min-width", d)
        self.assertEqual(d["overflow"], "hidden")
        self.assertEqual(d["text-overflow"], "ellipsis")
        self.assertEqual(d["white-space"], "nowrap")

    def test_name_has_floor(self):
        d = decl(css("60-sessions.css"), ".swts .sti .v")
        self.assertNotIn(d.get("min-width", "0"), ("0", "0px"), d)

    def test_one_line(self):
        self.assertEqual(decl(css("60-sessions.css"), ".stiw.swts .sti")["flex-wrap"], "nowrap")


if __name__ == "__main__":
    unittest.main()
