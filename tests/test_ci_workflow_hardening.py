"""Regression guard for GitHub Actions workflow hardening in .github/workflows/tests.yml."""
from __future__ import annotations

from pathlib import Path
import unittest

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "tests.yml"


class TestCiWorkflowHardening(unittest.TestCase):
    def _load(self) -> dict:
        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        self.assertIsInstance(data, dict)
        return data

    def test_all_jobs_have_timeout_minutes(self) -> None:
        data = self._load()
        jobs = data.get("jobs", {})
        self.assertTrue(jobs, "workflow must define at least one job")
        for job_name, job in jobs.items():
            with self.subTest(job=job_name):
                timeout = job.get("timeout-minutes")
                self.assertIsInstance(timeout, int)
                self.assertGreater(timeout, 0)
                self.assertLessEqual(timeout, 60)

    def test_all_checkout_steps_disable_persist_credentials(self) -> None:
        data = self._load()
        found = 0
        for job_name, job in data.get("jobs", {}).items():
            for step in job.get("steps", []):
                uses = str(step.get("uses", ""))
                if uses.startswith("actions/checkout@"):
                    found += 1
                    with self.subTest(job=job_name, uses=uses):
                        step_with = step.get("with") or {}
                        self.assertIs(step_with.get("persist-credentials"), False)
        self.assertGreaterEqual(found, 2)


if __name__ == "__main__":
    unittest.main()
