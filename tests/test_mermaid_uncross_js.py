"""81g work caps instead of clock caps (same routes on every run and machine): mmdUncross counts mmdCross calls and never
passes MMD_UNCROSS, mmdRouteAll counts relRoute heap pops and routes no edge once MMD_BUDGET is reached, and the
bounding-box prefilter in mmdCross counts exactly what the plain segment test counts. Real 81e/81f/81g0/81g renderer."""
import json
import os
import re
import shutil
import subprocess
import unittest

from tests._load import js_fn
from tests._node import node_e
from tests.test_structure_mermaid_js import PRE, FNS, ROUTER, ARCH

SRC81G = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "js", "81g-structure-mermaid-route.js"),
              encoding="utf-8").read()
BUDGET, CAP = map(int, re.search(r"^const MMD_BUDGET = (\d+), MMD_UNCROSS = (\d+);", SRC81G, re.M).groups())
# The segment test mmdCross replaced (the closure X inside the old mmdUncross), kept verbatim as the reference.
REF = ("const refCr = (a, b, c) => Math.sign((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x));"
       "const refX = (P, Q) => { let n = 0; for(let i = 0; i + 1 < P.length; i++) for(let j = 0; j + 1 < Q.length; j++)"
       " if(refCr(P[i], P[i + 1], Q[j]) * refCr(P[i], P[i + 1], Q[j + 1]) < 0 && refCr(Q[j], Q[j + 1], P[i]) * refCr(Q[j], Q[j + 1], P[i + 1]) < 0) n++; return n; };")


def run(body):
    js = "\n".join([PRE, "let MMD_BUDGET = %d, MMD_UNCROSS = %d; let ERR = null; function softErr(t, e){ ERR = String(e); }" % (BUDGET, CAP),
                    ROUTER] + [js_fn(f) for f in FNS] + [REF, "const SRC = " + json.dumps(ARCH) + ";", body])
    r = subprocess.run(node_e(js), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    if r.returncode != 0:
        raise AssertionError(r.stderr.decode())
    return json.loads(r.stdout)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class Uncross(unittest.TestCase):
    def test_routes_do_not_depend_on_the_clock(self):
        # Second layout with clocks that jump 1 s per read: the old 600 ms routing and 120 ms clean-up caps stopped at once.
        a, b, none = run("const lay = () => JSON.stringify(mmdLayout(mmdParse(SRC)).edges), a = lay(), D0 = Date.now, P0 = performance.now;"
                         " let k = 0; Date.now = () => D0() + 1000 * ++k; performance.now = () => P0.call(performance) + 1000 * ++k;"
                         " const b = lay(); Date.now = D0; performance.now = P0;"
                         " MMD_UNCROSS = 0; const none = lay(); process.stdout.write(JSON.stringify([a, b, none]));")
        self.assertNotEqual(a, none)   # fixture check: the clean-up moves lines on this diagram
        self.assertEqual(a, b)

    def test_prefilter_counts_like_the_plain_test(self):
        r = run("let sd = 12345; const rnd = () => { sd = (sd * 1103515245 + 12345) % 2147483648; return sd / 2147483648; };"
                # orthogonal polylines on a coarse grid (shared lines, touching ends, collinear runs) and free-angle ones
                " const ortho = () => { const n = 2 + Math.floor(rnd() * 6), p = [{x: Math.floor(rnd() * 12) * 10, y: Math.floor(rnd() * 12) * 10}];"
                "   for(let i = 1; i < n; i++){ const q = Object.assign({}, p[i - 1]), c = i % 2 ? 'x' : 'y'; q[c] = Math.floor(rnd() * 12) * 10; p.push(q); } return p; };"
                " const free = () => { const n = 2 + Math.floor(rnd() * 5), p = []; for(let i = 0; i < n; i++) p.push({x: rnd() * 200, y: rnd() * 200}); return p; };"
                " let pairs = 0, bad = 0, hit = 0, apart = 0;"
                " for(let t = 0; t < 4000; t++){ const P = t % 3 ? ortho() : free(), Q = t % 2 ? ortho() : free(), want = refX(P, Q);"
                "   pairs++; if(mmdCross(P, Q) !== want || mmdCross(Q, P) !== want) bad++; if(want) hit++;"
                "   const bx = (S, c, f) => f(...S.map(v => v[c]));"
                "   if(bx(P, 'x', Math.max) < bx(Q, 'x', Math.min) || bx(Q, 'x', Math.max) < bx(P, 'x', Math.min)"
                "     || bx(P, 'y', Math.max) < bx(Q, 'y', Math.min) || bx(Q, 'y', Math.max) < bx(P, 'y', Math.min)) apart++; }"
                " process.stdout.write(JSON.stringify({pairs, bad, hit, apart}));")
        self.assertEqual(r["bad"], 0, r)
        self.assertGreater(r["hit"], 400, r)     # fixture check: many pairs do cross
        self.assertGreater(r["apart"], 100, r)   # and many take the prefilter path

    def test_cross_calls_never_pass_the_cap(self):
        r = run("const _X = mmdCross; let N = 0; mmdCross = function(P, Q){ N++; return _X(P, Q); };"
                " const calls = cap => { MMD_UNCROSS = cap; N = 0; mmdLayout(mmdParse(SRC)); return N; };"
                " process.stdout.write(JSON.stringify([1e9, 0, 1, 40, 300, 2000, %d].map(c => [c, calls(c)])));" % CAP)
        full = r[0][1]
        self.assertGreater(full, 2000, r)   # fixture check: the small caps below do bind
        for cap, n in r[1:]:
            self.assertLessEqual(n, cap, r)
        self.assertEqual(r[1][1], 0, r)

    def test_routing_stops_at_the_pop_cap(self):
        # Per edge, like the old clock check: an edge starting under the cap finishes its retries, later ones get the elbow.
        r = run("const _G = relGridOf, _R = relRoute; let LG = null, ed = [];"
                " relGridOf = function(){ return LG = _G.apply(null, arguments); };"
                " relRoute = function(G, a, b){ const l = ed[ed.length - 1]; if(!l || l[0] !== a || l[1] !== b) ed.push([a, b, G.pops]); return _R.apply(null, arguments); };"
                " const go = cap => { MMD_BUDGET = cap; ed = []; const L = mmdLayout(mmdParse(SRC)); return [cap, ed.map(x => x[2]), LG.pops, L.edges.length]; };"
                " process.stdout.write(JSON.stringify([1e12, 0, 300, 1500, %d].map(go)));" % BUDGET)
        full, edges = r[0][2], r[0][3]
        self.assertEqual(len(r[0][1]), edges, r[0])          # fixture check: uncapped, every edge is routed
        self.assertLess(full * 10, BUDGET, full)              # the shipped cap leaves this diagram uncut, with room
        self.assertEqual(r[-1][1:], r[0][1:])
        self.assertEqual(r[1][1], [], r[1])                   # cap 0: no search at all
        for cap, starts, pops, _ in r[1:]:
            self.assertTrue(all(s < cap for s in starts), (cap, starts))
        self.assertTrue(0 < len(r[2][1]) < edges and 0 < len(r[3][1]) < edges, r[2:4])   # the small caps do bind


if __name__ == "__main__":
    unittest.main()
