import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC_DIR = _REPO_ROOT / "src"
if "caselinker" not in sys.modules:
    pkg = types.ModuleType("caselinker")
    pkg.__path__ = [str(_SRC_DIR)]
    sys.modules["caselinker"] = pkg

from caselinker import cli


class _FakeResp:
    def __init__(self, status_code: int, payload=None):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class _FakeAttestation:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class _FakeVerdict:
    eligible = True
    case_record = {"id": "case_1"}
    graph_ttl = "@prefix ex: <https://example.org/> .\n"
    reason = "ok"


class CliReviewBugsTest(unittest.TestCase):
    def _sample_item(self, pid: int = 1):
        return {
            "id": pid,
            "subject": "https://example.org/case/1",
            "source_digest": "a",
            "graph_digest": "b",
            "caselinker_version": "0.1",
            "model_versions": {},
            "python": "3.13",
            "signature": "sig",
        }

    def _fake_gate(self):
        fake_gate = types.ModuleType("caselinker.gate")
        fake_gate.Attestation = _FakeAttestation
        fake_gate.export_case = lambda *a, **kw: ({"id": "case_1"}, "ttl")
        fake_gate.summary_of = lambda v: {"domain": "d", "agency": "a", "node_count": 1}
        fake_gate.verify = lambda *a, **kw: "verified"
        fake_gate.attest = lambda *a, **kw: _FakeAttestation(subject="https://example.org/case/1")
        fake_gate.bounce_gate = lambda *a, **kw: _FakeVerdict()
        return fake_gate

    def test_review_rejects_both_approve_and_reject_flags(self) -> None:
        args = cli.build_parser().parse_args(["review", "--approve", "1", "--reject", "2"])
        fake_httpx = types.ModuleType("httpx")
        fake_httpx.get = mock.Mock()
        fake_httpx.post = mock.Mock()
        with mock.patch.dict(sys.modules, {"caselinker.gate": self._fake_gate(), "httpx": fake_httpx}):
            rc = cli._review(args)
        self.assertEqual(rc, 1)
        fake_httpx.get.assert_not_called()
        fake_httpx.post.assert_not_called()

    def test_review_reject_returns_nonzero_when_decision_post_fails(self) -> None:
        args = cli.build_parser().parse_args(["review", "--reject", "1"])
        fake_httpx = types.ModuleType("httpx")
        fake_httpx.get = mock.Mock(return_value=_FakeResp(200, [self._sample_item(1)]))
        fake_httpx.post = mock.Mock(return_value=_FakeResp(500))
        with mock.patch.dict(sys.modules, {"caselinker.gate": self._fake_gate(), "httpx": fake_httpx}):
            rc = cli._review(args)
        self.assertEqual(rc, 1)

    def test_review_approve_returns_nonzero_when_decision_post_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            args = cli.build_parser().parse_args(["review", "--approve", "1", "--out-dir", tmp])
            fake_httpx = types.ModuleType("httpx")
            fake_httpx.get = mock.Mock(return_value=_FakeResp(200, [self._sample_item(1)]))
            fake_httpx.post = mock.Mock(return_value=_FakeResp(502))
            with mock.patch.dict(sys.modules, {"caselinker.gate": self._fake_gate(), "httpx": fake_httpx}):
                rc = cli._review(args)
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
