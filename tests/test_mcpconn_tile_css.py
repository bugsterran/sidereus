"""Session tools side card state tiles (web/css/41c-mcpconn.css): the tile label wraps instead of being cut with an ellipsis."""
import os
import re
import unittest

from tests._load import ROOT

_CSS = os.path.join(ROOT, "web", "css", "41c-mcpconn.css")


class TileLabelWraps(unittest.TestCase):
    def test_tile_span_not_nowrap_ellipsis(self):
        with open(_CSS, encoding="utf-8") as f:
            css = f.read()
        rules = re.findall(r"\.mcpctile span\{([^}]*)\}", css)
        self.assertTrue(rules, "no .mcpctile span rule")
        for body in rules:
            self.assertNotIn("nowrap", body)
            self.assertNotIn("ellipsis", body)
        self.assertIn("white-space:normal", rules[0])


if __name__ == "__main__":
    unittest.main()
