"""One page overlay at a time (web/js/92-mainview-tabs.js ovCloseAll and its openers).

⚠#bell / #vwb / #gear stop propagation, so the alarm, saved views and UIPOPS popovers never saw each other's outside
click and stacked; keyboard openers (tlq «?», «Runs», help) had no outside click at all. Also: digit/`?` shortcuts are
dead under the Quota modal (SDRW_OPEN) and ⌘K does not open the palette over Settings. Node with stubs; no live files."""
import json
import re
import shutil
import subprocess
import unittest

from tests._load import js_all, js_fn
from tests._node import node_e


def run(code):
    r = subprocess.run(node_e(code), capture_output=True, text=True, timeout=20, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


def line(pat):
    """One top-level statement line from the concatenated web/js (same bytes as the PAGE)."""
    m = re.search(pat, js_all(), re.M)
    if m is None:
        raise LookupError("web/js: no line " + pat)
    return m.group(0)


def keydown(marker):
    """The `document.addEventListener('keydown', ...)` block that contains `marker`."""
    s = js_all()
    at = s.index(marker)
    i = s.rindex("document.addEventListener('keydown'", 0, at)
    return s[i:s.index("\n});", at) + 4]


# UIPOPS popovers backed by OPEN; alarm and saved views as flags.
OV = r"""
const R = {}, OPEN = {};
const UIPOPS = [];
function popReg(id, inside, close){ UIPOPS.push({ id, inside, close }); }
const popIsOpen = id => !!OPEN[id];
const softErr = () => {};
let alarmOpen = false, vwOpen = false;
function openAlarm(f){ alarmOpen = f === undefined ? !alarmOpen : f; }
function vwPaint(){}
const document = { activeElement: null, body: {} };
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class OvCloseAll(unittest.TestCase):
    def ov(self, body):
        return run(OV + js_fn("ovCloseAll") + "\n" + js_fn("vwClose") + "\n"
                   + "popReg('a', '#a', f => { OPEN.a = false; R.aBack = f; }); popReg('b', '#b', f => { OPEN.b = false; R.bBack = f; });\n"
                   + "function all(){ OPEN.a = OPEN.b = true; alarmOpen = vwOpen = true; }\n"
                   + body + "\nR.st = {a: !!OPEN.a, b: !!OPEN.b, alarm: alarmOpen, vw: vwOpen};"
                   + "process.stdout.write(JSON.stringify(R));")

    def test_no_keep_closes_everything(self):
        r = self.ov("all(); ovCloseAll();")
        self.assertEqual(r["st"], {"a": False, "b": False, "alarm": False, "vw": False})
        self.assertIs(r["aBack"], False)   # no focus jump to the popover's opener

    def test_keep_popover(self):
        r = self.ov("all(); ovCloseAll('a');")
        self.assertEqual(r["st"], {"a": True, "b": False, "alarm": False, "vw": False})

    def test_keep_alarm(self):
        r = self.ov("all(); ovCloseAll('alarm');")
        self.assertEqual(r["st"], {"a": False, "b": False, "alarm": True, "vw": False})

    def test_keep_vw(self):
        r = self.ov("all(); ovCloseAll('vw');")
        self.assertEqual(r["st"], {"a": False, "b": False, "alarm": False, "vw": True})

    def test_focus_inside_alarm_keeps_it(self):
        # Alarm card actions switch views: the alarm the person is working in stays open.
        r = self.ov("all(); document.activeElement = {closest: s => s === '#alarm' ? {} : null}; ovCloseAll();")
        self.assertEqual(r["st"], {"a": False, "b": False, "alarm": True, "vw": False})

    def test_focus_on_alarm_panel_itself_closes_it(self):
        # openAlarm focuses #alarm itself; counting that kept the alarm under «?» help and across view switches.
        r = self.ov("all(); document.activeElement = {id: 'alarm', closest: s => s === '#alarm' ? {} : null}; ovCloseAll('kbhelp');")
        self.assertEqual(r["st"], {"a": False, "b": False, "alarm": False, "vw": False})

    def test_focus_elsewhere_closes_alarm(self):
        r = self.ov("all(); document.activeElement = {closest: () => null}; ovCloseAll('kbhelp');")
        self.assertEqual(r["st"], {"a": False, "b": False, "alarm": False, "vw": False})


@unittest.skipUnless(shutil.which("node"), "node not installed")
class MvCloseOverlays(unittest.TestCase):
    def test_view_switch_closes_overlays_and_export_menu(self):
        r = run(OV + js_fn("ovCloseAll") + "\n" + js_fn("vwClose") + "\n" + js_fn("mvCloseOverlays") + "\n"
                + "const ARCH = {xm: '/repo'}; popReg('a', '#a', () => { OPEN.a = false; });"
                + "OPEN.a = true; alarmOpen = vwOpen = true; mvCloseOverlays();"
                + "process.stdout.write(JSON.stringify({xm: ARCH.xm, a: !!OPEN.a, alarm: alarmOpen, vw: vwOpen}));")
        self.assertEqual(r, {"xm": "", "a": False, "alarm": False, "vw": False})


# The bell / saved-views button handlers, evaluated from their own source lines.
OPENERS = r"""
const EL = { bell: {}, vwb: {} };
document.getElementById = id => EL[id] || null;
const vwb = EL.vwb;
const ev = () => ({ stopPropagation(){} });
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class AlarmVsSavedViews(unittest.TestCase):
    def openers(self, body):
        return run(OV + OPENERS + js_fn("ovCloseAll") + "\n" + js_fn("vwClose") + "\n"
                   + line(r"^document\.getElementById\('bell'\)\.onclick=.*$") + "\n"
                   + line(r"^if\(vwb\) vwb\.onclick = .*$") + "\n"
                   + body + "\nprocess.stdout.write(JSON.stringify({alarm: alarmOpen, vw: vwOpen}));")

    def test_bell_closes_saved_views(self):
        self.assertEqual(self.openers("vwOpen = true; EL.bell.onclick(ev());"), {"alarm": True, "vw": False})

    def test_saved_views_close_alarm(self):
        self.assertEqual(self.openers("alarmOpen = true; EL.vwb.onclick(ev());"), {"alarm": False, "vw": True})

    def test_bell_toggle_closes_only_itself(self):
        self.assertEqual(self.openers("EL.bell.onclick(ev()); EL.bell.onclick(ev());"), {"alarm": False, "vw": False})


# Timeline «?» (tlqp) and «Runs» (tlplhp): popGet opens, popHide closes, both registered in UIPOPS.
TL = r"""
const T = s => s, esc = s => String(s), NL = '\n', tlHelpText = () => 'help';
const btn = () => ({ setAttribute(){} });
const EL = { tlq: btn(), tlplhb: btn() };
document.getElementById = id => EL[id] || null;
function popGet(id){ OPEN[id] = true; return { setAttribute(){}, querySelectorAll: () => [] }; }
function popHide(id){ OPEN[id] = false; }
function popAnchor(){}
function tlPlHeadFill(){}
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class TimelinePopovers(unittest.TestCase):
    def tl(self, body):
        names = ("ovCloseAll", "vwClose", "tlqClose", "tlqToggle", "tlPlHeadClose", "tlPlHeadToggle")
        return run(OV + TL + "\n".join(js_fn(n) for n in names) + "\n"
                   + "popReg('tlqp', '#tlqp, #tlq', tlqClose); popReg('tlplhp', '#tlplhp, #tlplhb', tlPlHeadClose);\n"
                   + body + "\nprocess.stdout.write(JSON.stringify({q: !!OPEN.tlqp, runs: !!OPEN.tlplhp, alarm: alarmOpen}));")

    def test_runs_closes_help(self):
        self.assertEqual(self.tl("tlqToggle(EL.tlq); tlPlHeadToggle(EL.tlplhb);"), {"q": False, "runs": True, "alarm": False})

    def test_help_closes_runs_and_alarm(self):
        self.assertEqual(self.tl("alarmOpen = true; tlPlHeadToggle(EL.tlplhb); tlqToggle(EL.tlq);"),
                         {"q": True, "runs": False, "alarm": False})


# 98-a11y shortcuts and the 40-sessions ⌘K palette handler.
KEYS = r"""
const LOG = [], H = [];
let ISPOP = false, ISWP = false, ISBP = false, wkOn = false, cpOn = false, cpRows = [], cpSel = 0, SDRW_OPEN = false;
const OPEN = {};
const tourIsOpen = () => false, kbTyping = () => false, softErr = () => {};
const popIsOpen = id => !!OPEN[id];
const kbHelpOpen = () => { LOG.push('help'); }, kbHelpClose = () => {}, kbHelpYield = () => {}, kbSearchBox = () => null;
const setMainView = v => LOG.push('mv:' + v);
const cpOpen = () => { cpOn = true; LOG.push('palette'); }, cpClose = () => { cpOn = false; LOG.push('palette-close'); };
const CFGM = { hidden: true };
const MVB = [{ dataset: { mv: 'pipe' } }, { dataset: { mv: 'time' } }];
const document = { addEventListener: (t, f) => H.push(f),
  getElementById: id => id === 'cfgm' ? CFGM : null,
  querySelectorAll: s => s === '#mvw .mvb' ? MVB : [] };
function fire(o){ const e = Object.assign({ key: '', code: '', target: { tagName: 'BODY' }, defaultPrevented: false,
  preventDefault(){ this.defaultPrevented = true; } }, o); H.forEach(f => f(e)); }
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ModalShortcuts(unittest.TestCase):
    def keys(self, body):
        return run(KEYS + js_fn("kbKey") + "\n"
                   + keydown("if(/^[1-9]$/.test(k)){") + "\n" + keydown("Cmd+K (mac)") + "\n"
                   + "const R = {};" + body + "process.stdout.write(JSON.stringify(R));")

    def test_quota_modal_blocks_digits_and_help(self):
        R = self.keys("SDRW_OPEN = true; fire({key: '2'}); fire({key: '?'}); R.modal = LOG.slice(); LOG.length = 0;"
                      "SDRW_OPEN = false; fire({key: '2'}); R.free = LOG.slice();")
        self.assertEqual(R["modal"], [])
        self.assertEqual(R["free"], ["mv:time"])   # control: same key switches the view without the modal

    def test_cmd_k_not_over_settings(self):
        R = self.keys("CFGM.hidden = false; fire({key: 'k', metaKey: true}); R.cfg = LOG.slice(); LOG.length = 0;"
                      "CFGM.hidden = true; fire({key: 'k', metaKey: true}); R.free = LOG.slice(); LOG.length = 0;"
                      "CFGM.hidden = false; fire({key: 'k', metaKey: true}); R.close = LOG.slice();")
        self.assertEqual(R["cfg"], [])
        self.assertEqual(R["free"], ["palette"])
        self.assertEqual(R["close"], ["palette-close"])   # an open palette still closes on ⌘K


if __name__ == "__main__":
    unittest.main()
