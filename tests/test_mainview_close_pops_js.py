"""A real view change closes UIPOPS popovers and the Remove-hook dialog (web/js/92-mainview-tabs.js setMainView).

⚠UIPOPS closes only on outside click / Esc, so the digit shortcut (98-a11y) left «Message preview» (#rvq) and the
body-attached «Remove hook» dialog over the new tab. Run under node with stubs; no live files."""
import json
import shutil
import subprocess
import unittest

from tests._load import js_fn
from tests._node import node_e

PRE = r"""
const R = {};
let mainView = 'tools', agView = '', feed = null, place = 'all', q = '';
const mvScroll = {};
const OPEN = { rvq: true };
function popIsOpen(id){ return !!OPEN[id]; }
const UIPOPS = [{ id: 'rvq', inside: '#rvq', close(f){ OPEN.rvq = false; R.rvqFocus = f; } }];
let HNRM = { st: 'prev' };
function hnRmClose(){ HNRM = null; R.hnRm = (R.hnRm || 0) + 1; }
function softErr(){}
const document = { body: {}, activeElement: null, documentElement: { dataset: {} } };
function strStop(){} function tabSet(){} function mvHashSync(){} function applyMainView(){} function buildMv(){}
function mvScrollBack(){} function tlPaint(){} function paintTl(){} function loadTl(){} function tlgTick(){}
let PL_OPEN_ON_PAINT = false;
function plPaint(){ if(PL_OPEN_ON_PAINT) OPEN.rvq = true; }
"""


def run(body):
    code = PRE + js_fn("ovCloseAll") + "\n" + js_fn("mvCloseOverlays") + "\n" + js_fn("setMainView") + "\n" + body + "\nprocess.stdout.write(JSON.stringify(R));"
    r = subprocess.run(node_e(code), capture_output=True, text=True, timeout=20, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class MainViewClosePops(unittest.TestCase):
    def test_switch_closes_popover_and_hookrm(self):
        r = run("setMainView('pipe'); R.open = OPEN.rvq; R.hnrm = HNRM;")
        self.assertFalse(r["open"])
        self.assertIs(r["rvqFocus"], False)        # no focus jump to the popover's opener
        self.assertIsNone(r["hnrm"])
        self.assertEqual(r["hnRm"], 1)

    def test_same_view_closes_nothing(self):
        r = run("setMainView('tools'); R.open = OPEN.rvq; R.hnrm = HNRM;")
        self.assertTrue(r["open"])
        self.assertEqual(r["hnrm"], {"st": "prev"})
        self.assertNotIn("hnRm", r)

    def test_popover_opened_by_new_view_stays_open(self):
        # A jump that opens a popover while the new view paints (hnVdGo) must end with it open.
        r = run("PL_OPEN_ON_PAINT = true; setMainView('pipe'); R.open = OPEN.rvq;")
        self.assertTrue(r["open"])


if __name__ == "__main__":
    unittest.main()
