"""The Sessions hover hold (web/js/40-sessions.js, 40b buildSessions) must not freeze the list:
leaving the window, blur/visibilitychange and a resting pointer past SESS_HOVER_HOLD_MS all let the redraw through."""
import json
import os
import shutil
import subprocess
import unittest

from tests._load import js_fn
from tests._node import node_e

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STUB = r"""
let NOW = 1000000; Date.now = () => NOW;
const L = {};
const on = (k, f) => { (L[k] = L[k] || []).push(f); };
const fire = (k, e) => (L[k] || []).forEach(f => f(e || {}));
const els = {sess: {id: 'sess', html: ''}};
const SESSEL = {closest: q => q === '#sess' ? els.sess : null}, OUT = {closest: () => null};
const document = {getElementById: id => els[id] || null, querySelectorAll: () => [], addEventListener: (k, f) => on('d:' + k, f)};
const window = {addEventListener: (k, f) => on('w:' + k, f)};
const morphHtml = (box, h) => { box.html = h; return true; };
const setHtml = morphHtml;
const esc = s => String(s), T = s => s;
const TV = o => o.msg.replace('{n}', o.vars.n);
let stFil = '', idleMin = 0, gitFil = '';
const ACC_OTH = {sess: true};
let SESS = [{id: 'a', sid: 'a', state: 'tool'}];
const buildFilters = () => {}, isIdle = () => true, hasGit = () => true;
const acctPick = () => null, acctInPick = () => true, acctOthHtml = () => '';
const wfFoldBtns = () => '', sessRowHtml = x => '<row ' + x.id + '>';
const sessFit = () => {}, sessClick = () => {};
"""


def _hover_block():
    with open(os.path.join(ROOT, "web", "js", "40-sessions.js"), encoding="utf-8") as f:
        src = f.read()
    end = src.index("// ── Global search palette")
    return src[:end]


def _js(body):
    src = STUB + _hover_block() + "\n" + js_fn("buildSessions") + "\n" + body
    r = subprocess.run(node_e(src), capture_output=True, text=True, timeout=20, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


HOVER = ("buildSessions(); fire('d:mouseover', {target: SESSEL}); fire('d:mousemove', {target: SESSEL});"
         "SESS = SESS.concat([{id: 'sub', sid: 'sub', state: 'tool'}]); buildSessions();"
         "const held = els.sess.html.indexOf('sub') >= 0;")


@unittest.skipUnless(shutil.which("node"), "node not installed")
class SessHoverHold(unittest.TestCase):
    def test_moving_pointer_holds(self):
        o = _js(HOVER + "console.log(JSON.stringify({held: held, dirty: sessDirty}));")
        self.assertFalse(o["held"])   # tooltip guard still holds while the pointer is active
        self.assertTrue(o["dirty"])

    def test_pointer_leaves_window_flushes(self):
        o = _js(HOVER + "fire('d:mouseout', {target: SESSEL, relatedTarget: null});"
                "console.log(JSON.stringify({held: held, h: els.sess.html, hov: sessHover, dirty: sessDirty}));")
        self.assertFalse(o["held"])
        self.assertIn("<row sub>", o["h"])
        self.assertEqual([o["hov"], o["dirty"]], [False, False])

    def test_mouseout_inside_window_keeps_hold(self):
        o = _js(HOVER + "fire('d:mouseout', {target: SESSEL, relatedTarget: SESSEL});"
                "console.log(JSON.stringify({h: els.sess.html, hov: sessHover}));")
        self.assertNotIn("<row sub>", o["h"])
        self.assertTrue(o["hov"])

    def test_blur_and_hidden_flush(self):
        for ev in ("w:blur", "d:visibilitychange"):
            o = _js(HOVER + "fire('" + ev + "');console.log(JSON.stringify({h: els.sess.html, hov: sessHover}));")
            self.assertIn("<row sub>", o["h"], ev)
            self.assertFalse(o["hov"], ev)

    def test_resting_pointer_past_cap_redraws(self):
        o = _js(HOVER + "NOW += SESS_HOVER_HOLD_MS + 1; buildSessions();"
                "console.log(JSON.stringify({held: held, h: els.sess.html, dirty: sessDirty}));")
        self.assertFalse(o["held"])
        self.assertIn("<row sub>", o["h"])
        self.assertFalse(o["dirty"])

    def test_movement_renews_hold(self):
        o = _js(HOVER + "NOW += SESS_HOVER_HOLD_MS - 500; fire('d:mousemove', {target: SESSEL});"
                "NOW += 1000; buildSessions(); console.log(JSON.stringify({h: els.sess.html}));")
        self.assertNotIn("<row sub>", o["h"])


if __name__ == "__main__":
    unittest.main()
