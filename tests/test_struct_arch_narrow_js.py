"""Structure «Architecture» narrow header (84j archChipsHtml / archChipOver / archChipFit, 79 @media max-width:1439px):
below 1440px the header chips fold into one line with a «+N» button (R1), warning chips stay on that line (R2), the legend
hides behind a «Legend» toggle (R3), and both choices survive the poll repaint and «Redraw» (R4)."""
import json
import os
import re
import shutil
import subprocess
import unittest

from tests._load import js_fn
from tests._node import node_e
from tests.test_struct_arch_devfilter_js import CLICK, D, PAINT
from tests.test_struct_arch_js import FNS, PRE, SEND, _read

_CSS = _read(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "css", "79-structure-arch.css"))
_CHK = _read(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "js", "84l-structure-arch-checks.js"))
NARROW = ["archChipsHtml", "archChipOver", "archChipFit"]
# Fake .archchips: tops = chip offsetTop values; wrap = extra chips pushed down while the button shows (second pass).
DOM = ("function mk(tops, w, wrap){ const btn = {hidden: true, textContent: '', at: {}, setAttribute(k, v){ this.at[k] = v; },"
       " closest(s){ return s === '.archchips' ? ch : null; }};"
       " const kids = tops.map((t, i) => ({ get offsetTop(){ return !btn.hidden && i >= tops.length - (wrap || 0) ? 25 : t; } }));"
       " const chc = {children: kids}; const ch = {offsetWidth: w, matches(s){ return s === '.archchips'; },"
       " querySelector(s){ return s === '.archchc' ? chc : s === '[data-archn]' ? btn : null; }}; return {ch, btn}; }")


def run(body, lang="en"):
    pre = PRE if lang == "ko" else PRE.replace("const LANG = 'ko';", "const LANG = 'en';", 1)
    js = ("process.env.TZ = 'UTC';\n" + pre + "\nlet ARCH_CHRO = null;\n" + "\n".join(js_fn(n) for n in FNS + NARROW) + "\n" + SEND
          + "\n" + DOM + "\n(async () => {\n" + body + "\n})().catch(e => { console.error(e); process.exit(1); });")
    r = subprocess.run(node_e(js), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    if r.returncode != 0:
        raise AssertionError(r.stderr.decode())
    return json.loads(r.stdout)


def _media(css):
    i = css.index("@media (max-width:1439px){")
    j, depth = css.index("{", i), 0
    for k in range(j, len(css)):
        depth += {"{": 1, "}": -1}.get(css[k], 0)
        if depth == 0:
            return css[j + 1:k], css[:i] + css[k + 1:]
    raise AssertionError("unclosed @media")


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ArchNarrow(unittest.TestCase):
    def test_R1_chips_wrap_and_button(self):
        r = run("const a = archChipsHtml('<em>x</em>'); ARCH.chx = true; const b = archChipsHtml(''); ARCH.chx = false;"
                "const o = mk([0, 0, 0, 25, 25], 600); archChipFit(o.ch);"
                "const z = mk([0, 25, 25], 0); archChipFit(z.ch);"
                "const f = mk([0, 0, 1], 600); archChipFit(f.ch);"
                "const w = mk([0, 0, 0, 0, 25], 600, 2); archChipFit(w.ch);"
                "ARCH.chx = true; const e = mk([0, 0, 25], 600); archChipFit(e.ch); ARCH.chx = false;"
                "console.log(JSON.stringify([a, b, [o.btn.hidden, o.btn.textContent, o.btn.at['aria-label']], [z.btn.hidden, z.btn.textContent],"
                " [f.btn.hidden, f.btn.textContent], [w.btn.hidden, w.btn.textContent], [e.btn.hidden, e.btn.textContent]]));")
        self.assertEqual(r[0], '<span class=archchips><span class=archchc><em>x</em></span>'
                               '<button type=button class="strbg archchn" data-archn aria-expanded=false hidden></button></span>')
        self.assertIn("aria-expanded=true", r[1])
        self.assertEqual(r[2], [False, "+2", "2 more"])
        self.assertEqual(r[3], [True, ""])          # no layout: unknown, never «+0»
        self.assertEqual(r[4], [True, ""])          # one row (1px jitter): nothing folded
        self.assertEqual(r[5], [False, "+2"])       # second pass counts the chip the button pushed down
        self.assertEqual(r[6], [False, "Less"])
        ko = run("const o = mk([0, 25], 600); archChipFit(o.ch); console.log(JSON.stringify(o.btn.at['aria-label']));", "ko")
        self.assertEqual(ko, "나머지 1개")

    def test_R1_over_count(self):
        r = run("console.log(JSON.stringify([archChipOver([10, 10, 13, 15, 40]), archChipOver([]), archChipOver([NaN, undefined]), archChipOver(null)]));")
        self.assertEqual(r, [2, 0, 0, 0])

    def test_R1_observer_on_chips_once(self):
        r = run("const L = []; globalThis.ResizeObserver = class { constructor(f){ this.f = f; } observe(x){ L.push(['o', x.id]); } disconnect(){ L.push(['d']); } };"
                "const a = mk([0], 600), b = mk([0], 600); a.ch.id = 'a'; b.ch.id = 'b';"
                "archChipFit(a.ch); archChipFit(a.ch); archChipFit(b.ch); console.log(JSON.stringify(L));")
        self.assertEqual(r, [["d"], ["o", "a"], ["d"], ["o", "b"]])   # re-observing the same node would re-fire it

    def test_R1_click_toggles_no_repaint(self):
        r = run("const HS = []; document.addEventListener = (k, f) => { if(k === 'click') HS.push(f); }; function kbHold(){}"
                "eval(" + json.dumps(CLICK) + ");"
                "const o = mk([0, 0, 25, 25], 600), lb = {at: {}, setAttribute(k, v){ this.at[k] = v; }}, tab = {};"
                "const ev = x => ({target: {closest(s){ return s === '.archtab' ? tab : s === '[data-archn]' ? (x === 'n' ? o.btn : null) : s === '[data-arlg]' ? (x === 'l' ? lb : null) : null; }}});"
                "HS[0](ev('n')); const a = [ARCH.chx, o.btn.at['aria-expanded'], o.btn.textContent, PAINTS];"
                "HS[0](ev('n')); const b = [ARCH.chx, o.btn.at['aria-expanded'], o.btn.textContent, PAINTS];"
                "HS[0](ev('l')); const c = [ARCH.leg, lb.at['aria-expanded'], PAINTS]; HS[0](ev('l'));"
                "console.log(JSON.stringify([a, b, c, ARCH.leg, lb.at['aria-expanded']]));")
        self.assertEqual(r[0], [True, "true", "Less", 0])
        self.assertEqual(r[1], [False, "false", "+2", 0])
        self.assertEqual(r[2], [True, "true", 0])
        self.assertEqual(r[3:], [False, "false"])

    def test_R2_warn_first_css(self):
        med, _ = _media(_CSS)
        self.assertIn(".archchc>.strbg-dvf,.archchc>.strbg-archcki{order:-1}", med)
        self.assertIn('class="strbg strbg-archcki', _CHK)   # the security chip really carries that class
        r = run("globalThis.archChkHdBtn = () => '<button type=button class=\"strbg strbg-archcki\" data-arck>Security issues 3</button>';"
                "console.log(JSON.stringify(archChipsHtml(archHeadNote(" + json.dumps(D) + "))));")
        chc = re.search(r"<span class=archchc>(.*)</span><button[^>]*data-archn", r).group(1)
        self.assertIn('class="strbg strbg-cy strbg-dvf" data-ardv', chc)
        self.assertIn('class="strbg strbg-archcki" data-arck', chc)
        self.assertNotIn("<span", chc)   # direct children of .archchc, so `order` applies

    def test_R3_legend_button(self):
        r = run("const m = " + json.dumps(D["modules"]) + ", e = " + json.dumps(D["edges"]) + ";"
                "const on = archBarHtml(m, e, '', false, false, '', false, true), off = archBarHtml(m, e, '', false, false, '', false, false),"
                " fo = archBarHtml(m, e, 'a', false, false, '', false, true); ARCH.leg = true; const op = archBarHtml(m, e, '', false, false, '', false, true); ARCH.leg = false;"
                + PAINT + "ARCH.cache['/r'] = " + json.dumps(D) + "; const h = pt();"
                "console.log(JSON.stringify([on, off, fo, op, h]));")
        on, off, fo, op, h = r
        self.assertTrue(on.endswith("<button type=button class=archlgt data-arlg aria-expanded=false>Legend</button></div>"))
        self.assertNotIn("data-arlg", off)
        self.assertNotIn("data-arlg", fo)      # focus bar: no toggle
        self.assertIn("data-arlg aria-expanded=true", op)
        top = h.split("<div class=archtop>", 1)[1].split("<div class=archdg", 1)[0]
        self.assertIn("data-arlg", top)
        self.assertIn('<div class="archleg mmd"', top)   # legend stays in .archtop (CSS hides it), not dropped
        self.assertIn("class=archchips", h.split("</H>", 1)[0])
        ko = run("console.log(JSON.stringify(archBarHtml(" + json.dumps(D["modules"]) + ", " + json.dumps(D["edges"]) + ", '', false, false, '', false, true)));", "ko")
        self.assertIn(">범례</button>", ko)
        med, _ = _media(_CSS)
        self.assertIn(".archtop>.archleg.mmd{display:none}", med)
        self.assertIn(".archtop:has([data-arlg][aria-expanded=true])>.archleg.mmd{display:flex}", med)

    def test_R3_wide_unchanged_css(self):
        med, rest = _media(_CSS)
        wide = ".wvh .archchips,.wvh .archchc{display:contents;overflow:visible;text-overflow:clip;white-space:inherit;font-size:inherit;color:inherit}"
        self.assertIn(wide, rest)   # ⚠.wvh span{overflow:hidden} on a display:contents box = 0x0 clip rect (focus «clipped out of view»)
        self.assertIn(".wvh .archchc{display:flex", med)   # narrow rules out-rank the .wvh reset
        self.assertIn(".strh .strbg.archchn,.archlgt{display:none}", rest)
        self.assertIn(".archleg.mmd{display:flex", rest)
        for sel in (".archtop>.archleg", "max-height", "order:-1"):
            self.assertNotIn(sel, rest.split(wide, 1)[1])   # wide: nothing folds or reorders
        self.assertIn(".strh .strbg.archchn:not([hidden]){display:inline-block", med)

    def test_R4_state_survives_repaint(self):
        r = run(PAINT + "ARCH.cache['/r'] = " + json.dumps(D) + "; const a = pt(); ARCH.chx = true; ARCH.leg = true;"
                "box.querySelector = s => s === '.archtab' ? {} : null; box.innerHTML = 'KEPT'; archPaint(box, head); const same = box.innerHTML === 'KEPT';"   # flip is in place: same sig, no repaint
                "const b = pt(); ARCH.cache['/r'] = JSON.parse(JSON.stringify(ARCH.cache['/r'])); archPaint(box, head); const c = box.innerHTML;"
                "console.log(JSON.stringify([same, b, c, ARCH.chx, ARCH.leg]));")
        same, poll, redraw = r[0], r[1], r[2]
        self.assertTrue(same)
        for h in (poll, redraw):
            self.assertIn("data-archn aria-expanded=true", h)
            self.assertIn("data-arlg aria-expanded=true", h)
        self.assertEqual(r[3:], [True, True])


if __name__ == "__main__":
    unittest.main()
