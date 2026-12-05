"""Attention row action bar (web/js/17-attention.js attnRowHTML): Done, Later and the menu button always end the row in one
right-pinned group (.atk), so Done/Later keep the same x whatever buttons precede them (web/css/62-attention.css)."""
import json
import os
import re
import shutil
import unittest

from tests._load import js_fn
from tests.test_attention_actions_js import run, sess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def html_for(sigs, login=True, dirty=False):
    rows = [{"sid": "s1", "cwd": "/w/s1", "project": "s1", "sigs": sigs}]
    s = dict(sess("s1", login), git="~1" if dirty else "")   # a dirty tree adds the diff button
    return run("""
      SESS = [%s]; ATTN = {rows: %s}; const a = attnRows(), x = a.shown.concat(a.low)[0];
      console.log(JSON.stringify(attnRowHTML(x)));
    """ % (json.dumps(s), json.dumps(rows)))


def at2(h):
    return re.search(r"<div class=at2>(.*?)</div>", h, re.S).group(1)


ASK = {"k": "ask", "pts": 90, "since": 1000}
SEEN = {"k": "bgdone", "pts": 10, "since": 900, "keys": ["t|agent|s1"]}
VARIANTS = [([ASK], False), ([ASK], True), ([ASK, SEEN], False), ([ASK, SEEN], True)]


@unittest.skipUnless(shutil.which("node"), "node not installed")
class FixedGroup(unittest.TestCase):
    def test_every_row_ends_in_atk(self):
        counts = set()
        for sigs, dirty in VARIANTS:
            for login in (True, False):
                bar = at2(html_for(sigs, login, dirty))
                counts.add(bar.count("<button"))
                m = re.search(r"<span class=atk>(.*?)</span>$", bar, re.S)
                self.assertIsNotNone(m, bar)
                grp = m.group(1)
                self.assertEqual(re.findall(r'data-aa="(\w+)"', grp), ["done", "later", "snz"])
                self.assertIn('class="atb atx"', grp)
                self.assertLess(bar.index("<span class=atl>"), bar.index("<span class=atk>"))   # life text before the group
                self.assertEqual(bar.count('data-aa="done"'), 1)
        self.assertGreaterEqual(len(counts), 3)   # rows really differ in how many buttons precede the group

    def test_low_row_group_has_menu_only(self):
        grp = re.search(r"<span class=atk>(.*?)</span>", at2(html_for([{"k": "done", "pts": 5, "since": 1000}])), re.S).group(1)
        self.assertEqual(re.findall(r'data-aa="(\w+)"', grp), ["snz"])

    def test_focus_restore_finds_buttons_inside_group(self):
        src = js_fn("attnFocusBack")
        self.assertIn("row.querySelector('[data-aa=\"' + CSS.escape(fo.aa)", src)


class Css(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "web", "css", "62-attention.css"), encoding="utf-8") as f:
            cls.css = f.read()

    def test_group_pinned_right(self):
        m = re.search(r"\.attn \.atk\{([^}]*)\}", self.css)
        self.assertIsNotNone(m)
        for d in ("display:flex", "flex:none", "margin-left:auto"):
            self.assertIn(d, m.group(1))

    def test_life_text_gives_way_first(self):
        m = re.search(r"\.attn \.atl\{([^}]*)\}", self.css)
        self.assertIn("min-width:0", m.group(1))
        self.assertIn("flex:1 1 0", m.group(1))
        self.assertNotIn("margin-left:auto", m.group(1))
        self.assertNotRegex(self.css, r"button\.atx\{[^}]*margin-left:auto")

    def test_narrow_rule(self):
        m = re.search(r"@media \(max-width:1000px\)\{([^\n]*)\}", self.css)
        self.assertIsNotNone(m)
        self.assertIn(".attn .atl{display:none}", m.group(1))
        self.assertIn(".attn .atk{margin-left:auto}", m.group(1))


if __name__ == "__main__":
    unittest.main()
