import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from zepa_sdk import Tool, ToolRegistry
tools = ToolRegistry(grants=["fs.read:./data", "pure:"])
tools.define(Tool("read_note", lambda i: {"path": i["path"]},
                  input_schema={"path": "string"}, permission="fs.read"))
tools.define(Tool("write_note", lambda i: {"written": True},
                  input_schema={"path": "string", "content": "string"},
                  permission="fs.write"))
print(tools.call("read_note", {"path": "./data/n.txt"}, resource="./data/n.txt"))
print(tools.call("write_note", {"path": "./data/n.txt", "content": "x"}, resource="./data/n.txt"))
print(tools.audit)
