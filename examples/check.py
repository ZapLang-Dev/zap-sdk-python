"""python examples/check.py [project-dir]"""
import sys

from zepa_sdk import ZepaClient

zepa = ZepaClient()  # binary from PATH; pass binary= to override
print(zepa.version())
result = zepa.check(sys.argv[1] if len(sys.argv) > 1 else ".")
if result.ok:
    print("ok:", result.project)
else:
    for d in result.diagnostics:
        print(f"{d.file}:{d.line}:{d.column} {d.code} {d.message}")
sys.exit(0 if result.ok else 1)
