"""Pytest wrapper executing Node.js DOM & CSS checks in tests/test_frontend.mjs."""

import shutil
import subprocess
from pathlib import Path

import pytest


def test_frontend_dom_and_css_suite():
    node_bin = shutil.which("node")
    if not node_bin:
        pytest.skip("Node.js runtime not available")
    test_file = Path(__file__).parent / "test_frontend.mjs"
    proc = subprocess.run(
        [node_bin, "--test", str(test_file)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert proc.returncode == 0, f"Frontend suite failed:\n{proc.stdout}\n{proc.stderr}"
