"""Inspector «Delete» (48d plDelSel) and file «Delete» (48 plDelete) never fire together.
Both document click listeners run on every click inside .plw; each must answer only its own attribute.
Listeners are extracted from the source and driven with a fake target; no live files, no network."""
import json
import os
import re
import shutil
import subprocess
import unittest

from tests._load import ROOT
from tests._node import node_e


def _read(name):
    with open(os.path.join(ROOT, "web", "js", name), encoding="utf-8") as f:
        return f.read()


def _listener(src, marker):
    blocks = re.findall(r"^document\.addEventListener\('click', e => \{\n.*?\n\}\);", src, re.M | re.S)
    hit = [b for b in blocks if marker in b]
    assert len(hit) == 1, marker
    return hit[0]


FILE_L = _listener(_read("48-pipeline.js"), "return plDelete(false)")
STAGE_L = _listener(_read("48d-pipeline-cv-input.js"), "return plDelSel(E)")

STUBS = """
const H = [], CALLS = [];
const document = { addEventListener(t, f){ if(t === 'click') H.push(f); } };
let RO = false;
const PLS = { data: {}, proj: '/p', diff: null, del: null, msg: '' };
function plDelete(w){ CALLS.push('plDelete'); } function plDelSel(E){ CALLS.push('plDelSel'); }
function plCurEnt(){ return { sel: { k: 'n', id: 'a' }, first: true }; } function plRO(){ return RO; }
function plPaint(){} function plTouch(){} function plWatchOn(){ return false; } function plSave(){ CALLS.push('plSave'); }
function plApplySet(){} function plRemove(){} function plBrOpen(){} function plResetEnt(){} function plCur(){ return null; }
function tgt(keys){
  const has = new Set(keys);
  const t = { dataset: {}, closest(sel){
    return sel.split(',').some(one => (one.match(/\\.[\\w-]+|\\[[^\\]]+\\]/g) || []).every(k => has.has(k.replace(/^\\.|^\\[|\\]$/g, '')))) ? t : null;
  } };
  return t;
}
function click(keys){ CALLS.length = 0; const e = { target: tgt(keys), preventDefault(){} }; H.forEach(f => f(e)); return CALLS.slice(); }
"""


def _run(body):
    r = subprocess.run(node_e(STUBS + FILE_L + "\n" + STAGE_L + "\n" + body),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    if r.returncode != 0:
        raise AssertionError(r.stderr.decode())
    return json.loads(r.stdout)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class StageDelete(unittest.TestCase):
    def test_each_delete_reaches_only_its_handler(self):
        r = _run("const a = click(['plw', 'data-plsdel']), b = click(['plw', 'data-pldel']);"
                 "RO = true; const c = click(['plw', 'data-plsdel']);"
                 "console.log(JSON.stringify([a, b, c]));")
        self.assertEqual(r[0], ["plDelSel"])      # inspector Delete: draft only, no file preview
        self.assertEqual(r[1], ["plDelete"])      # file Delete: the selected stage stays
        self.assertEqual(r[2], [])                # borrowed (read-only) view: inspector Delete is inert

    def test_canvas_buttons_use_stage_attribute(self):
        cv = _read("48d-pipeline-canvas.js")
        self.assertEqual(cv.count("data-plsdel>"), 3)    # stage · loop-back · flow inspectors
        self.assertNotRegex(cv, r"<button[^>]*\bdata-pldel\b")


if __name__ == "__main__":
    unittest.main()
