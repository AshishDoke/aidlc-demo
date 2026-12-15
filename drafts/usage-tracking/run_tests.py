"""
Run the engine test suite against the DRAFT engine in this folder, using the repo's real
.aidlc/config.json and policies (read only). Not part of the patch.

    python drafts/usage-tracking/run_tests.py
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = HERE / "tools" / "aidlc" / "tests"
sys.path.insert(0, str(TESTS))

import test_engine  # noqa: E402  (loads the draft aidlc.py next to the tests)

test_engine.REPO = HERE.parents[1]  # repo root: config, policies, .gitignore, .gitattributes
assert Path(test_engine.aidlc.__file__).resolve().parent == HERE / "tools" / "aidlc", "draft engine not loaded"

suite = unittest.defaultTestLoader.discover(str(TESTS), top_level_dir=str(TESTS))
result = unittest.TextTestRunner(verbosity=1 if "-q" in sys.argv else 2).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
