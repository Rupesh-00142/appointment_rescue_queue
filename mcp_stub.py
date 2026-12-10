"""Local Vomyra stand-in: a minimal MCP server over stdio. Never dials, no network."""
import hashlib, json, sys

TOOL = {"name": "prepare_reminder_call", "description": "Simulate a reminder call (assumed schema).",
        "inputSchema": {"type": "object", "required": ["event_id", "message", "sim_reply"],
                        "properties": {k: {"type": "string"} for k in ("event_id", "message", "sim_reply")}}}

def handle(method, params):
    if method == "initialize":
        return {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                "serverInfo": {"name": "vomyra-local-stub", "version": "1.0"}}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call" and params["name"] == TOOL["name"]:
        a = params["arguments"]
        if a["sim_reply"] == "fail":
            return {"isError": True, "content": [{"type": "text", "text": "simulated voice service failure"}]}
        data = {"call_id": "sim_call_" + hashlib.sha256(a["event_id"].encode()).hexdigest()[:8],
                "reply": a["sim_reply"], "simulated": True}
        return {"content": [{"type": "text", "text": json.dumps(data)}], "structuredContent": data}
    return None

for line in sys.stdin:
    req = json.loads(line)
    if "id" not in req:
        continue  # notification
    result = handle(req["method"], req.get("params", {}))
    reply = {"result": result} if result is not None else {"error": {"code": -32601, "message": "unknown"}}
    print(json.dumps({"jsonrpc": "2.0", "id": req["id"], **reply}), flush=True)
