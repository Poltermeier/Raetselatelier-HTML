"""The browser adapter replaces tkinter, so its sessions need a separate process."""
from pathlib import Path
import subprocess
import sys
import unittest


class UiSessionTests(unittest.TestCase):
    def test_sessions_in_the_browser_adapter(self):
        script = Path(__file__).with_name("ui_sessions.py")
        result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=300)
        self.assertEqual(result.returncode, 0, result.stderr[-6000:])
