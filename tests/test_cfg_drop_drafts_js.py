"""Unconfirmed Settings drafts that were left behind: «Connect» previews stack one per CLI (90f hcDropPrev, called by
hcAct('go')) and survive a Settings close, as did the «Per account» mode and typed values (90b mpAcctDrop).
cfgDropDrafts (90-settings) drops them; outcomes (done/err) stay. Node with stubs; no live files."""
import json
import shutil
import subprocess
import unittest

from tests._load import js_fn
from tests._node import node_e


def run(code):
    r = subprocess.run(node_e(code), capture_output=True, text=True, timeout=20, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ConnectOnePreview(unittest.TestCase):
    def test_second_connect_drops_first_preview(self):
        out = run(r"""
const HCS = {gemini: {st: 'done', msg: 'ok'}, pi: {st: 'err', msg: 'x'}};
const T = s => s, hcErr = e => String(e), lsSet = () => {}, hcPaint = () => {}, hcLoad = () => {};
const postJSON = async (u, b) => ({ok: true, diff: '+' + b.plat, base: 'b-' + b.plat});
""" + js_fn("hcDropPrev") + "\n" + js_fn("hcAct") + r"""
(async () => {
  await hcAct('go', 'cursor');
  const one = Object.keys(HCS).sort();
  await hcAct('go', 'codex');
  process.stdout.write(JSON.stringify({one, two: HCS}));
})();""")
        self.assertEqual(out["one"], ["cursor", "gemini", "pi"])
        self.assertNotIn("cursor", out["two"])
        self.assertEqual(out["two"]["codex"], {"st": "prev", "diff": "+codex", "base": "b-codex"})
        self.assertEqual(out["two"]["gemini"]["st"], "done")
        self.assertEqual(out["two"]["pi"]["st"], "err")


@unittest.skipUnless(shutil.which("node"), "node not installed")
class CfgDropDraftsAll(unittest.TestCase):
    def test_drops_previews_and_account_drafts_keeps_outcomes(self):
        out = run(r"""
let MPF_PEND = null, MW_PEND = null, MPERR = {}, MPACON = true, MPACD = {'/a/settings.json': {auto: true, win: '9'}};
const MPDRAFT = {};
const HCS = {cursor: {st: 'prev', diff: '+x', base: 'b'}, codex: {st: 'done', msg: 'ok'}, pi: {st: 'err', msg: 'x'}, gemini: {st: 'busy'}};
""" + js_fn("hcDropPrev") + "\n" + js_fn("mpAcctDrop") + "\n" + js_fn("cfgDropDrafts") + r"""
cfgDropDrafts();
process.stdout.write(JSON.stringify({hcs: Object.keys(HCS).sort(), on: MPACON, acd: MPACD}));""")
        self.assertEqual(out["hcs"], ["codex", "gemini", "pi"])
        self.assertIsNone(out["on"])
        self.assertEqual(out["acd"], {})


if __name__ == "__main__":
    unittest.main()
