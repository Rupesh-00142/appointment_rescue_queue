"""Appointment Rescue Queue: python app.py  (add --serve for dashboard)"""
import csv, html, json, subprocess, sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from stubs import ROOT, calendar_list_events, vomyra_mcp, sheet_upsert

DEMO_NOW = datetime.fromisoformat("2026-12-10T09:00:00+05:30")  # fixed clock: repeatable demo

def block_reason(event, now):
    if event["status"] != "confirmed":
        return "event is " + event["status"]
    if datetime.fromisoformat(event["start"]["dateTime"]) <= now:
        return "stale: start time has passed"
    return None

def run(events=None, now=DEMO_NOW, out=ROOT / "output"):
    results = []
    for e in events if events is not None else calendar_list_events():
        p = e["extendedProperties"]["private"]
        r = {"event_id": e["id"], "name": p["name"], "title": e["summary"],
             "start": e["start"]["dateTime"], "call_id": "", "status": "", "note": ""}
        results.append(r)
        reason = block_reason(e, now)          # guard runs BEFORE any voice step
        if reason:
            r.update(status="blocked", note=reason)
            continue
        message = f"Namaste {p['name']}, reminder: {e['summary']} at {r['start']}. Confirm or reschedule?"
        try:
            res = vomyra_mcp({"jsonrpc": "2.0", "id": e["id"], "method": "tools/call", "params": {
            "name": "prepare_reminder_call", "arguments": {
                "event_id": e["id"], "message": message, "sim_reply": p["simReply"]}}})["result"]
        except (RuntimeError, subprocess.SubprocessError) as error:
            r.update(status="failed: sent to human", note=str(error))
            sheet_upsert(out / "callback_tasks.csv", "task_id", {
                "task_id": "task_" + e["id"], "owner": "Front desk (human)",
                "action": f"Call {p['name']} manually: reminder failed", "call_id": "", "state": "open"})
            continue
        r.update(call_id=res["call_id"], note=message, status="confirmed")
        sheet_upsert(out / "reminders.csv", "event_id", {
            "event_id": e["id"], "call_id": res["call_id"], "message": message})
        if res["reply"] == "reschedule":
            r["status"] = "reschedule requested"
            sheet_upsert(out / "reschedules.csv", "event_id", {
                "event_id": e["id"], "call_id": res["call_id"], "old_time": r["start"],
                "requested_time": p["newTime"], "state": "simulated"})
            sheet_upsert(out / "callback_tasks.csv", "task_id", {
                "task_id": "task_" + e["id"], "owner": "Front desk (human)",
                "action": f"Call {p['name']} to confirm {p['newTime']}",
                "call_id": res["call_id"], "state": "open"})
    out.mkdir(parents=True, exist_ok=True)
    (out / "run_log.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results

def sheet_view(name, folder="output"):
    path = ROOT / folder / name
    if not path.exists():
        return ""
    with path.open(newline="", encoding="utf-8") as f:
        data = list(csv.reader(f))
    body = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in row) + "</tr>" for row in data)
    return f"<h2>{name}</h2><div><table>{body}</table></div>"

def failure_demo(out=ROOT / "output_failure"):
    events = calendar_list_events()
    events[1]["extendedProperties"]["private"]["simReply"] = "fail"
    return run(events, out=out)

def page(results, folder="output"):
    rows = "".join(
        f"<tr class='{html.escape(r['status'].split()[0].rstrip(':'))}'>" + "".join(
            f"<td>{html.escape(r[k])}</td>" for k in ("name", "title", "start", "status", "call_id", "note"))
        + "</tr>" for r in results)
    return f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Appointment Rescue Queue</title><style>
body{{font:16px/1.5 system-ui,sans-serif;margin:2rem;background:#f3f7f6;color:#12302b}}
div{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;background:#fff}}
td,th{{padding:.7rem;border-bottom:1px solid #d5e3e0;text-align:left;vertical-align:top}}
tr td:first-child{{border-left:6px solid #2a8c6a}}tr.reschedule td:first-child{{border-color:#d28a12}}
tr.failed td:first-child,tr.blocked td:first-child{{border-color:#b3352c}}tr.blocked{{background:#fdf0ee}}</style>
<h1>Appointment Rescue Queue</h1><p>Simulation only. No real calls are made. Demo time: {DEMO_NOW:%d %b %Y, %H:%M} IST.</p>
<div><table><tr><th>Person</th><th>Appointment</th><th>Time</th><th>Status</th><th>Simulated call ID</th><th>Reminder or reason</th></tr>{rows}</table></div>{sheet_view("reschedules.csv", folder)}{sheet_view("callback_tasks.csv", folder)}"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = page(run()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    for r in (failure_demo() if "--fail" in sys.argv else run()):
        print(f"{r['event_id']} | {r['status']:20} | {r['call_id'] or '-':18} | {r['name']}")
    if "--serve" in sys.argv:
        print("Dashboard: http://127.0.0.1:8000  (Ctrl+C to stop)")
        HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
