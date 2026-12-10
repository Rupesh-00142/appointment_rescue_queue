# Appointment Rescue Queue
Python 3.10+. No installs, internet or credentials. All data is fake.

## Install
Install Python 3.10+ from python.org, extract the ZIP, open a terminal in the `rescue` folder. No pip packages.

## Run
    python app.py --fail     # failure case (writes output_failure/)
    python app.py            # run the workflow
    python app.py --serve    # dashboard: http://127.0.0.1:8000
    python -m unittest -v    # 4 tests

## Expected output
    evt_101 | reschedule requested | sim_call_22812747  | Asha (fake)
    evt_102 | confirmed            | sim_call_cb416790  | Ravi (fake)
    evt_099 | blocked              | -                  | Meena (fake)

| File in output/ | Expected rows |
|---|---|
| reminders.csv | 2 (evt_101, evt_102) |
| reschedules.csv | 1 (evt_101) |
| callback_tasks.csv | 1 (owner: Front desk (human), open) |
| run_log.json | 3 (includes the blocked reason) |

## Requirements
| Requirement | Where |
|---|---|
| Read fake Calendar appointments | fixtures/calendar.json |
| Prepare reminder | app.py, reminders.csv |
| Record reschedule in Sheet | reschedules.csv |
| Human-owned callback task | callback_tasks.csv |
| Block stale event | app.py block_reason() |
| Keep simulated call ID | all CSVs, run_log.json |
| API/MCP voice step | stubs.py (client), mcp_stub.py (server) |
| Connected tool | Calendar-format input, Sheet-style CSV result (local stubs) |

## Limits
Calendar and Sheets are local file stubs, not live Google connections. mcp_stub.py is a minimal MCP stdio server; its tool schema is assumed, not Vomyra's official one.

## Fake input
| ID | Person | Time (IST) | Simulated reply |
|---|---|---|---|
| evt_101 | Asha | 11 Dec 2026 10:00 | reschedule to 14 Dec 16:00 |
| evt_102 | Ravi | 11 Dec 2026 12:30 | confirm |
| evt_099 | Meena | 1 Dec 2026 11:00 | stale, never called |

## Failure case
`python app.py --fail` makes the voice step fail for Ravi: status `failed: sent to human`, no call ID, a manual callback task. output_failure/callback_tasks.csv then has 2 rows. The normal run still creates exactly one.

## Demo plan (60-75 minutes)
| Minutes | Show |
|---|---|
| 0-10 | Problem and flow |
| 10-20 | Fake input (fixtures/calendar.json) |
| 20-35 | python app.py and the output CSVs |
| 35-45 | Dashboard |
| 45-55 | Stale block and --fail |
| 55-65 | Tests and MCP code |
| 65-75 | Limits and questions |

## Submission
Format: ZIP  
Expected submission date: 10 December 2026