"""python examples/check.py [project-dir]"""
import sys

from zap_sdk import ZapClient

zap = ZapClient()  # binary from PATH; pass binary= to override
print(zap.version())
result = zap.check(sys.argv[1] if len(sys.argv) > 1 else ".")
if result.ok:
    print("ok:", result.project)
else:
    for d in result.diagnostics:
        print(f"{d.file}:{d.line}:{d.column} {d.code} {d.message}")
sys.exit(0 if result.ok else 1)
