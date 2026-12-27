"""Check fresh imports without depending on the host's Tcl/Tk installation."""
from pathlib import Path
import subprocess
import sys
import unittest


class HeadlessTests(unittest.TestCase):
    def test_calculations_without_tk(self):
        # A separate interpreter prevents cached GUI imports from masking regressions.
        script = """
import sys
sys.modules["tkinter"] = None
sys.modules["_tkinter"] = None

import unittest
from astrocalc_tools.orbital import solar_orbits
from astrocalc_tools.rockets import staging
from astrocalc_tools.stellar import photometry

suite = unittest.TestSuite(
    unittest.defaultTestLoader.discover("tests", pattern=pattern)
    for pattern in ("test_calculations.py", "test_photons.py", "test_black_holes.py")
)
if not suite.countTestCases() or not unittest.TextTestRunner().run(suite).wasSuccessful():
    sys.exit(1)
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", script], cwd=Path(__file__).resolve().parents[1],
            capture_output=True, text=True, timeout=90,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
