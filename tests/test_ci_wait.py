"""scripts/ci_wait.sh against stub `gh`/`git` on PATH (no network, no real repo).

A re-run that is still in progress made `gh run watch` return early; the empty conclusion
then shifted every field of the whitespace-split `read` and the run was reported as FAIL.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "ci_wait.sh")
SHA = "a" * 40
URL = "https://example.invalid/runs/7"

GH = r"""#!/usr/bin/env bash
d="$STUB_DIR"
case "$1 $2" in
  "run list") echo 7 ;;
  "run watch") echo x >> "$d/watch.log"; exit 0 ;;
  "run view")
    case "$*" in
      *status,conclusion,attempt,url*)
        n=$(cat "$d/n" 2>/dev/null || echo 0); n=$((n+1)); echo "$n" > "$d/n"
        line=$(sed -n "${n}p" "$d/views"); [ -z "$line" ] && line=$(tail -n 1 "$d/views")
        echo "$line" ;;
    esac ;;
esac
"""

GIT = r"""#!/usr/bin/env bash
case "$*" in
  *--abbrev-ref*) echo dev ;;
  *) echo "$STUB_SHA" ;;
esac
"""


@unittest.skipUnless(os.name == "posix" and shutil.which("bash"), "POSIX shell script")
class CiWait(unittest.TestCase):
    def run_views(self, views, rounds=5):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        for name, body in (("gh", GH), ("git", GIT)):
            p = os.path.join(d, name)
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(body)
            os.chmod(p, 0o755)
        with open(os.path.join(d, "views"), "w", encoding="utf-8", newline="") as f:
            f.write("".join(v + "\n" for v in views))
        env = dict(os.environ, PATH=d + os.pathsep + os.environ.get("PATH", ""), STUB_DIR=d, STUB_SHA=SHA,
                   CI_WAIT_ROUNDS=str(rounds), CI_WAIT_PAUSE="0", CI_WAIT_INTERVAL="1")
        p = subprocess.run(["bash", SCRIPT, SHA, "dev"], capture_output=True, text=True, encoding="utf-8", env=env, timeout=30)
        with open(os.path.join(d, "watch.log"), encoding="utf-8") as f:
            watches = len(f.read().split())
        return p.returncode, p.stdout, watches

    def test_rerun_still_running_waits_then_reports(self):
        # watch returned early twice; the run only read completed on the third look
        rc, out, watches = self.run_views(["in_progress||2|" + URL, "queued||2|" + URL,
                                           "completed|success|2|" + URL])
        self.assertEqual(watches, 3)
        self.assertIn("conclusion=success attempt=2 · " + URL, out)
        self.assertEqual(rc, 1)  # a green re-run still hides a flaky test

    def test_never_completes_is_pending_not_fail(self):
        rc, out, watches = self.run_views(["in_progress||2|" + URL], rounds=3)
        self.assertEqual((rc, watches), (2, 3))
        self.assertIn("CI PENDING aaaaaaaa on dev · status=in_progress attempt=2 · " + URL, out)
        self.assertNotIn("CI FAIL", out)

    def test_first_attempt_success_passes(self):
        rc, out, watches = self.run_views(["completed|success|1|" + URL])
        self.assertEqual((rc, watches), (0, 1))
        self.assertEqual(out.strip(), "CI PASS aaaaaaaa on dev · " + URL)

    def test_failure_fields_not_shifted(self):
        rc, out, _ = self.run_views(["completed|cancelled|1|" + URL])
        self.assertEqual(rc, 1)
        self.assertIn("conclusion=cancelled attempt=1 · " + URL, out)


if __name__ == "__main__":
    unittest.main()
