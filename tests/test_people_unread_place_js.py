"""Participants panel (50-people.js buildPeople): the «Unread» column counts only my unread messages in the
selected place, like Messages/Last; another room's or the DM backlog must not show in a room."""
import json
import re
import subprocess
import unittest

from tests._load import js_fn
from tests._node import node_e

FNS = ("roomNames", "soleRoom", "absorbed", "inPlace", "rcPlat", "rcWho", "buildPeople")
NOW = 1700000000


def unread(place, msgs, rooms):
    js = ("let place=" + json.dumps(place) + "; const SESS=[], PROF={}, CUR={'bob': 0};\n"
          "const ROOMS=" + json.dumps(rooms) + ";\n"
          "const MSGS=" + json.dumps(msgs) + ";\n"
          "const PRES={bob: {online: true, at: " + str(NOW) + ", source: 'watch'}};\n"
          "Date.now=()=>" + str(NOW * 1000) + ";\n"
          "const OUT={}; const el=id=>({id:id}); const document={querySelector:()=>el('h'),"
          " getElementById:el};\n"
          "function setHtml(e,h){OUT[e.id]=h;} function esc(s){return String(s).replace(/</g,'&lt;');}\n"
          "function T(s){return s;} function TV(o){return o.msg;} function AGO(s){return s;} function ago(s){return s+'s';}\n"
          "function U(n){return n;} const nmSty=()=>''; function aiLogo(){return '';}\n"
          "function rcWhoIds(ids){return ids;}\n"
          + "\n".join(js_fn(f) for f in FNS) + "\n"
          "buildPeople();\n"
          "process.stdout.write(OUT.people);")
    html = subprocess.run(node_e(js), capture_output=True, text=True, check=True, encoding="utf-8").stdout
    row = re.search(r"<b>bob</b>.*?</div>", html)
    assert row, html
    return re.findall(r"<span class=\"?nxm[^>]*>([^<]*)</span>", row.group(0))[-1]


def msg(room, t, mine=True, frm="me", to="bob"):
    m = {"from": frm, "to": to, "t": t * 1e9, "audience": ["bob"], "mine": mine}
    if room:
        m["room"] = room
    return m


ROOMS = {"a": {"members": ["me", "bob"]}, "b": {"members": ["me", "bob"]}}


class PeopleUnreadPlace(unittest.TestCase):
    def test_other_room_not_counted(self):
        msgs = [msg("b", NOW - 30), msg("b", NOW - 20), msg("a", NOW - 50, mine=False, frm="bob", to="")]
        self.assertEqual(unread("room:a", msgs, ROOMS), "—")

    def test_this_room_counted(self):
        msgs = [msg("a", NOW - 30), msg("b", NOW - 20), msg("b", NOW - 10)]
        self.assertEqual(unread("room:a", msgs, ROOMS), "1")

    def test_dm_view_counts_room_less_only(self):
        msgs = [msg("", NOW - 30), msg("a", NOW - 20), msg("b", NOW - 10)]
        self.assertEqual(unread("dm", msgs, ROOMS), "1")


if __name__ == "__main__":
    unittest.main()
