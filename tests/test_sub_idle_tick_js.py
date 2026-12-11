"""subIdle (web/js/40b): «quiet Nm» ticks from the absolute `idleAt`, not the `idle` frozen at the last re-parse. Now passed in."""
import json
import shutil
import subprocess
import unittest

from tests._load import js_fn
from tests._node import node_e

FNS = ("U", "ago", "subIdle")
NOW = 1000000


def run(body):
    src = "const LANG = 'en';\n" + "\n".join(js_fn(f) for f in FNS) + "\nprocess.stdout.write(JSON.stringify(" + body + "));"
    r = subprocess.run(node_e(src), capture_output=True, text=True, timeout=20, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class SubIdleTick(unittest.TestCase):
    def test_idle_at_wins_over_frozen_idle(self):
        out = run("['quiet ' + ago(subIdle({idle: 60, idleAt: %d}, %d)), subIdle({idle: 60, idleAt: %d}, %d)]"
                  % (NOW - 130, NOW, NOW + 5, NOW))
        self.assertEqual(out, ["quiet 2m", 0])   # clock skew never goes negative

    def test_fallbacks(self):
        out = run("[subIdle({idle: 60}, %d), subIdle({}, %d), subIdle(null, %d), subIdle('Explore: x', %d)]"
                  % (NOW, NOW, NOW, NOW))
        self.assertEqual(out, [60, -1, -1, -1])   # no idle = unknown, never 0


if __name__ == "__main__":
    unittest.main()
