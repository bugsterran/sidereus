"""Board card menu (88b brBdMenu) closes on a «Select» mode click (.bdck / .bdsbar / [data-bdsel]).

⚠That branch returned early for 88f's own listeners and left the card menu open beside the bar's «Relay ▾».
The delegated click listener runs under node with stubs; no live files."""
import json
import shutil
import subprocess
import unittest

from tests._load import js_all
from tests._node import node_e


def click_handler():
    s = js_all()
    at = s.index("#tbbr [data-bmd]")
    i = s.rindex("document.addEventListener('click'", 0, at)
    return s[i:s.index("\n});", at) + 4]


PRE = r"""
const H = [], R = {paint: 0, open: 0};
let brBoardOn = true, brBdMenu = '';
const brBoard = () => {}, brBoardPaint = () => { R.paint++; }, brBdRelay = () => {}, brBdOpen = () => { R.open++; };
const document = { addEventListener: (t, f) => H.push(f), querySelector: () => null };
// Target matching the given selectors (each comma-separated part checked by exact text).
const tgt = (...m) => ({ closest(sel){ return sel.split(',').some(s => m.includes(s.trim())) ? this : null; }, querySelector: () => null });
const click = t => H.forEach(f => f({ target: t }));
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class BoardMenuExclusive(unittest.TestCase):
    def run_js(self, body):
        r = subprocess.run(node_e(PRE + click_handler() + "\n" + body + "\nprocess.stdout.write(JSON.stringify(R));"),
                           capture_output=True, text=True, timeout=20, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_select_bar_click_closes_menu(self):
        for sel in (".bdsbar", ".bdck", "[data-bdsel]"):
            R = self.run_js("brBdMenu = 'k1'; click(tgt('#feed .bdtab', '%s')); R.menu = brBdMenu;" % sel)
            self.assertEqual((R["menu"], R["paint"], R["open"]), ("", 1, 0), sel)

    def test_select_click_without_menu_does_not_repaint(self):
        R = self.run_js("click(tgt('#feed .bdtab', '.bdsbar')); R.menu = brBdMenu;")
        self.assertEqual((R["menu"], R["paint"], R["open"]), ("", 0, 0))


if __name__ == "__main__":
    unittest.main()
