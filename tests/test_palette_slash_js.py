"""R4: `/` outside a text field opens the search palette like ⌘K; inside a field, under IME or behind a modal it does nothing (98-a11y keydown)."""
import json
import shutil
import subprocess
import unittest

from tests._load import js_all, js_fn
from tests._node import node_e


def keydown(marker):
    """The `document.addEventListener('keydown', ...)` block that contains `marker`."""
    s = js_all()
    at = s.index(marker)
    i = s.rindex("document.addEventListener('keydown'", 0, at)
    return s[i:s.index("\n});", at) + 4]


STUB = r"""
const LOG = [], H = [];
let ISPOP = false, ISWP = false, ISBP = false, wkOn = false, cpOn = false, SDRW_OPEN = false;
const OPEN = {};
const tourIsOpen = () => false;
const popIsOpen = id => !!OPEN[id];
const kbHelpOpen = () => { LOG.push('help'); }, kbHelpClose = () => { OPEN.kbhelp = false; LOG.push('help-close'); };
const setMainView = v => LOG.push('mv:' + v);
const cpOpen = () => { cpOn = true; LOG.push('palette'); };
const CFGM = { hidden: true };
const document = { addEventListener: (t, f) => H.push(f),
  getElementById: id => id === 'cfgm' ? CFGM : null, querySelectorAll: () => [] };
function fire(o){ const e = Object.assign({ key: '/', code: 'Slash', keyCode: 191, target: { tagName: 'BODY' }, defaultPrevented: false,
  preventDefault(){ this.defaultPrevented = true; } }, o); H.forEach(f => f(e)); return e; }
function reset(){ LOG.length = 0; cpOn = false; ISPOP = false; CFGM.hidden = true; OPEN.kbhelp = false; }
"""

CASES = r"""
const R = {};
const CASES = {
  body: [{}, null],
  input: [{target: {tagName: 'INPUT'}}, null],
  textarea: [{target: {tagName: 'TEXTAREA'}}, null],
  select: [{target: {tagName: 'SELECT'}}, null],
  editable: [{target: {tagName: 'DIV', isContentEditable: true}}, null],
  composing: [{isComposing: true}, null],
  ime229: [{keyCode: 229}, null],
  hangul: [{key: 'ㅗ', code: 'Slash'}, null],
  meta: [{metaKey: true}, null],
  ctrl: [{ctrlKey: true}, null],
  cfgm: [{}, () => { CFGM.hidden = false; }],
  popup: [{}, () => { ISPOP = true; }],
  already: [{}, () => { cpOn = true; }],
  help: [{}, () => { OPEN.kbhelp = true; }],
};
for(const [n, [o, pre]] of Object.entries(CASES)){
  reset(); if(pre) pre();
  const e = fire(o);
  R[n] = {log: LOG.slice(), prevented: e.defaultPrevented};
}
process.stdout.write(JSON.stringify(R));
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class PaletteSlashR4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = (STUB + "\n" + js_fn("kbKey") + "\n" + js_fn("kbTyping") + "\n" + js_fn("kbHelpYield") + "\n"
              + keydown("if(/^[1-9]$/.test(k)){") + "\n" + CASES)
        r = subprocess.run(node_e(js), capture_output=True, text=True, timeout=20, encoding="utf-8")
        if r.returncode != 0:
            raise AssertionError(r.stderr)
        cls.R = json.loads(r.stdout)

    def test_r4_body_opens_palette(self):
        self.assertEqual(self.R["body"], {"log": ["palette"], "prevented": True})

    def test_r4_hangul_jamo_slash_key_opens(self):
        # Korean IME on but not composing: the physical Slash key still opens it (kbKey falls back to e.code).
        self.assertEqual(self.R["hangul"]["log"], ["palette"])

    def test_r4_text_fields_type_normally(self):
        for n in ("input", "textarea", "select", "editable"):
            self.assertEqual(self.R[n], {"log": [], "prevented": False}, n)

    def test_r4_ime_composition_ignored(self):
        for n in ("composing", "ime229"):
            self.assertEqual(self.R[n], {"log": [], "prevented": False}, n)

    def test_r4_modifiers_ignored(self):
        for n in ("meta", "ctrl"):
            self.assertEqual(self.R[n]["log"], [], n)

    def test_r4_not_over_settings_or_popup(self):
        for n in ("cfgm", "popup"):
            self.assertEqual(self.R[n], {"log": [], "prevented": False}, n)

    def test_r4_already_open_does_nothing(self):
        self.assertEqual(self.R["already"], {"log": [], "prevented": False})

    def test_r4_closes_help_first(self):
        self.assertEqual(self.R["help"]["log"], ["help-close", "palette"])


if __name__ == "__main__":
    unittest.main()
