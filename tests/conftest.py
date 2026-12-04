"""
Isolate storage before anything imports it.

engine.store reads MYSIGN_DATA once, at import. test_app.py set it in its own
module body, which only worked while no earlier test file imported the store —
add one that sorts first and every test silently shares ./data with the last
run, and fails depending on what that run left behind.
"""
import os
import tempfile

os.environ.setdefault("MYSIGN_DATA", tempfile.mkdtemp(prefix="mysign-test-"))
# The copy experiment (engine/experiment.py) splits people by a hash of their
# id. Tests written against the current copy pin everyone to it; the v3 tests
# set MYSIGN_COPY_FORCE themselves.
os.environ.setdefault("MYSIGN_COPY_FORCE", "v2")
