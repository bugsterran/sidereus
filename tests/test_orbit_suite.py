"""Orbit plugin suite (plugins/orbit/tests) runs with the main suite.

tests/run_parallel.py, tests/run.sh and CI collect tests/test_*.py only, so the Orbit tests ran nowhere.
Each Orbit TestCase class is loaded from its own file (it finds scripts/accounts.py from __file__) and
re-exported here under an `Orbit` prefix, so any loader that reads this module picks it up.
Orbit is a bash/zsh launcher and does not support Windows (plugins/orbit/README.md): skipped there.
"""
import importlib.util
import os
import sys
import unittest

from tests._load import ROOT

ODIR = os.path.join(ROOT, "plugins", "orbit", "tests")
WHY = "Orbit supports macOS and Linux only"


def _orbit_cases():
    out = {}
    for fn in sorted(os.listdir(ODIR)):
        if not (fn.startswith("test_") and fn.endswith(".py")):
            continue
        spec = importlib.util.spec_from_file_location("orbit_" + fn[:-3], os.path.join(ODIR, fn))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for name, obj in vars(mod).items():
            if isinstance(obj, type) and issubclass(obj, unittest.TestCase) and obj.__module__ == mod.__name__:
                out["Orbit" + name] = unittest.skipIf(sys.platform == "win32", WHY)(obj)
    return out


if sys.platform != "win32":
    globals().update(_orbit_cases())


class OrbitSuiteFound(unittest.TestCase):
    @unittest.skipIf(sys.platform == "win32", WHY)
    def test_suite_is_collected(self):
        # A rename or move of plugins/orbit/tests must not silently drop the suite again.
        found = [k for k in globals() if k.startswith("Orbit") and k != "OrbitSuiteFound"]
        self.assertGreaterEqual(len(found), 2, found)


if __name__ == "__main__":
    unittest.main()
