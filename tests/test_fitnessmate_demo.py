"""Run the published demo as a real process in both decision paths."""
from pathlib import Path
import subprocess
import sys
import unittest


DEMO = Path(__file__).resolve().parents[1] / "examples" / "fitnessmate_demo.py"


class FitnessMateDemoTest(unittest.TestCase):
    def run_demo(self, decision):
        result = subprocess.run(
            [sys.executable, str(DEMO)],
            input=decision + "\n",
            text=True,
            capture_output=True,
            check=True,
            timeout=20,
        )
        self.assertIn("Before review: (0, {'demo_session_slots': 2})", result.stdout)
        self.assertIn("Review status: pending", result.stdout)
        self.assertIn("Replay blocked.", result.stdout)
        return result.stdout

    def test_approved_demo(self):
        self.assertIn("Approved: (1, {'demo_session_slots': 3})", self.run_demo("y"))

    def test_rejected_demo(self):
        self.assertIn("Rejected: (0, {'demo_session_slots': 2})", self.run_demo("n"))


if __name__ == "__main__":
    unittest.main()
