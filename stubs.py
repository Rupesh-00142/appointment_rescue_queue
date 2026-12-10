"""Local stand-ins for Calendar, Vomyra (MCP-style) and Sheets. No network."""
import csv, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent

def calendar_list_events(path=ROOT / "fixtures/calendar.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))["items"]

def vomyra_mcp(request):
    """MCP client: starts mcp_stub.py, does the handshake, then sends tools/call."""
    msgs = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
                "protocolVersion": "2025-06-18", "capabilities": {},
                "clientInfo": {"name": "rescue-queue", "version": "1.0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"}, request]
    done = subprocess.run([sys.executable, str(ROOT / "mcp_stub.py")], capture_output=True, text=True,
                          input="".join(json.dumps(m) + "\n" for m in msgs), check=True, timeout=10)
    reply = json.loads(done.stdout.splitlines()[-1])
    result = reply["result"]
    if result.get("isError"):
        raise RuntimeError(result["content"][0]["text"])
    return {"id": reply["id"], "result": result["structuredContent"]}

def sheet_upsert(path, key, row):
    """CSV 'sheet'; same key is replaced, so re-runs never duplicate rows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    if path.exists():
        with path.open(newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r[key] != row[key]]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        w.writeheader()
        w.writerows(rows + [row])
