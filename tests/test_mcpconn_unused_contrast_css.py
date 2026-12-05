"""Session tools unused items (41c-41f) are muted by colour, never by opacity, and that colour clears WCAG AA on the panel."""
import os
import re
import unittest

from tests._load import ROOT

_CSS = [os.path.join(ROOT, "web", "css", n) for n in
        ("41c-mcpconn.css", "41d-mcpconn-hooks.css", "41e-mcpconn-skills.css", "41f-mcpconn-agents.css")]
_THEMES = [os.path.join(ROOT, "web", "css", n) for n in ("90-main-ui.css", "91-light.css")]


def _lum(hx):
    c = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _ratio(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class UnusedMutedByColour(unittest.TestCase):
    def test_no_opacity_on_unused(self):
        for p in _CSS:
            with open(p, encoding="utf-8") as f:
                css = f.read()
            # ⚠opacity .45 measured 1.9-2.6:1; the whole element fades, so no text colour can fix it.
            self.assertNotRegex(css, r"\.st-unused\{[^}]*opacity", p)

    def test_t3_on_panel_clears_aa_in_every_tone(self):
        seen = 0
        for p in _THEMES:
            with open(p, encoding="utf-8") as f:
                css = f.read()
            for block in re.findall(r"html\[data-ui=next\][^{]*\{([^}]*)\}", css):
                t3 = re.search(r"--nx-t3:(#[0-9a-f]{6})", block)
                bg = re.search(r"--nx-panel:(#[0-9a-f]{6})", block)
                if t3 and bg:
                    seen += 1
                    self.assertGreaterEqual(_ratio(t3.group(1), bg.group(1)), 4.5, (p, t3.group(1), bg.group(1)))
        self.assertGreaterEqual(seen, 2)


if __name__ == "__main__":
    unittest.main()
