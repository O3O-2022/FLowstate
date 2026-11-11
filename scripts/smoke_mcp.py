"""Start the MCP server over stdio like Claude does and call one tool.

Usage: uv run python scripts/smoke_mcp.py [tool_name] [json_args]
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
tool = sys.argv[1] if len(sys.argv) > 1 else "fl_ping"
args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}

proc = subprocess.Popen(
    ["uv", "--directory", str(ROOT), "run", "flowstate"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")


def send(obj):
    proc.stdin.write(json.dumps(obj) + "\n")
    proc.stdin.flush()


def recv():
    return json.loads(proc.stdout.readline())


send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "smoke", "version": "1"}}})
print("server:", recv()["result"]["serverInfo"])
send({"jsonrpc": "2.0", "method": "notifications/initialized"})
send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
print("tools:", len(recv()["result"]["tools"]))
send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
      "params": {"name": tool, "arguments": args}})
print(json.dumps(recv().get("result"), ensure_ascii=False)[:1500])
proc.stdin.close()
proc.wait(timeout=10)
