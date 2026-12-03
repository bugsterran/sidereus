"""A quota window with no window and no usage (pct 0, resets_at null) reads unknown in the status bar, the bar layer and the
Quota details modal alike (qWinUnknown, 55a); the 7d measured sum falls back to top-level `wk.used_local` (burn.py) in the
burn-down head, the layer estimate and the modal amount, like the bar."""
import json
import os
import shutil
import subprocess
import unittest

from tests import test_burn_js, test_quota_noacct_js, test_sbar_layer, test_sbar_pct
from tests._load import js_fn
from tests._node import node_e
from tests.test_saver_quota_js import i18n, jconst

UNK = "{five_hour: {pct: 0, resets_at: null}, seven_day: {pct: 0, resets_at: null}}"
# History estimates that would claim the whole limit is left if they leaked into an unknown window.
EST = "{h5_left: 8e7, h5_n: 9, wk_left: 9e8, wk_used: 0}"


def node(src):
    r = subprocess.run(node_e(src), capture_output=True, text=True, timeout=20, env=dict(os.environ, TZ="UTC"), encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class QuotaUnknownWin(unittest.TestCase):
    def test_bar_reads_unknown(self):
        h = node(test_sbar_pct.STUBS + i18n() + "\nLANG = 'en';\n" + jconst("esc") + "\n"
                 + "\n".join(js_fn(f) for f in ("fmtPct", "buildSbar", "burnEst", "burnEstTip", "burnWkEst", "estLeftTxt")) + """
let QLAST = {q: %s};
let BURN = {ok: true, at: 0, cur: {now_pct: 0, used_local: null}, proj: {pct: null}, est: %s};
buildSbar();
process.stdout.write(JSON.stringify(OUT));
""" % (UNK, EST))
        self.assertEqual(h.count("left</small> <b>?</b>"), 2)
        self.assertIn("official usage ?", h)
        self.assertNotIn("100%", h)
        self.assertNotIn("0%", h)
        self.assertNotIn("≈", h)          # no history estimate on an unknown window

    def test_bar_null_pct_keeps_estimate(self):
        # A plain null pct with a window (not qWinUnknown) keeps the «7d unmeasured: Used ≈ · left ≈» path.
        h = node(test_sbar_pct.STUBS + i18n() + "\nLANG = 'en';\n" + jconst("esc") + "\n"
                 + "\n".join(js_fn(f) for f in ("fmtPct", "buildSbar", "burnEst", "burnEstTip", "burnWkEst", "estLeftTxt")) + """
const at = new Date(Date.parse('2030-01-01T00:00:00Z') + 3e8).toISOString();
let QLAST = {q: {seven_day: {pct: null, resets_at: at}}};
let BURN = {ok: true, at: 0, cur: {now_pct: 0, used_local: null}, proj: {pct: null}, est: {wk_left: 9e8, wk_used: 3e8}};
buildSbar();
process.stdout.write(JSON.stringify(OUT));
""")
        self.assertIn("left ≈</small> <b>900M</b>", h)
        self.assertIn("used ≈</small> <b>300M</b>", h)
        self.assertNotIn("<b>?</b>", h)

    def test_layer_reads_unknown(self):
        out = node(test_sbar_layer.STUBS + i18n() + "\nLANG = 'en';\n" + jconst("esc") + "\n"
                   + "\n".join(js_fn(f) for f in test_sbar_layer.FNS) + """
QLAST = {q: %s};
ACCTS = [{label: 'me', primary: true}];
BURN = {ok: true, cur: {}, est: %s};
const rows = sblAccRows(QLAST.q, acctList(), '');
process.stdout.write(JSON.stringify({r: [rows[0].l5, rows[0].l7, rows[0].u5, rows[0].u7], h: sblHtml(0)}));
""" % (UNK, EST))
        self.assertEqual(out["r"], ["—", "—", None, None])
        self.assertNotIn("100%", out["h"])
        self.assertNotIn("≈", out["h"])

    def test_modal_reads_unknown(self):
        h = test_quota_noacct_js._run("LANG = 'en';\nbuildQuota({}, Object.assign(%s, {age: 0}));\nprocess.stdout.write(JSON.stringify(OUT));" % UNK,
                                      test_quota_noacct_js.QuotaNoAcct.FNS)
        self.assertEqual(h.count("unknown"), 2)
        self.assertNotIn("0%", h)

    def test_wk_used_local_fallback(self):
        # Body without cur.wk_used_local: burnHead shows the measured 7d sum from top-level wk.used_local.
        r = test_burn_js.run("""
LANG = 'en';
R.head = burnHead({wk: {now_pct: 30, left: 7200, used_local: 5e6}}, 0);
R.want = 'used ' + fmtTok(5e6);
""")
        self.assertIn(r["want"], r["head"])
        # Layer 7d estimate: the measured sum blends with history (10M) instead of history alone.
        out = node(test_sbar_layer.STUBS + i18n() + "\nLANG = 'en';\n" + jconst("esc") + "\n"
                   + "\n".join(js_fn(f) for f in test_sbar_layer.FNS) + """
const N = Date.parse('2030-01-01T00:00:00Z'), at = new Date(N + 9e6).toISOString();
QLAST = {q: {five_hour: {pct: 50, resets_at: at}, seven_day: {pct: 50, resets_at: at}}};
ACCTS = [{label: 'me', primary: true}];
BURN = {ok: true, cur: {}, wk: {used_local: 5e7}, est: {wk_left: 1e7, wk_used: 1e6}};
process.stdout.write(JSON.stringify(sblEst(sblAccRows(QLAST.q, acctList(), '')[0], '7d').left));
""")
        self.assertAlmostEqual(out, 1e7 * 5 / 7 + 5e7 * 2 / 7, delta=1)
        # Modal 7d amount: no cur at all, the top-level wk.used_local is still the measured sum.
        h = test_quota_noacct_js._run("""
BURN = {ok: true, cur: null, wk: {used_local: 7e6}};
buildQuota({}, {seven_day: {pct: 20, resets_at: new Date(Date.now() + 864e5).toISOString()}, age: 0});
process.stdout.write(JSON.stringify(OUT));
""", test_quota_noacct_js.QuotaNoAcct.FNS)
        self.assertIn("7000000T", h)


if __name__ == "__main__":
    unittest.main()
