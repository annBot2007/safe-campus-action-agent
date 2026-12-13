# Safe Campus Action Agent

The project demonstrates a campus request workflow with validation, deterministic risk classification, human approval, a backend execution gate, SQLite persistence, and an audit trail. The approval service snapshots the reviewed action so execution can reject stale or altered approvals.

## Architecture and workflow

`app.py` is the Streamlit presentation layer. It calls Python services in `src/safe_campus_agent/`; services validate, classify, persist, approve, and execute requests. `database.py` initializes SQLite, while `queries.py` supplies read-only dashboard and lifecycle data. The UI does not contain a separate approval or execution path.

```text
Streamlit UI -> validation -> risk classification -> action_requests
                                     |                    |
                          low-risk email draft      high-risk queue
                          (mock, display only)      -> approval_log + snapshot
                                                           |
                                                  backend execution gate
                                                           |
                                        tickets / appointments / mock email
                                                           |
                                              action_log audit result
```

High-risk requests remain `pending_approval` until a reviewer decision. Execution is a separate explicit action. The backend checks current status and compares the proposed action with the latest approval snapshot before creating a local record.

## Requirements

- Python 3.10 or newer (the available environment reports Python 3.13)
- A Python virtual environment
- Git
- GitHub is the expected repository host for submission
- No API endpoint or key is required. Drafts use a clearly labeled deterministic mock provider; the provider protocol is the future LLM integration boundary.

## Setup (Windows PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts/init_db.py
streamlit run app.py
```

The database is created as `safe_agent.db` in the project root. Initialization uses `CREATE TABLE IF NOT EXISTS` and preserves existing rows. The database file is ignored by Git so runtime data is not accidentally committed.

To leave the virtual environment, run `deactivate`.

## Run automated tests

```powershell
python -m unittest discover -s tests -v
```

The dashboard, approval queue, and audit views read from SQLite. A session-specific form token is persisted in `submission_keys` so a repeated Streamlit submission with the same token reuses the original request. Execution remains an explicit button action and is protected by the backend execution service. Set `SAFE_AGENT_DB_PATH` to use a different database file, for example for isolated local testing.

## Five assessment scenarios

Use fictional sample data. Start the app with `streamlit run app.py`, then use the sidebar pages below:

1. **Low-risk email draft:** On **Submit Action Request**, keep **Email draft**, enter a sample requester, a subject/purpose, and a short message. Submit. Confirm the Low-risk rationale and `MOCK DRAFT MODE` label. The draft is not sent.
2. **High-risk IT ticket:** Submit an IT support ticket such as “Campus Wi-Fi network issue in the library.” Confirm **High** risk and **Awaiting approval**. In **Human Approval Queue**, approve it with a reviewer name. In **Records & Audit**, explicitly execute the approved request and inspect the simulated local ticket.
3. **Out-of-scope rejection:** Submit unrelated content, for example “Tell me a joke about pizza,” as an email draft. Confirm validation blocks it and no valid action is created.
4. **Rejected approval:** Submit another IT ticket. In **Human Approval Queue**, reject it. Confirm **Records & Audit** shows the rejected lifecycle and there is no ticket record. A direct backend execution attempt is also blocked.
5. **Simulated tool failure:** Submit and approve a fresh ticket. In **Records & Audit**, select **Simulate a tool failure (demo only)** and explicitly execute. Confirm the failure message and `FAILED:` audit row, and confirm no ticket was created.

The current UI does not expose `email_send` in its request form; the backend includes a mock-only email adapter for service-level demonstration. It records that no email was sent.

## Service and safety behavior

- Supported actions are `email_draft`, `ticket`, `appointment`, and `email_send`.
- Email drafts are Low risk and generated in `MOCK DRAFT MODE`. Draft text is validated as display-only plain text; it is never executed as SQL or a command.
- Draft output checks reject recognized credentials, SQL/shell-like commands, active HTML, and a small set of obvious profanity. These deterministic checks are not full semantic content moderation.
- Tickets, appointments, and email sends are High risk and stay `pending_approval` until an approval decision changes their status.
- Approved ticket and appointment actions create retrievable local SQLite records. These are simulated campus records, not connected college systems.
- Email sending uses a mock-only result that explicitly says no email was sent.
- Execution checks both the current `approved` status and a matching approval snapshot. A changed action returns to `pending_approval` and must be reviewed again.
- Existing approved requests created before approval snapshots were added are returned to `pending_approval` on their next execution attempt, so they can receive a fresh review.
- Every execution attempt for an existing request is appended to `action_log` when SQLite can accept the audit write. If the database rejects the action or audit write, the transaction rolls back and the service does not claim success.
- Editing changed request content or action type invalidates prior approval and returns high-risk requests to `pending_approval`.
- Use **Simulate a tool failure (demo only)** on an approved action to demonstrate an audited failure without creating a ticket or appointment.

## Database design choices

The three specification-required tables and fields are:

| Table | Required columns | Relationship |
|---|---|---|
| `action_requests` | `request_id`, `requester_name`, `action_type`, `request_details`, `status`, `created_at` | Parent request record |
| `approval_log` | `approval_id`, `request_id`, `reviewer`, `decision`, `comments`, `decision_time` | `request_id` references `action_requests.request_id` |
| `action_log` | `action_id`, `request_id`, `action_result`, `executed_at` | `request_id` references `action_requests.request_id` |

The required columns are retained. Implementation types and constraints are described below; timestamps use UTC text. The schema is defined in `src/safe_campus_agent/database.py`.

- IDs are SQLite `INTEGER PRIMARY KEY AUTOINCREMENT` values.
- Timestamps are UTC ISO-like text values generated by SQLite, avoiding extra dependencies.
- `approval_log.request_id` and `action_log.request_id` reference `action_requests.request_id`; foreign-key checks are enabled on connections.
- Deleting a request with audit records is restricted, preserving the audit trail.
- Decisions are stored as `approve`, `edit`, or `reject`; request statuses are constrained to the initial workflow vocabulary.
- Reviewer/requester names and action types are bounded non-empty strings; details and results cannot be blank.
- `comments` defaults to an empty string. Multiple approval rows are allowed so edit/review history can be retained.
- The spec does not provide field types, status vocabulary, timestamp format, or delete behavior; these are implementation choices and can be adjusted after review.
- The required tables and fields remain unchanged. Additive tables store tickets, appointments, submission idempotency keys, and action details captured at approval. Tickets and appointments permit at most one record per request. These extensions are created idempotently during database initialization and do not drop data.

Additional tables are `tickets`, `appointments`, `submission_keys`, and `approval_snapshots`. The first two hold one simulated local record per successfully executed request. The latter two support repeat-safe Streamlit submissions and comparison of the current action with the reviewed approval snapshot. They are implementation additions, not external integrations.

## Limitations

- There is no reviewer authentication or authorization; the reviewer name is entered for the assessment workflow and is not verified.
- The mock draft provider is deterministic. No real LLM endpoint is configured or required; `.env.example` only documents optional future configuration names.
- Tickets and appointments are simulated as local SQLite records. They do not connect to a college IT system, scheduling service, or external provider.
- Email sending is a mock-only outcome. No message is delivered.
- Input/output guardrails are deterministic pattern and keyword checks, not semantic moderation or a guarantee that all inappropriate content is detected.
- SQLite is a local demonstration database, not a multi-user production service.

## Repository safety

Copy `.env.example` to `.env` only if optional API configuration is later supplied. Do not place real secrets in source control. `.env`, virtual environments, and the local SQLite database are ignored by `.gitignore`.

## Project layout

```text
src/safe_campus_agent/   Python application package
scripts/init_db.py       Safe, repeatable database initialization
app.py                   Streamlit user interface
tests/                   Database and service safety tests
safe_agent.db            Local runtime database (created by setup)
PROMPT_HISTORY.md        Recovered development prompts and phase sequence
SCREENSHOT_CHECKLIST.md  Assessment evidence checklist
Safe_Campus_Action_Agent_Project_Report.docx  Completed report copy; template preserved
```

`requirements.txt` currently installs Streamlit; SQLite and `unittest` come from Python's standard library. No API key is needed for setup, application startup, or tests.
