# Assessment Screenshot Checklist

Capture genuine screenshots from the running application with fictional sample data. Keep request IDs and visible messages readable. Do not edit screenshots to imply a real external action.

| # | Evidence to capture | Suggested state / navigation | What the screenshot should prove |
|---|---|---|---|
| 1 | Application running successfully | Dashboard page after `streamlit run app.py` | Project title, dashboard layout, and app startup |
| 2 | Records stored or loaded from SQLite | Records & Audit page with a selected request lifecycle | Request, approval, action log, and simulated local record are persisted and retrievable |
| 3 | Main feature with sample input | Submit Action Request after entering a fictional email-draft request | User input is accepted and the main request feature works |
| 4 | Output / execution result | Email draft output and, separately if possible, an approved local ticket result | Draft is labeled mock and unsent; ticket is labeled simulated local storage |
| 5 | Invalid input blocked | Submit an out-of-scope request, e.g. “Tell me a joke about pizza” | Validation blocks the request and gives a user-facing message |
| 6 | Risk classification and approval requirement | Submitted IT ticket, then Human Approval Queue | High-risk rationale and pending approval state appear before execution |
| 7 | Audit log and simulated failure | Approved ticket with “Simulate a tool failure (demo only)” selected, after execution | Honest failure message and `FAILED:` audit row; no ticket is created |
| 8 | Rejection prevents execution (recommended) | Rejected ticket lifecycle in Records & Audit | Rejected status and absence of execution record |

Eight source images are present in `screenshots/` and have been inserted in `Safe_Campus_Action_Agent_Final_Report.docx`. Review showed these evidence limits:

| File | What the image actually shows | Evidence status |
|---|---|---|
| `01_dashboard.jpeg` | Dashboard counts and recent requests | Suitable for dashboard evidence |
| `02_email_draft.jpeg` | Low-risk mock draft, marked unsent | Suitable, but a body line is clipped at the right edge |
| `03_request_records.jpeg` | Request rows, one approval decision, and a failed audit result | Suitable for stored records; long details are clipped and the audit row's request ID is not visible |
| `04_pending_approval.jpeg` | High-risk ticket with proposed action and awaiting-approval state | Suitable for approval-gate evidence; the reviewer decision is not shown |
| `05_approved_execution.jpeg` | Successful simulated local ticket result and reference | Suitable for simulated execution evidence |
| `06_blocked_input.jpeg` | An unrelated headlines query entered before submission | Shows attempted input only; it does not show that validation blocked it |
| `07_rejected_request.jpeg` | Validation error stating request details do not match a supported campus action | Shows an input-validation error, not a rejected approval |
| `08_simulated_failure.jpeg` | Approved request with simulated failure selected and a failure message | Shows the failure UI; the audit row and absence of a ticket are not visible in this image |

Still capture a genuine rejected high-risk request lifecycle with no execution/ticket record. For stronger evidence, capture the out-of-scope input and its validation response together, recapture the clipped email/records views if possible, and show the failed request's audit entry alongside its request ID. Confirm the names visible in the supplied screenshots are approved demonstration data before submission. No screenshot should imply real external delivery or campus-system integration.
