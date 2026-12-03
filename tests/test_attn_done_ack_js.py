"""web/js/17-attention.js: a click on a row showing «Done · waiting for input» hides that done episode under its own
slot (id|done); a new turn end (new since) shows it again. Other list-only kinds (bgdone) still ack nothing, and a badge
row's ack key ignores the done slot. Pure functions under node with stubs; no live files."""
import json
import re
import subprocess
import unittest

from tests._load import js_all, js_fn
from tests._node import node_e

FNS = ("attnPolOf", "attnWhy", "attnAckLoad", "attnAckSave", "attnRowId", "attnAckKey", "attnAckParse",
       "attnAckHit", "attnDone", "attnDoneAck", "attnSnzLoad", "attnSnzSave", "attnRows")


def run(steps, ack=None):
    """steps: [(rows, click_ids)] -> per step {low, shown, keys, quiet, acked, ack}; clicks run after attnRows."""
    src = js_all()
    consts = "\n".join(re.search(r"^const " + n + r"\b.*?;$", src, re.M | re.S).group(0)
                       for n in ("ATTN_APOL", "ATTN_LIST_ONLY", "ATTN_ACK_TOL"))
    js = ("const LS = {mbAttnAck: %s}; const LANG = 'en'; function T(s){ return s; }\n"
          "function lsJson(k, d){ return k in LS ? JSON.parse(JSON.stringify(LS[k])) : d; }\n"
          "function lsSetJson(k, v){ LS[k] = JSON.parse(JSON.stringify(v)); }\n"
          "const ALARM_TERM_KINDS = new Set(['ask', 'blocked']); function apolOf(k){ return k === 'bgdone' ? 'list' : 'badge'; }\n"
          "let ATTN = null;\n" % json.dumps(ack or {})
          + consts + "\n" + "\n".join(js_fn(n) for n in FNS)
          + "\nconst out = []; for(const [rs, clicks] of %s){ ATTN = {rows: rs}; const a = attnRows();"
            " const acked = clicks.map(id => attnDoneAck(rs.find(r => attnRowId(r) === id)));"
            " out.push({low: a.low.map(x => x.id), shown: a.shown.map(x => x.id), keys: a.shown.map(x => x.key),"
            " quiet: a.quiet, acked, ack: JSON.parse(JSON.stringify(LS.mbAttnAck))}); }"
            " console.log(JSON.stringify(out));" % json.dumps(steps))
    r = subprocess.run(node_e(js), capture_output=True, text=True, timeout=20, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


def row(sid, *sigs):
    return {"sid": sid, "cwd": "/w/p", "sigs": [dict(k=k, pts=p, since=t) for k, p, t in sigs]}


class DoneAck(unittest.TestCase):
    def test_click_hides_done_low_row_within_tolerance(self):   # (a)
        steps = [([row("s1", ("done", 20, 1000))], ["s1"])] + [([row("s1", ("done", 20, t))], []) for t in (999, 1001, 1002)]
        out = run(steps)
        self.assertEqual((out[0]["low"], out[0]["quiet"], out[0]["acked"]), (["s1"], 1, [True]))
        self.assertEqual(out[0]["ack"], {"s1|done": {"s": "done", "t": 1000}})
        for o in out[1:]:
            self.assertEqual((o["low"], o["shown"], o["quiet"]), ([], [], 0))
            self.assertEqual(o["ack"], {"s1|done": {"s": "done", "t": 1000}})   # prune keeps a hit slot

    def test_new_since_shows_again(self):   # (b)
        out = run([([row("s1", ("done", 20, 1600))], [])], {"s1|done": {"s": "done", "t": 1000}})[0]
        self.assertEqual((out["low"], out["quiet"]), (["s1"], 1))

    def test_bgdone_only_low_row_acks_nothing(self):   # (c)
        out = run([([row("s1", ("bgdone", 15, 1000))], ["s1"]), ([row("s1", ("bgdone", 15, 1000))], [])])
        self.assertEqual(out[0]["acked"], [False])
        self.assertEqual([o["low"] for o in out], [["s1"], ["s1"]])
        self.assertEqual(out[-1]["ack"], {})

    def test_done_plus_bgdone_keeps_bgdone_listed(self):
        out = run([([row("s1", ("done", 20, 1000), ("bgdone", 15, 1100))], ["s1"]),
                   ([row("s1", ("done", 20, 1000), ("bgdone", 15, 1100))], [])])
        self.assertEqual([o["low"] for o in out], [["s1"], ["s1"]])
        self.assertEqual(out[-1]["ack"], {"s1|done": {"s": "done", "t": 1000}})

    def test_badge_row_key_unchanged(self):   # (d)
        sigs = [("ask", 80, 900), ("done", 20, 1000)]
        out = run([([row("s1", *sigs)], ["s1"]), ([row("s1", *sigs)], [])])
        self.assertEqual([o["keys"] for o in out], [["ask|900"], ["ask|900"]])
        self.assertEqual(out[-1]["shown"], ["s1"])   # the done slot never hides an answer-needed row
        self.assertEqual(out[-1]["ack"], {"s1|done": {"s": "done", "t": 1000}})

    def test_badge_ack_and_done_slot_coexist(self):
        sigs = [("ask", 80, 900), ("done", 20, 1000)]
        out = run([([row("s1", *sigs)], [])], {"s1": {"s": "ask", "t": 900}, "s1|done": {"s": "done", "t": 1000}})[0]
        self.assertEqual(out["shown"], [])
        self.assertEqual(out["ack"], {"s1": {"s": "ask", "t": 900}, "s1|done": {"s": "done", "t": 1000}})

    def test_slot_pruned_when_row_gone(self):
        out = run([([row("s2", ("ask", 80, 5))], [])], {"s1|done": {"s": "done", "t": 1000}})[0]
        self.assertEqual(out["ack"], {})


class ClickWiring(unittest.TestCase):
    """Every row path that acknowledges reaches attnDoneAck, including key-less low rows and the terminal button."""
    def test_dismiss_acks_done_before_key_check(self):
        body = re.search(r"const dismiss = \(\) => \{(.*?)\n    \};", js_all(), re.S).group(1)
        self.assertLess(body.index("attnDoneAck("), body.index("if(!key"))

    def test_terminal_button_capture_listener(self):
        src = js_all()
        i = src.index("attnDoneAck(") if "attnDoneAck(" in src else -1
        self.assertGreaterEqual(i, 0)
        # ⚠88d-term.js stops the click in a document capture listener; 17 must register its own one first.
        a = src.find("closest('#attn [data-term]')")
        self.assertGreaterEqual(a, 0)
        self.assertLess(a, src.index("document.addEventListener('click', e => {\n  const b = e.target && e.target.closest && e.target.closest('[data-term]')"))


if __name__ == "__main__":
    unittest.main()
