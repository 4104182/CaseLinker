"""Permanent AST guard tests from C1 static security audit."""
import ast
from pathlib import Path
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent

HARDENED_SUBPROCESS_FILES = (
    "src/processing/document_kinds/pacer.py",
    "src/storage/provenance.py",
    "state_machines/coding/preflight.py",
)


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parts = [node.attr]
        cur = node.value
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
        return ".".join(reversed(parts))
    return ""


def _has_kw(node: ast.Call, kw: str) -> bool:
    return any(k.arg == kw for k in node.keywords)


def _active_non_test_py_files():
    return sorted(
        p for p in REPO_ROOT.rglob("*.py")
        if ".git" not in p.parts
        and "tests" not in p.parts
        and not p.name.startswith("test_")
        and p.name != "conftest.py"
    )


class TestC1AstSecurityGuards(unittest.TestCase):
    def test_no_http_calls_without_timeout_repo_wide(self):
        violations = []
        for path in _active_non_test_py_files():
            rel = path.relative_to(REPO_ROOT).as_posix()
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), filename=rel)
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = _call_name(node.func)
                short = name.split(".")[-1]
                if short == "urlopen" or (
                    name.startswith("requests.")
                    and name not in (
                        "requests.Session",
                        "requests.adapters",
                        "requests.utils",
                        "requests.exceptions",
                    )
                ):
                    if not _has_kw(node, "timeout"):
                        violations.append(f"{rel}:{node.lineno}: {name} missing timeout=")
        self.assertEqual(violations, [], "HTTP timeout guard violations:\n" + "\n".join(violations))

    def test_hardened_files_no_exec_and_bounded_subprocess(self):
        violations = []
        cfg_file = REPO_ROOT / "ontology/pipeline/features_to_cac.py"
        cfg_tree = ast.parse(cfg_file.read_text(encoding="utf-8"), filename=str(cfg_file))
        for node in ast.walk(cfg_tree):
            if isinstance(node, ast.Call) and _call_name(node.func) in ("eval", "exec"):
                violations.append(f"ontology/pipeline/features_to_cac.py:{node.lineno}: forbidden {_call_name(node.func)}")

        for rel in HARDENED_SUBPROCESS_FILES:
            path = REPO_ROOT / rel
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    name = _call_name(node.func)
                    if name in ("subprocess.run", "subprocess.check_output", "subprocess.check_call"):
                        if not _has_kw(node, "timeout"):
                            violations.append(f"{rel}:{node.lineno}: {name} missing timeout=")
        self.assertEqual(violations, [], "Hardened C1 guard violations:\n" + "\n".join(violations))


if __name__ == "__main__":
    unittest.main()
