"""«Session tools» Agents roster (web/js/47q-mcpconn-agents.js · web/css/41f-mcpconn-agents.css): R3 groups by scope
(project · user · plugin · seen), used first by count, row = bot icon · name · plugin · mono count · time ago.
Pure functions under node, stubs only; Rule 1 checked with a SECRET field that must never reach the HTML."""
import json
import os
import re
import shutil
import subprocess
import unittest

from tests._load import ROOT
from tests._node import node_e
from tests.test_mcpconn_js import _FS, _PRE, _read

_MINE = os.path.join(ROOT, "web", "js", "47q-mcpconn-agents.js")
_CSS = os.path.join(ROOT, "web", "css", "41f-mcpconn-agents.css")
_I18N = os.path.join(ROOT, "web", "js", "06-i18n-zzxc-mcpc-agents.js")
# Until the icon module (47n) is in the shared file list, the roster runs against a stub that names the icon it drew.
_FILES = list(_FS) + ([] if _MINE in _FS else [_MINE])
_ICON = ("if(typeof mcpcIcon !== 'function'){ globalThis.mcpcIcon = (n, c) => n ? '<svg class=\"mcpci\" data-i=\"' + n + '\"></svg>' : ''; }\n")


def _ag(name, scope, n, last=0, plug="", **kw):
    return dict({"name": name, "scope": scope, "plug": plug, "path": "~/x/SECRET-PATH.md", "n": n, "last": last,
                 "body": "SECRET-BODY"}, **kw)


_ITEMS = [_ag("zeta", "user", 0), _ag("alpha", "user", 3, 9900), _ag("beta", "user", 3, 9000), _ag("gamma", "user", 7, 9990),
          _ag("idle", "user", 0), _ag("tools:lint", "plugin", 2, 9500, plug="tools"), _ag("Explore", "seen", 4, 9800),
          _ag("reviewer", "project", 1, 9990), _ag("odd", "system", 0)]


def _js(body, pre=""):
    src = _PRE + pre
    for p in _FILES:
        src += _read(p) + "\n"
    r = subprocess.run(node_e(src + _ICON + body), capture_output=True, text=True, encoding="utf-8", timeout=30)
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


def _roster(items=_ITEMS, nc=False, sel="", filt="", lang="ko"):
    return _js("LANG = '%s'; MCPC.sel = %s; MCPC.filt = %s;"
               " console.log(JSON.stringify({h: mcpcAgentRoster('agent', %s, {now: 10000, nc: %s, plat: 'cc'}), bot: mcpcIcon('bot'),"
               " user: mcpcIcon('user'), folder: mcpcIcon('folder')}))"
               % (lang, json.dumps(sel), json.dumps(filt or None), json.dumps(items), "true" if nc else "false"))


def _rows(h):
    return re.findall(r'<button type="button" class="mcpcagr ([^"]*)" data-mcpcn="([^"]*)" aria-pressed="(\w+)"', h)


def _group(h, scope):
    m = re.search(r'<section class="mcpcag s-%s".*?</section>' % scope, h)
    return m.group(0) if m else ""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class McpConnAgentsJs(unittest.TestCase):
    def test_node_check(self):
        for p in (_MINE, _I18N):
            subprocess.run(["node", "--check", p], check=True)

    def test_R3_groups_in_scope_order_unknown_scope_kept(self):
        h = _roster()["h"]
        self.assertTrue(h.startswith('<div class="mcpcv k-agent" role="group" aria-label="에이전트">'))
        self.assertEqual(re.findall(r'<section class="mcpcag s-([\w-]+)"', h), ["project", "user", "plugin", "seen", "system"])
        self.assertEqual(len(_rows(h)), len(_ITEMS))                              # every item drawn once, none dropped
        self.assertIn('aria-label="사용자 · 5"', h)

    def test_R3_used_first_by_count_ties_by_name_then_server_order(self):
        h = _group(_roster()["h"], "user")
        self.assertEqual([n for _, n, _ in _rows(h)], ["gamma", "alpha", "beta", "zeta", "idle"])

    def test_R3_counts_false_keeps_server_order_no_digits_not_dimmed(self):
        out = _roster(nc=True, filt="used")
        h = _group(out["h"], "user")
        self.assertEqual([n for _, n, _ in _rows(h)], ["zeta", "alpha", "beta", "gamma", "idle"])
        for cls, _, _ in _rows(out["h"]):
            self.assertEqual(cls.split()[0], "st-unknown")
            self.assertNotIn("dim", cls.split())                                  # unknown is never dimmed by a used filter
        self.assertEqual(re.findall(r'class=mcpcagc>([^<]*)</span>', out["h"]), ["—"] * len(_ITEMS))   # unknown is «—», never 0
        self.assertNotIn("<em>", out["h"])

    def test_R3_missing_n_is_unknown_real_zero_is_zero(self):
        h = _roster(items=[_ag("a", "user", None), _ag("b", "user", 0)])["h"]
        self.assertEqual([c.split()[0] for c, _, _ in _rows(h)], ["st-unknown", "st-unused"])
        self.assertEqual(re.findall(r'class=mcpcagc>([^<]*)</span>', h), ["—", "0"])      # one cell; unused is a bare 0
        self.assertNotIn("안 씀", re.sub(r' title="[^"]*"', "", h))                 # dimming says «not used»; only the title has it

    def test_R3_row_parts_icon_name_plugin_count_ago(self):
        out = _roster()
        h, p = out["h"], _group(out["h"], "plugin")
        self.assertIn('<span class=mcpcagi>' + out["bot"] + '</span>', h)
        self.assertIn('<span class=mcpcagn><b>lint</b><span>tools</span></span>', p)   # plugin prefix dropped, plugin suffix
        self.assertIn('title="tools:lint — 플러그인 · tools · ', p)                    # full name stays in the title
        self.assertRegex(p, r'<span class=mcpcagc>2 · [^<]*전</span></button>')       # one line: count · time ago
        self.assertIn(out["user"] + '<span>사용자</span><b>5</b><em>3개 씀</em>', _group(h, "user"))
        self.assertIn(out["folder"] + '<span>프로젝트</span><b>1</b>', _group(h, "project"))
        self.assertIn('<span>기록에만 있음</span>', _group(h, "seen"))
        self.assertNotIn("<em>", _group(h, "system"))                              # nothing used there = no «0 used»

    def test_R3_english_source(self):
        h = _roster(lang="en")["h"]
        self.assertIn('aria-label="Agents"', h)
        self.assertIn("<em>3 used</em>", _group(h, "user"))

    def test_R5_unused_dimmed_by_filter_and_selection(self):
        rows = {n: (c.split(), a) for c, n, a in _rows(_roster(filt="used", sel="alpha")["h"])}
        self.assertIn("dim", rows["zeta"][0])
        self.assertIn("st-unused", rows["zeta"][0])
        self.assertNotIn("dim", rows["gamma"][0])
        self.assertEqual(rows["alpha"], (["st-used", "sel"], "true"))   # last 100 s ago, no run: not Live (R1)
        self.assertEqual(rows["beta"][1], "false")

    def test_R5_button_contract_no_drag_no_positions(self):
        h = _roster()["h"]
        self.assertNotIn("draggable", h)
        self.assertNotIn("style=", h)
        self.assertEqual(h.count("<button "), len(_ITEMS))

    def test_rule1_escaped_and_no_secret(self):
        h = _roster(items=[_ag('<img src=x onerror=1>', "plugin", 2, 9000, plug='<b>p"'), _ag("ok", "<i>sc", 0)])["h"]
        self.assertNotIn("<img", h)
        self.assertNotIn("<b>p", h)
        self.assertNotIn("<i>sc", h)
        self.assertIn('data-mcpcn="&lt;img src=x onerror=1&gt;"', h)
        self.assertIn("&lt;b&gt;p&quot;", h)
        self.assertNotIn("SECRET", h)                                              # no path, no file text

    def test_bad_input_draws_empty_root(self):
        out = _js("console.log(JSON.stringify([mcpcAgentRoster('agent', null, null), mcpcAgentRoster('agent', [null, {name: ''}, {name: 3}], {})]))")
        self.assertEqual(out, ['<div class="mcpcv k-agent" role="group" aria-label="에이전트"></div>'] * 2)

    def test_css_scoped_sizes_and_columns(self):
        css = re.sub(r"/\*.*?\*/", "", _read(_CSS), flags=re.S)
        sels = re.findall(r"([^{}]+)\{[^{}]*\}", css)
        self.assertTrue(sels)
        for s in sels:
            for part in s.split(","):
                self.assertTrue(part.strip().startswith("html[data-ui=next] "), part)
        for px in re.findall(r"font-size:([\d.]+)px", css):
            self.assertGreaterEqual(float(px), 12)
        self.assertIn("grid-template-columns:repeat(auto-fit,minmax(280px,1fr))", css)
        row = re.search(r"\.mcpcagr\{([^}]*)\}", css).group(1)                   # single-line row <= 36px
        self.assertLessEqual(int(re.search(r"(?:^|;)\s*height:(\d+)px", row).group(1)), 36)
        self.assertNotIn("flex-direction:column", re.search(r"\.mcpcagn\{([^}]*)\}", css).group(1))
        self.assertNotIn("flex-direction:column", re.search(r"\.mcpcagc\{([^}]*)\}", css).group(1))
        self.assertNotRegex(css, r"#[0-9a-fA-F]{3,8}\b")                            # colours come from --nx-* roles

    def test_R1_live_mark_only_while_running(self):
        # run >= 1 (server: an agent of this type is running now) is Live; a fresh `last` alone is not.
        items = [_ag("running", "user", 2, 5000, run=1), _ag("fresh", "user", 5, 9990), _ag("idle", "user", 0, 9990)]
        h = _roster(items, lang="en")["h"]
        self.assertEqual({n: "live" in c.split() for c, n, _ in _rows(h)}, {"running": True, "fresh": False, "idle": False})
        self.assertEqual(h.count('class="mcpchst live"'), 1)
        # mark sits before the count cell, title says what Live means; the count cell itself is unchanged
        self.assertRegex(h, r'data-mcpcn="running"[^>]*>.*?</span><span class="mcpchst live" title="Live — running now">Live</span>'
                            r'<span class=mcpcagc>2 · [^<]*</span></button>')

    def test_R1_act_alone_is_not_live(self):
        # A recent subagent-log write (act) without run is a finished agent, not a running one.
        h = _roster([_ag("resumed", "user", 1, 5000, act=9990)], lang="en")["h"]
        self.assertNotIn("mcpchst", h)
        self.assertEqual([c.split() for c, _, _ in _rows(h)][0].count("live"), 0)

    def test_R4_no_live_mark_when_counts_off_or_n_unknown(self):
        h = _roster([_ag("fresh", "user", 2, 9990, run=1)], nc=True)["h"]
        self.assertNotIn("mcpchst", h)
        self.assertNotIn(" live", h)
        h = _roster([_ag("odd", "user", None, 9990, run=1)], lang="en")["h"]
        self.assertNotIn("mcpchst", h)
        self.assertNotIn(" live", h)

    def test_R1_live_title_ko_and_one_line_row(self):
        h = _roster([_ag("running", "user", 2, 9990, run=2)], lang="ko")["h"]
        self.assertIn('<span class="mcpchst live" title="실시간 — 실행 중">실시간</span>', h)
        self.assertNotIn("15", _read(_I18N))                                       # the old 15-min key is gone
        css = re.sub(r"/\*.*?\*/", "", _read(_CSS), flags=re.S)
        self.assertIn(".mcpcagr.live{grid-template-columns:22px minmax(0,1fr) auto auto}", css)   # own column, still one line

    def test_i18n_key_has_ctx_suffix(self):
        self.assertIn("'{n} used|agent': ", _read(_I18N))


if __name__ == "__main__":
    unittest.main()
