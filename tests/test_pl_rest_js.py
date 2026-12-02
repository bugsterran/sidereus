"""Resting runs (48b plGapSec/plPrLv/plLiveHead, 48n visitCollect): idle gaps leave the run time (R1), «Resting» only with rest (R3).
Pure functions under node with a fixed clock; no live files."""
import json
import re
import shutil
import unittest

from tests._load import js_all
from tests.test_pipeline_run import ESC, MODEL, N, ST4, _js

H = 3600
DONE = lambda a, b: {"o": "done", "n": 1, "t0": a, "t1": b, "from": {}}
# _js renders LANG ko: labels are the I18N.ko entries (06-i18n-v.js).
RUNNING, RESTING, LAST = "실행 중", "쉬는 중", "최근 실행"
TIP = "6시간 넘게 활동이 없습니다"
GP = [[N - 10 * H, N - 2 * H]]   # 8 h idle between the first and the second stage
# 48n VISIT_* lines lifted from the source as globals (visitCollect reads them at call time)
VISIT_CONSTS = " ".join(m.group(0).replace("const ", "globalThis.", 1) for m in re.finditer(r"^const VISIT_(?:KEEP_S|PAST_MAX|RUNS_MAX) = [^;]*;", js_all(), re.M))


def head(pr):
    stub = ("%s Date.now = () => %d; Object.assign(globalThis, {sid8: s => s, ago: s => s + 's', hhmm: t => 'H' + t});"
            % (ESC, N * 1000))
    return _js("(() => { %s const lv = plPrLv('s1', %s, %s, Date.now()); return [lv.run.idle || 0, plLiveHead(lv, lv.lt)]; })()"
               % (stub, json.dumps(pr), json.dumps(ST4)), "plGapSec", "plLiveHead", "plRunNav", "plRunPick", *MODEL)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class PlRest(unittest.TestCase):
    def test_gap_overlap_tolerates_bad_input(self):
        r = _js("[plGapSec([[0, 10], [20, 30]], 5, 25), plGapSec(null, 0, 9), plGapSec([['a', 3], [1], 7, [4, 2]], 0, 9), plGapSec([[0, 10]], 20, 30)]", "plGapSec")
        self.assertEqual(r, [10, 0, 0, 0])

    def test_r1_ended_run_time_excludes_gap(self):
        pr = {"name": "p", "t0": N - 11 * H, "t1": N - H, "end": N - H, "gp": GP,
              "stages": {"설계": DONE(N - 11 * H, N - 10 * H), "구현": DONE(N - 2 * H, N - H)}}
        idle, h = head(pr)
        self.assertEqual(idle, 8 * H)
        self.assertIn(" · %ds<" % (2 * H), h)                   # 10 h span - 8 h idle

    def test_r1_r4_continued_running_run_excludes_gap(self):
        pr = {"name": "p", "t0": N - 11 * H, "t1": N - 60, "end": 0, "gp": GP,
              "stages": {"설계": DONE(N - 11 * H, N - 10 * H), "구현": {"o": "run", "n": 1, "t0": N - 2 * H, "t1": N - 60, "from": {}}}}
        idle, h = head(pr)
        self.assertEqual(idle, 8 * H)
        self.assertIn(" · %ds<" % (3 * H), h)                   # 11 h span - 8 h idle
        self.assertIn(RUNNING, h)
        self.assertNotIn(RESTING, h)

    def test_no_gp_keeps_full_span(self):
        pr = {"name": "p", "t0": N - 3 * H, "t1": N - H, "end": N - H, "stages": {"설계": DONE(N - 3 * H, N - H)}}
        idle, h = head(pr)
        self.assertEqual(idle, 0)
        self.assertIn(" · %ds<" % (2 * H), h)

    def test_r3_resting_only_when_rest_set(self):
        # end stamped like pl_runs does for any idle run; rest alone marks it resting
        base = {"name": "p", "t0": N - 9 * H, "t1": N - 7 * H, "end": N - 7 * H, "stages": {"설계": DONE(N - 9 * H, N - 7 * H)}}
        _, rest = head(dict(base, rest=True))
        _, plain = head(base)
        self.assertIn(RESTING, rest)
        self.assertIn(TIP, rest)
        self.assertIn(" rest\"", rest)
        self.assertNotIn(RESTING, plain)
        self.assertIn(LAST, plain)

    def test_r3_ended_run_never_resting(self):
        pr = {"name": "p", "t0": N - 9 * H, "t1": N - 7 * H, "end": N - 7 * H, "stages": {"설계": DONE(N - 9 * H, N - 7 * H)}}
        _, h = head(pr)
        self.assertNotIn(RESTING, h)                            # no rest flag (server: hook run ended or stopped)
        _, fin = head(dict(pr, rest=True, stages={t["title"]: DONE(N - 9 * H, N - 7 * H) for t in ST4}))
        self.assertNotIn(RESTING, fin)                          # every stage done: «Done», not «Resting»

    def test_r3_visit_strip_keeps_resting_run_open(self):
        # 48n: the idle-stamped end of a resting head row is not a «finished run» item; the same row without rest is
        def runs(rest):
            row = {"name": "p", "proj": "/w", "sid": "s1", "rid": 100, "cur": "a", "t0": 100, "t1": 200, "end": 200, "stop": 0,
                   "stages": {"a": {"o": "done", "n": 1, "t0": 100, "t1": 200}}}
            if rest:
                row["rest"] = True
            sess = [{"sid": "s1", "cwd": "/w", "plrun": [row]}]
            return _js("(() => { %s return visitCollect(%s, null, 50, 300, null, 300).runs.length; })()" % (VISIT_CONSTS, json.dumps(sess)),
                       "visitCollect", "visitVerdict")
        self.assertEqual([runs(True), runs(False)], [0, 1])


if __name__ == "__main__":
    unittest.main()
