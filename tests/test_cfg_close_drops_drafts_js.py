"""cfgClose discards unsaved Settings edits (feature toggles, mailbox watch, preference texts and their errors)
and keeps saved-result notes. Pure functions under node with stubs; no live files."""
import json
import subprocess
import unittest

from tests._load import js_fn
from tests._node import node_e


def run(body):
    r = subprocess.run(node_e(body), capture_output=True, text=True, timeout=20, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


PRE = """
let MPF_PEND = {f1: true}, MPF_NOTE = {ok: 1}, MW_PEND = {mode: 'on', projects: {}}, MW_NOTE = {ok: 1};
let MPERR = {port: 'bad'}, MPDONE = {lang: 1};
const MPDRAFT = {port: '80', cc_compact_window: '1'};
const M = {hidden: false}, G = {classList: {remove(){}}, setAttribute(){}, focus(){}};
globalThis.document = {getElementById: id => id === 'cfgm' ? M : id === 'gear' ? G : null};
"""


class CfgCloseDropsDrafts(unittest.TestCase):
    def test_close_drops_unsaved_keeps_notes(self):
        out = run(PRE + js_fn("cfgDropDrafts") + js_fn("cfgClose") + """
cfgClose();
console.log(JSON.stringify({h: M.hidden, f: MPF_PEND, w: MW_PEND, d: MPDRAFT, e: MPERR,
  fn: MPF_NOTE, wn: MW_NOTE, done: MPDONE}));""")
        self.assertTrue(out["h"])
        self.assertIsNone(out["f"])
        self.assertIsNone(out["w"])
        self.assertEqual((out["d"], out["e"]), ({}, {}))
        self.assertEqual((out["fn"], out["wn"], out["done"]), ({"ok": 1}, {"ok": 1}, {"lang": 1}))

    def test_close_keeps_post_save_outcome(self):
        # A saved value reverted by a running Claude Code: MPERR set after the save, no draft, MPDONE 2.
        out = run(PRE + js_fn("cfgDropDrafts") + js_fn("cfgClose") + """
MPERR.cc_compact_window = 'Not applied'; delete MPDRAFT.cc_compact_window; MPDONE.cc_compact_window = 2;
MPERR.cc_acct0 = 'bad window';
cfgClose();
console.log(JSON.stringify({e: MPERR, d: MPDRAFT, done: MPDONE}));""")
        self.assertEqual(out["d"], {})
        self.assertEqual(out["e"], {"cc_compact_window": "Not applied", "cc_acct0": "bad window"})
        self.assertEqual(out["done"]["cc_compact_window"], 2)

    def test_already_closed_touches_nothing(self):
        out = run(PRE + js_fn("cfgDropDrafts") + js_fn("cfgClose") + """
M.hidden = true; cfgClose();
console.log(JSON.stringify({f: MPF_PEND, d: MPDRAFT}));""")
        self.assertEqual(out["f"], {"f1": True})
        self.assertEqual(out["d"], {"port": "80", "cc_compact_window": "1"})


if __name__ == "__main__":
    unittest.main()
