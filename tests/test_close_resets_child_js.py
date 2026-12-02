"""Closing a parent clears its child state (sweep 38): strPickProj / #strtf drop strPan, brBoard(false) drops the
88f selection, wtClose drops the WPCH chooser of the closed tab. Pure functions under node with stubs; no live files."""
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


STR_PRE = """
let strOn = ['/a'], strAuto = 1, strZoom = 'z', strErr = 'e', strTests = 0, STR = null, GO = 0;
let strPan = {ak: 'k', fk: 'f', name: 'n'};
function tabSet(){} function strStop(){} function strRebuild(){} function paintStruct(){} function loadStruct(){}
function lsSet(){} function strGo(){ GO++; } function strToggle(){} function strBrWire(){}
"""


class StructPanel(unittest.TestCase):
    def test_pick_other_project_closes_panel(self):
        out = run(STR_PRE + js_fn("strPickProj") + """
strPickProj('/a'); const same = strPan !== null;
strPickProj('/b');
console.log(JSON.stringify({same: same, pan: strPan, zoom: strZoom}));""")
        self.assertTrue(out["same"])          # same project -> early return, panel kept
        self.assertIsNone(out["pan"])
        self.assertEqual(out["zoom"], "")

    def test_tests_filter_closes_panel_slider_keeps_it(self):
        out = run(STR_PRE + js_fn("strWire") + """
const EL = {strtf: {value: '1'}, strrg: {value: '3'}};
globalThis.document = {getElementById: id => EL[id] || null, querySelectorAll: () => []};
strWire();
EL.strrg.oninput(); const kept = strPan !== null;
EL.strtf.onchange();
console.log(JSON.stringify({kept: kept, go: GO, pan: strPan, tests: strTests}));""")
        self.assertTrue(out["kept"])          # the time slider (strGo) leaves the panel open
        self.assertEqual(out["go"], 1)
        self.assertIsNone(out["pan"])
        self.assertEqual(out["tests"], 1)


BR_PRE = """
let brBoardOn = true, brBdMenu = 'x', mainView = 'br', bdSelOn = true, bdSel = ['s1'], bdSelMenu = true, PB = 0, LB = 0;
function brBoardSave(){} function setMainView(){} function paintBr(){ PB++; } function loadBr(){ LB++; }
"""


class Board(unittest.TestCase):
    def test_leave_board_clears_selection(self):
        out = run(BR_PRE + js_fn("brBoard") + """
brBoard(true); const kept = bdSelOn && bdSel.length === 1 && bdSelMenu;
brBoard(false);
console.log(JSON.stringify({kept: kept, on: bdSelOn, sel: bdSel, menu: bdSelMenu, lb: LB}));""")
        self.assertTrue(out["kept"])
        self.assertEqual([out["on"], out["sel"], out["menu"], out["lb"]], [False, [], False, 1])


WT_PRE = """
let wtabs, wtData, wtScroll, wtSplit = false, wtPanes, wtFocus = 1, agentTid = '', agentCwd = '', agentData = null, WPCH;
function buildMv(){} function wkClose(){} function wtActivate(){} function workPaint(){} function wtShown(){ return []; }
function wtKeyOf(){ return ''; } function wtSetFocus(){}
function reset(ch){ wtabs = [{key: 'a'}, {key: 'b'}, {key: 'c'}]; wtData = {a: 1, b: 1, c: 1}; wtScroll = {}; wtPanes = ['c']; WPCH = ch; }
"""


class WorkTabs(unittest.TestCase):
    def test_close_tab_drops_its_chooser_only(self):
        out = run(WT_PRE + js_fn("wtClose") + """
reset({k: 'a', t: 'S', i: 0}); wtClose('a'); const own = WPCH;
reset({k: 'b', t: 'S', i: 0}); wtClose('a'); const other = WPCH;
console.log(JSON.stringify({own: own, other: other}));""")
        self.assertIsNone(out["own"])
        self.assertEqual(out["other"], {"k": "b", "t": "S", "i": 0})


if __name__ == "__main__":
    unittest.main()
