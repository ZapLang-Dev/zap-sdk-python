"""python examples/check.py [project-dir]  (needs a real zepa binary)"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from zepa_sdk import ZepaClient  # noqa: E402

zepa = ZepaClient()  # binary from PATH; pass binary= to override
print(zepa.version())
result = zepa.check(sys.argv[1] if len(sys.argv) > 1 else ".")
if result.ok:
    print("ok:", result.project)
else:
    for d in result.diagnostics:
        print(f"{d.file}:{d.line}:{d.column} {d.code} {d.message}")
sys.exit(0 if result.ok else 1)
