import sys
import types
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC_DIR = _REPO_ROOT / "src"
if "caselinker" not in sys.modules:
    pkg = types.ModuleType("caselinker")
    pkg.__path__ = [str(_SRC_DIR)]
    sys.modules["caselinker"] = pkg

from caselinker.processing.agency_context_gate import evaluate_ag_label


class AgencyContextGateSourceTest(unittest.TestCase):
    def test_federal_doj_press_source_skips_illinois_ag_doc_boilerplate(self) -> None:
        text = (
            "The Attorney General's Office issued a statement today. "
            + ("Background details on the investigation and court filing schedule. " * 6)
            + "Raoul received a grant from the U.S. Department of Justice "
            "and oversees the Illinois Internet Crimes Against Children task force."
        )
        ev = evaluate_ag_label(text, "Attorney General's Office", source="DOJ ARCHIVES")
        self.assertNotEqual(ev["decision"], "reject")
        self.assertNotEqual(ev["template"], "illinois_ag_grant_icac_doc")

    def test_ncmec_source_applies_psc_initiative_doc_boilerplate(self) -> None:
        text = (
            "The Attorney General's Office commented on the matter. "
            "This case was brought as part of Project Safe Childhood, a nationwide initiative "
            "launched in May 2006 by the Department of Justice to combat child exploitation."
        )
        ev = evaluate_ag_label(text, "Attorney General's Office", source="NCMEC")
        self.assertEqual(ev["decision"], "reject")
        self.assertEqual(ev["template"], "project_safe_childhood_initiative_doj")


if __name__ == "__main__":
    unittest.main()
