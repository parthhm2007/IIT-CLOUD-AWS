"""Pytest configuration adding src/ (and SAM CLI boto3 fallback if needed) to sys.path."""

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

try:
    import boto3  # noqa: F401
except ImportError:
    sam_site = Path(r"C:\Program Files\Amazon\AWSSAMCLI\runtime\Lib\site-packages")
    if sam_site.is_dir() and str(sam_site) not in sys.path:
        sys.path.append(str(sam_site))
