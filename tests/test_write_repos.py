"""write_repos: shell/tool write detection (pure) and per-session written git roots (tmp transcripts and repos only)."""
import json
import os
import shutil
import tempfile
import unittest

from tests._load import sidereus

wr = sidereus("write_repos")
memo = sidereus("memo")
gi = sidereus("gitinfo")

NOW = 1790000000.0
A, B = "/U/A", "/U/B"

TRUE = [
    ("sed -i 's/a/b/' app/x.py", ["/U/A/app/x.py"]),
    ("python3 - <<'EOF'\np='app/x.py'\nopen(p,'w').write(s)\nEOF", [A]),
    ("cd /U/B && sed -i s/a/b/ x.py", ["/U/B/x.py"]),
    ("echo x >> ../B/README.md", ["/U/B/README.md"]),
    ("git -C /U/B commit -m x", [B]),
    ("git stash", [A]),
    ("cat a | tee out.txt", ["/U/A/out.txt"]),
    ("perl -pi -e s/x/y/ f", ["/U/A/f"]),
    ("node -e \"fs.writeFileSync('/U/B/x.json','{}')\"", ["/U/B/x.json"]),
    ("mkdir -p /U/B/n && touch /U/B/n/f", ["/U/B/n", "/U/B/n/f"]),
    ("sed -i '' 's/a/b/' x.py", ["/U/A/x.py"]),
    ("git commit -m \"$(cat <<'EOF'\nfix: don't \"x\"\nEOF\n)\"", [A]),
    ("bash -c 'rm -f z'", ["/U/A/z"]),
    ("(cd /U/B && rm x); rm y", ["/U/B/x", "/U/A/y"]),
    ("# don't\nrm q", ["/U/A/q"]),
    ("cp a b /U/C/", ["/U/C"]),
    ("cat > f.txt <<EOF\nhello > x\nEOF", ["/U/A/f.txt"]),
    ("x &> log", ["/U/A/log"]),
    ("echo x > /tmp/o.txt", ["/tmp/o.txt"]),   # pure level; the root mapping drops a non-repo
    ("rm -r build", ["/U/A/build"]), ("rm -d x", ["/U/A/x"]), ("rm -f -r build", ["/U/A/build"]),
    ("touch -d 2020-01-01 t", ["/U/A/t"]),
    # a read path before the write call is not a target; the written relative literal joins the cwd
    ("python3 -c \"import json; d=json.load(open('/U/R/data.json')); open('out.json','w').write('x')\"",
     ["/U/A/out.json"]),
    ("python3 -c \"import sys; sys.path.insert(0,'/U/x'); open('/tmp/o','w').write('x')\"", ["/tmp/o"]),
    ("python3 -c \"import json; d=json.load(open('/U/R/d.json')); f=open(name,'w')\"", [A]),   # no literal: cwd
    ("python3 -c \"import shutil; shutil.copy('/U/R/a', '/U/B/b')\"", ["/U/B/b"]),   # copy destination only
]
FALSE = ["cat /U/A/x", "ls /U/B", "grep -rn foo ~/.mailbox-mcp", "head -50 x", "sed -n 1,20p f", 'grep "a>b" f',
         'grep ">" f', "cmd 2>&1 | head", "cmd >/dev/null 2>&1", "echo hi >&2", "git status", "git diff", "git log",
         "git show", "git -C /U/B diff", "git stash list", "git apply --check p", "python3 -m pytest",
         "bash tests/run.sh", "node --check a.js", "cd /U/B && ls", "echo 'unclosed && rm x", ""]


class WriteTargets(unittest.TestCase):
    def setUp(self):
        old = gi._HOME
        gi._HOME = "/U"
        self.addCleanup(setattr, gi, "_HOME", old)

    def test_true_table(self):
        for cmd, want in TRUE:
            self.assertEqual(sorted(wr.write_targets(cmd, A)), sorted(want), cmd)

    def test_false_table(self):
        for cmd in FALSE:
            self.assertEqual(wr.write_targets(cmd, A), [], cmd)

    def test_tool_write_targets(self):
        t = wr.tool_write_targets
        self.assertEqual(t("Edit", {"file_path": "/U/B/x.py"}, A), ["/U/B/x.py"])
        self.assertEqual(t("Write", {"file_path": "rel/y.py"}, A), ["/U/A/rel/y.py"])
        self.assertEqual(t("MultiEdit", {"file_path": "/U/A/z"}, A), ["/U/A/z"])
        self.assertEqual(t("NotebookEdit", {"notebook_path": "/U/B/n.ipynb"}, A), ["/U/B/n.ipynb"])
        self.assertEqual(t("edit", {"path": "../B/p.py"}, A), ["/U/B/p.py"])
        self.assertEqual(t("write", {"path": "/U/B/w.py", "content": "x"}, A), ["/U/B/w.py"])
        self.assertEqual(t("Bash", {"command": "sed -i s/a/b/ q"}, A), ["/U/A/q"])
        self.assertEqual(t("bash", {"command": "rm /U/B/r"}, A), ["/U/B/r"])
        for name, inp in (("Read", {"file_path": "/U/B/x"}), ("Grep", {"path": "/U/B"}), ("Glob", {"path": "/U/B"}),
                          ("read", {"path": "/U/B/x"}), ("Bash", {"command": "cat /U/B/x"})):
            self.assertEqual(t(name, inp, A), [], name)


class SessionWrepos(unittest.TestCase):
    def patch(self, mod, name, val):
        old = getattr(mod, name)
        setattr(mod, name, val)
        self.addCleanup(setattr, mod, name, old)

    def setUp(self):
        self.base = os.path.realpath(tempfile.mkdtemp(prefix="sidereus-wr-"))
        self.addCleanup(shutil.rmtree, self.base, True)
        self.ra, self.rb, self.rc = (os.path.join(self.base, "u", n) for n in ("ra", "rb", "rc"))
        for r in (self.ra, self.rb, self.rc):
            os.makedirs(os.path.join(r, ".git"))
        self.patch(gi, "_HOME", os.path.join(self.base, "u"))
        self.patch(gi, "_GITROOT", {})
        self.patch(gi, "_GITROOT_MISS", gi.BoundedMemo(gi.GITROOT_MAX))
        self.patch(gi, "_mono", lambda: 100.0)
        self.patch(wr, "_now", lambda: NOW)
        for n in ("_WR_FILE", "_WR_SUBS", "_WR_OUT", "_WR_RP"):
            self.patch(wr, n, wr.BoundedMemo(64))
        self.patch(wr, "_WR_PENDING", {})
        self.patch(wr._WR_BG, "spawn", memo.run_inline)   # the cold scan runs in the caller
        proj = os.path.join(self.base, "proj")
        os.makedirs(proj)
        self.fp = os.path.join(proj, "s1.jsonl")

    def _line(self, name, inp, cwd=None):
        d = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}
        if cwd:
            d["cwd"] = cwd
        return json.dumps(d) + "\n"

    def _write(self, fp, lines, mt=NOW):
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "a", encoding="utf-8") as f:
            f.write("".join(lines))
        os.utime(fp, (mt, mt))

    def test_subagent_and_workflow(self):
        self._write(self.fp, [self._line("Read", {"file_path": os.path.join(self.rc, "x")}, self.ra)])
        sub = os.path.join(self.fp[:-6], "subagents", "agent-1.jsonl")
        self._write(sub, [self._line("Bash", {"command": "sed -i s/a/b/ app/x.py"}, self.rb)])
        wf = os.path.join(self.fp[:-6], "subagents", "workflows", "w1", "agent-2.jsonl")
        self._write(wf, [self._line("Edit", {"file_path": os.path.join(self.rc, "y.py")}, self.ra)], NOW - 5)
        got = wr.session_wrepos(self.fp, NOW, self.ra)
        self.assertEqual(got, [self.rb, self.rc])
        self.assertTrue(set(got) <= {self.ra, self.rb, self.rc})

    def test_read_only_session(self):
        self._write(self.fp, [self._line("Read", {"file_path": os.path.join(self.rb, "x")}, self.ra),
                              self._line("Bash", {"command": "git -C %s diff" % self.rb}, self.ra),
                              self._line("Bash", {"command": "echo x > /dev/null; ls"}, self.ra)])
        self.assertEqual(wr.session_wrepos(self.fp, NOW, self.ra), [])

    def test_incremental_append(self):
        self._write(self.fp, [self._line("Bash", {"command": "touch a"}, self.ra)])
        self.assertEqual(wr.session_wrepos(self.fp, NOW, self.ra), [self.ra])
        self._write(self.fp, [self._line("Write", {"file_path": os.path.join(self.rb, "n.py")})], NOW + 1)
        self.assertEqual(wr.session_wrepos(self.fp, NOW + 1, self.ra), [self.rb, self.ra])
        self.assertEqual(wr._WR_FILE.get(self.fp)[1], os.path.getsize(self.fp))   # offset reached the end

    def test_cold_scan_pending_is_unknown(self):
        self._write(self.fp, [self._line("Bash", {"command": "touch a"}, self.ra)])
        started = []
        self.patch(wr._WR_BG, "spawn", started.append)   # background thread never runs
        self.patch(wr, "WR_INLINE_MAX", 10)              # the file is above the inline budget
        self.assertIsNone(wr.session_wrepos(self.fp, NOW, self.ra))
        self.assertEqual(wr.merge_written([self.ra], None), ([self.ra], None))
        started[0]()                                      # the scan finishes: the next poll knows
        self.assertEqual(wr.session_wrepos(self.fp, NOW, self.ra), [self.ra])

    def test_old_subagent_skipped(self):
        self._write(self.fp, [])
        sub = os.path.join(self.fp[:-6], "subagents", "agent-old.jsonl")
        self._write(sub, [self._line("Edit", {"file_path": os.path.join(self.rb, "z")})], NOW - wr.WR_KEEP_S - 10)
        self.assertEqual(wr.session_wrepos(self.fp, NOW, self.ra), [])

    def test_home_and_non_repo_dropped(self):
        os.makedirs(os.path.join(self.base, "u", ".git"))   # dotfiles repo at the user's home
        self._write(self.fp, [self._line("Bash", {"command": "touch %s/f && echo x > /tmp/o.txt" % gi._HOME}, self.ra)])
        self.assertEqual(wr.session_wrepos(self.fp, NOW, self.ra), [])


class MergeWritten(unittest.TestCase):
    def setUp(self):
        self.base = os.path.realpath(tempfile.mkdtemp(prefix="sidereus-wrm-"))
        self.addCleanup(shutil.rmtree, self.base, True)
        for n, v in (("_WR_RP", wr.BoundedMemo(64)), ("_now", lambda: NOW)):
            self.addCleanup(setattr, wr, n, getattr(wr, n))
            setattr(wr, n, v)

    def test_symlink_keeps_repos_string_and_no_mutation(self):
        real, other = os.path.join(self.base, "real"), os.path.join(self.base, "other")
        os.makedirs(real)
        os.makedirs(other)
        link = os.path.join(self.base, "link")
        os.symlink(real, link)
        repos = [link]
        out, w = wr.merge_written(repos, [real, other])
        self.assertEqual(out, [link, other])
        self.assertEqual(w, [link, other])
        self.assertEqual(repos, [link])                 # input list untouched
        self.assertIs(wr.merge_written(repos, [])[0], repos)
        self.assertEqual(wr.merge_written(repos, [])[1], [])


if __name__ == "__main__":
    unittest.main()
