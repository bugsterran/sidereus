"""Git roots a session WROTE in (row `wrepos`): edit tools, shell write forms and script writes, main transcript + subagents.
Only root strings leave this module — never a command, a path inside a repo or a tool input (AGENTS.md rule 1)."""
import glob
import json
import os
import re
import threading
import time
from sidereus.warn import warn_once
from sidereus.memo import BoundedMemo, Refresher
from sidereus import gitinfo   # module access: tests patch `gitinfo._git_root` / `_HOME` / `_GITROOT`
from sidereus.write_shell import _Implicit, tool_write_targets, write_targets  # noqa: F401 (re-exported)

WR_KEEP_S = 86400          # subagent files older than this are not scanned
WR_SUB_TTL_S = 10          # the subagent file list is re-globbed at most this often
WR_MAX = 16                # roots kept per session (most recent first)
WR_FILE_MAX = 512          # per-file scan cache entries
WR_INLINE_MAX = 262144     # unscanned bytes read inline; more goes to the background scan
WR_PACE_N, WR_PACE_S = 32, 0.004   # background cold scan sleeps this long every N tool lines
_now = time.time           # patched by tests (never the real clock there)
_sleep = time.sleep
_WR_FILE = BoundedMemo(WR_FILE_MAX)   # file -> (mtime, offset, [roots]) — incremental like gitinfo.session_repos
_WR_SUBS = BoundedMemo(WR_FILE_MAX)   # transcript -> (glob time, ((sub path, mtime), ...))
_WR_OUT = BoundedMemo(WR_FILE_MAX)    # transcript -> ((mtime, glob time, cwd), [roots])
_WR_RP = BoundedMemo(WR_FILE_MAX)     # root -> realpath, stamped with a 60 s bucket (merge_written runs per row per poll)
_WR_IGN = BoundedMemo(4096)           # (root, target) -> git-ignored there (a missed check is not stored)
WR_GIT_TIMEOUT = 3                    # check-ignore timeout and git slot wait (s)
WR_IGN_MAX = 256                      # paths per check-ignore call (argv length)
_WR_PENDING = {}                      # transcript -> (files, cwd) waiting for the background cold scan
_WR_LOCK = threading.Lock()
_WR_BG = Refresher()                  # one "scan" run at a time; tests set `_WR_BG.spawn = memo.run_inline`

_LINE_RE = re.compile(rb'"(?:tool_use|toolCall)"[\s\S]*?"name":\s*"(?:Bash|Edit|Write|MultiEdit|NotebookEdit|bash|edit|write)"'
                      rb'|"toolName":\s*"subagent"')


def _root_of(p):
    d = p if os.path.isdir(p) else os.path.dirname(p)
    r = gitinfo._git_root(d)
    if not r or os.path.dirname(r) == r:
        return ""
    home = gitinfo._HOME
    if home and os.path.normpath(r) == os.path.normpath(home):
        return ""
    # ⚠`repos` is the diff/work-log allow-list: keep the same home-parent bound session_repos' `_PATH_RE` applies.
    return r if gitinfo._PATH_RE.match(r + "/") else ""


def _ignored(root, paths):
    """Subset of `paths` (absolute, under root) git ignores there: one `git check-ignore` per call, memoised per path.
    ⚠A failed or timed-out check ignores nothing (the write still links, as before the check existed)."""
    out, ask = set(), {}
    for p in paths:
        hit = _WR_IGN.get((root, p))
        if hit is not None:
            if hit:
                out.add(p)
            continue
        rel = os.path.relpath(p, root).replace(os.sep, "/")   # ⚠git prints '/' on Windows: a '\' key never matched its output line
        if rel != "." and not rel.startswith(".."):
            ask[rel + ("/" if os.path.isdir(p) else "")] = p   # a directory matches `dir/` patterns only with the slash
    if not ask:
        return out
    try:
        cp = gitinfo._git_run(root, ["check-ignore", "--"] + list(ask)[:WR_IGN_MAX], WR_GIT_TIMEOUT, wait=WR_GIT_TIMEOUT)
    except Exception:                    # timeout, missing git, no free slot: the targets count
        return out
    if cp.returncode not in (0, 1):
        return out                       # 128 = fatal (not a repo, bad path): unknown, not ignored
    # ⚠-z needs --stdin, which _git_run cannot feed: lines, so a C-quoted odd name never matches and stays a target
    hits = {ask[x] for x in cp.stdout.split("\n") if x in ask}
    for p in list(ask.values())[:WR_IGN_MAX]:   # paths past the cap were not asked: not stored, they count
        _WR_IGN.put((root, p), p in hits)
    return out | hits


def _line_targets(raw, row_cwd):
    try:
        obj = json.loads(raw)
    except (ValueError, RecursionError):
        return []
    if not isinstance(obj, dict):
        return []
    lc = obj.get("cwd")
    cwd = lc if isinstance(lc, str) and os.path.isabs(lc) else row_cwd
    m = obj.get("message") if isinstance(obj.get("message"), dict) else {}
    out = [gitinfo.pi_abs_path(p, cwd) for _a, _g, p in gitinfo.pi_child_edits(m)]
    c = m.get("content")
    for blk in c if isinstance(c, list) else ():
        if not isinstance(blk, dict):
            continue
        if blk.get("type") == "tool_use":
            out += tool_write_targets(blk.get("name"), blk.get("input"), cwd)
        elif blk.get("type") == "toolCall":
            out += tool_write_targets(blk.get("name"), blk.get("arguments"), cwd)
    return [p for p in out if p]


def _link(roots, r):
    if r in roots:
        roots.remove(r)
    roots.insert(0, r)                   # most recently written first


def _scan_file(fp, mt, cwd, pace=False):
    """Roots written by one transcript file, most recent first; only appended complete lines are read again."""
    hit = _WR_FILE.get(fp)
    if hit is not None and hit[0] == mt:
        return hit[2]
    offset, roots = (hit[1], list(hit[2])) if hit is not None else (0, [])
    n, pend = 0, {}
    try:
        with open(fp, "rb") as f:
            if os.fstat(f.fileno()).st_size < offset:
                offset, roots = 0, []    # rewritten file: read it again from the start
            f.seek(offset)
            for raw in f:
                if not raw.endswith(b"\n"):
                    break                # partial last line: re-read it next scan
                offset += len(raw)
                if not _LINE_RE.search(raw):
                    continue             # cheap filter: no write tool on this line (Read, Grep, text, results)
                n += 1
                if pace and not n % WR_PACE_N:
                    _sleep(WR_PACE_S)    # background scan: hand the GIL back to the poll build
                for p in _line_targets(raw, cwd):
                    r = _root_of(p)
                    if r and r not in roots and not isinstance(p, _Implicit):
                        pend.setdefault(r, []).append(p)   # explicit target of an unlinked root: ignore-check first
                    elif r:
                        _link(roots, r)
    except OSError as e:                 # vanished mid-scan: keep the roots found so far
        warn_once("wrepos-io", "Could not list the session's repos ({err})",
                  vars={"err": type(e).__name__}, soft=True)
    for r, ps in pend.items():           # one check-ignore per root per scan batch
        if r not in roots and set(ps) - _ignored(r, ps):
            _link(roots, r)
    del roots[32:]
    _WR_FILE.put(fp, (mt, offset, roots))
    return roots


def _subs(fp, now):
    """((sub path, mtime), ...) of this transcript's recent subagent and workflow agent files, re-globbed every WR_SUB_TTL_S."""
    hit = _WR_SUBS.get(fp)
    if hit is not None and now - hit[0] < WR_SUB_TTL_S:
        return hit
    base = fp[:-6] if fp.endswith(".jsonl") else fp
    found = []
    for pat in (os.path.join(base, "subagents", "*.jsonl"),
                os.path.join(base, "subagents", "workflows", "*", "agent-*.jsonl")):
        for p in glob.glob(pat):
            try:
                m = os.path.getmtime(p)
            except OSError:
                continue
            if m >= now - WR_KEEP_S:
                found.append((p, m))
    found.sort(key=lambda x: -x[1])
    return _WR_SUBS.put(fp, (now, tuple(found)))


def _realpath(r):
    stamp = int(_now() // 60)
    v = _WR_RP.get(r, stamp=stamp)
    return v if v is not None else _WR_RP.put(r, os.path.realpath(r), stamp=stamp)


def _drain():
    """Background cold scans, one at a time (one thread for every pending session keeps the poll build's CPU share)."""
    while True:
        with _WR_LOCK:
            if not _WR_PENDING:
                return
            fp, (files, cwd) = _WR_PENDING.popitem()
        try:
            for p, m in files:
                _scan_file(p, m, cwd, pace=True)
        except Exception as e:
            warn_once("wrepos-bg", "Could not list the session's repos ({err})", vars={"err": type(e).__name__}, soft=True)


def session_wrepos(fp, mt, cwd):
    """Git roots this session (main transcript + its subagents) wrote in, most recent first, ≤ WR_MAX.
    None = unknown: files never scanned above WR_INLINE_MAX in total are read off-thread first (no `wrepos` until then)."""
    # ★A cold inline scan made the first sessions() build 1.7 s -> 3.5 s (live set, 11 sessions, 144 files, 6.3k Bash commands).
    cwd = cwd if isinstance(cwd, str) and os.path.isabs(cwd) else ""
    try:
        now = _now()
        gt, subs = _subs(fp, now)
        key = (mt, gt, cwd)
        hit = _WR_OUT.get(fp)
        if hit is not None and hit[0] == key:
            return hit[1]
        files = ((fp, mt),) + subs
        # a file gone between isfile and getsize raises into the except below: unknown this poll, retried next
        if sum(os.path.getsize(p) for p, _m in files if _WR_FILE.get(p) is None and os.path.isfile(p)) > WR_INLINE_MAX:
            with _WR_LOCK:
                _WR_PENDING[fp] = (files, cwd)
            _WR_BG.kick("scan", _drain)
            if any(_WR_FILE.get(p) is None for p, _m in files):   # ⚠re-read: an inline spawn (tests) has filled it
                return None
        allr = []
        for p, m in files:
            allr += _scan_file(p, m, cwd)   # appended lines only
        out, seen = [], set()
        for r in allr:
            k = _realpath(r)
            if k not in seen:
                seen.add(k)
                out.append(r)
        out = out[:WR_MAX]
        _WR_OUT.put(fp, (key, out))
        return out
    except Exception as e:
        warn_once("wrepos", "Could not list the session's repos ({err})", vars={"err": type(e).__name__}, soft=True)
        return None


def merge_written(repos, wr):
    """(repos with unseen written roots appended, wrepos as the repos strings). ⚠Never mutates `repos` (a cached list)."""
    if not wr:
        return repos, wr                 # [] = wrote nothing · None = unknown (the row then omits `wrepos`)
    out = list(repos or [])
    idx = {}
    for r in out:
        idx.setdefault(_realpath(r), r)
    w = []
    for r in wr:
        k = _realpath(r)
        s = idx.get(k)
        if s is None:
            out.append(r)
            idx[k] = s = r
        if s not in w:
            w.append(s)
    return out, w


def row_wrepos(repos, fp, cwd):
    """{"repos", "wrepos"} for an external row with a session file; {} when the file is unreadable (unknown, not none)."""
    try:
        mt = os.path.getmtime(fp) if isinstance(fp, str) and fp else None
    except OSError:
        mt = None
    if mt is None:
        return {}
    r, w = merge_written(repos, session_wrepos(fp, mt, cwd))
    return {"repos": r, "wrepos": w} if w is not None else {}
