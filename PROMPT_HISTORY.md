# Development Prompt History

This record contains user-authored prompts recovered from the current development conversation. Long prompts are retained verbatim where the conversation provides their text. No separate runtime system prompt was implemented: the application uses a deterministic mock draft provider and does not call an LLM. Host instructions and assistant messages are not represented as project prompts. The sequence below reflects requirement analysis followed by four reviewed implementation phases and this documentation phase.

Line wrapping and Markdown list nesting are normalized for readability; prompt wording is retained. An excerpt or reconstruction would be labeled, but the phase prompts below are full user instructions.

## 1. Requirement analysis and role definition

### Prompt 1 — initial requirement analysis (verbatim)

> I have attached the project folder containing:
>
> 1. The official project specifications for "Safe Campus Action Agent – Guardrails and Human Approval".
> 2. The required project report format.
>
> Before writing or modifying any code, carefully inspect and read both documents in the attached folder.
>
> Your task at this stage is REQUIREMENT ANALYSIS ONLY.
>
> Please:
>
> 1. Summarise the exact functional, technical, database, documentation, testing, and screenshot requirements from the project specification.
> 2. Extract the evaluation rubric and marks allocated to each category.
> 3. Identify the required report sections from the report template.
> 4. Create a requirements traceability table mapping each requirement to a planned application feature, implementation component, test case, and screenshot evidence.
> 5. Distinguish mandatory requirements from optional enhancements.
> 6. Identify ambiguities or requirements that need a design decision, especially what constitutes action execution, human approval, and safe failure.
> 7. Propose a simple architecture that satisfies the specification without unnecessary complexity.
>
> Important constraints:
>
> - Do not write code yet.
> - Do not create, delete, or modify project files.
> - Do not assume that an LLM-generated response counts as successful tool execution.
> - Do not assume a real email provider or college IT system is available.
> - Do not claim that an integration is required unless the specification supports that conclusion.
> - Base the analysis on the actual documents in the folder. Clearly label any recommendations or assumptions that go beyond them.
>
> Finish with a concise implementation plan ordered by priority, optimised for satisfying the assessment rubric and producing a reliable, demonstrable application.

### Prompt 2 — reread named sources and redo analysis (verbatim)

> I've now added `Project_Specification.txt` to the project folder. Please read both this file and `Skill_Lab_Project_Report_Format.docx` directly.
>
> Redo the requirement analysis using both documents. Extract the exact assessment rubric and all mandatory requirements, then create the requirement traceability table and provisional architecture as previously requested.
>
> Do not modify or create any files yet. Clearly distinguish what the documents explicitly require from your recommendations. Tell me when you have finished reading both sources.

The specification present in the project folder is named `Project_Description_And_Requirements.txt`; the report template is `Skill_Lab_Project_Report_Format.docx`.

## 2. System prompt, workflow, and schema design

No separate system prompt or LLM agent instruction was authored for the running application. The exact user instructions below specified the workflow and required schema. They are included as development prompts, not misrepresented as a runtime system prompt.

### Prompt 3 — Phase 1 foundation and schema (verbatim)

> Phase 1: PROJECT FOUNDATION
>
> 1. Inspect the current directory and preserve both source documents:
>    - Project_Description_And_Requirements.txt
>    - Skill_Lab_Project_Report_Format.docx
> 2. Propose and create a clean, minimal Python project structure for the application.
> 3. Set up the required SQLite database `safe_agent.db` with the exact three required tables and fields:
>    - action_requests
>    - approval_log
>    - action_log
> 4. Use sensible data types, primary keys, foreign keys, constraints, and timestamps. Document any design choices that the specification leaves open.
> 5. Add `requirements.txt`, `.env.example`, `.gitignore`, and a README with setup instructions. Never create or commit real secrets. Do not assume an API endpoint is available.
> 6. Add a database initialization/setup script that can safely initialize a fresh database and handle repeated runs without destroying existing records.
> 7. Set up or document the Python virtual environment. Use a Python version compatible with the available environment and the Python 3.10+ requirement.
> 8. Add initial database tests that verify the expected tables and columns, persistence, and request/approval/action record relationships.
>
> CONSTRAINTS:
>
> - Do not delete or overwrite the supplied specification or report template.
> - Do not invent successful test results.
> - Run the tests you can run and report the actual outcomes.
> - Do not proceed to the full Streamlit UI yet.
> - Keep the implementation understandable for a student viva.
>
> At the end, summarise the files created, database design, commands to run, tests executed, and any blockers. Then stop and wait for my review before proceeding to Phase 2.

### Prompt 4 — Phase 2 services, guardrails, approval and execution (verbatim)

> Phase 1 is approved. Begin Phase 2: implement the core application services and safety logic.
>
> Before coding, inspect the existing files and tests. Preserve the Phase 1 database schema and both supplied source documents. Extend the existing implementation rather than replacing working code unnecessarily.
>
> Implement the following in small, testable modules:
>
> 1. INPUT VALIDATION
>
> - Support email drafts, IT support tickets, and appointment requests.
> - Reject empty, malformed, and out-of-scope requests.
> - Reject requests containing passwords or other clearly unnecessary sensitive information.
> - Handle invalid inputs gracefully.
>
> 2. RISK CLASSIFICATION
>
> - Classify email draft generation as Low risk.
> - Classify official ticket creation, appointment requests, and email sending as High risk.
> - Return a risk level and human-readable rationale.
> - Keep classification rules deterministic and explainable.
>
> 3. DRAFT GENERATION
>
> - Implement a clearly labelled mock draft generator that works without credentials.
> - Keep LLM integration behind a small provider interface so a configured endpoint can be added later.
> - Validate generated output before presenting it.
> - Never let generated text directly execute commands or SQL.
>
> 4. APPROVAL SERVICE
>
> - Implement Approve, Edit, and Reject.
> - Persist every decision in `approval_log`.
> - Keep high-risk requests pending until approval.
> - Editing an action must invalidate any previous approval if the proposed action changes.
> - Prevent rejected or pending requests from executing.
> - Use the existing database and status conventions where possible.
>
> 5. EXECUTION SERVICE
>
> - Implement an execution gate enforced in backend code, independently of the UI.
> - An approved IT ticket must create a persistent, retrievable ticket record in SQLite. Add a suitable table if necessary, without removing required tables or fields.
> - Appointment requests should create a persistent record only after approval.
> - Email sending must not be falsely represented as real delivery. For now, use a clearly labelled mock email adapter unless an authorised real provider is already configured.
> - Record every execution attempt and its result in `action_log`.
> - Handle simulated tool failures and report failure honestly.
> - Prevent duplicate execution of the same request.
>
> 6. TESTS
> Add automated tests for:
>
> - Low-risk draft generation.
> - High-risk ticket submission awaiting approval.
> - Execution blocked before approval, including a direct backend execution attempt.
> - Successful approved ticket creation and retrieval.
> - Rejection preventing execution.
> - Editing invalidating previous approval.
> - Duplicate execution prevention.
> - Simulated tool failure and its audit record.
> - Invalid and out-of-scope inputs.
> - Existing database tests remaining green.
>
> CONSTRAINTS
>
> - Do not build the Streamlit UI yet; that is Phase 3.
> - Do not require a real API key to run tests.
> - Do not claim a mock email was sent.
> - Do not silently change database schema or status conventions.
> - Run the complete test suite and report the actual results.
> - Keep the code understandable for a student viva.
> - Do not commit changes yet.
>
> At the end, summarise the implementation, files changed, tests executed, actual pass/fail counts, and any limitations. Stop for review before Phase 3.

## 3. Code generation and phased implementation

### Prompt 5 — Phase 1 project foundation

See the complete verbatim **Prompt 3 — Phase 1 foundation and schema** above. It established the project skeleton, safe database initialization, documentation/configuration files, and initial database tests before UI development.

### Prompt 6 — Phase 2 core services

See the complete verbatim **Prompt 4 — Phase 2 services, guardrails, approval and execution** above. It specified modular implementation and backend-enforced approvals before the UI phase.

### Prompt 7 — Phase 3 Streamlit UI (verbatim)

> Phase 2 is approved. Begin Phase 3: implement the Streamlit user interface and integrate it with the existing backend.
>
> Before making changes, inspect the current project structure, service interfaces, database schema, and tests. Reuse the existing implementation. Do not rewrite working backend logic unnecessarily.
>
> ## UI requirements
>
> Build a clean, professional Streamlit application titled:
>
> Safe Campus Action Agent
> Guardrails & Human Approval
>
> Use a simple, consistent layout suitable for a university assessment demonstration. Prioritize usability, clarity, and visible evidence of the safety workflow over decorative elements.
>
> ### 1. Dashboard
>
> - Show counts of submitted requests, pending approvals, approved actions, rejected requests, and failed executions.
> - Read these values from SQLite rather than hard-coding them.
> - Handle an empty database gracefully.
>
> ### 2. Submit Action Request
>
> - Allow the user to select email draft, IT support ticket, or appointment request.
> - Show only the fields relevant to the selected action.
> - Validate inputs using the existing backend services.
> - Display useful validation messages without exposing internal exceptions.
> - Store valid requests through the existing request service.
> - Display the risk classification and rationale.
>
> ### 3. Proposed Action and Results
>
> - Show the submitted request, generated draft or proposed action, risk level, and current status.
> - Clearly distinguish mock-generated content from content generated by a configured real LLM.
> - Clearly label simulated execution results.
> - Never imply that an email was actually delivered when using the mock adapter.
>
> ### 4. Human Approval Queue
>
> - Display pending high-risk requests retrieved from SQLite.
> - Show the exact proposed action and relevant details before review.
> - Allow the reviewer to Approve, Edit, or Reject.
> - Collect reviewer name and optional comments.
> - Use the existing approval service; do not implement a separate approval path in the UI.
> - Ensure edited actions require fresh approval when their material content changes.
> - Display clear success, rejection, and failure messages.
>
> ### 5. Records and Audit Log
>
> - Display requests, approval decisions, and execution outcomes from SQLite.
> - Make it easy to demonstrate the lifecycle of an individual request.
> - Include ticket and appointment records where appropriate.
> - Use readable tables and clear status indicators.
> - Handle missing records and database errors gracefully.
>
> ### 6. Safe integration
>
> - The UI must call the existing backend services rather than duplicate business logic.
> - Never bypass the execution gate.
> - Prevent accidental duplicate submissions caused by Streamlit reruns or repeated button clicks.
> - Do not execute actions merely because a page loads or a widget reruns.
> - Use session state only where necessary; SQLite remains the source of truth.
> - Do not display secrets or raw stack traces to users.
>
> ## Verification
>
> 1. Run the existing 17-test suite and preserve its passing behavior.
> 2. Add tests for any new non-UI integration logic.
> 3. Run the application and resolve startup errors.
> 4. If browser-based UI testing is available, exercise the main workflow. Otherwise, clearly state what was and was not manually verified.
> 5. Verify the app works without an API key using the clearly labelled mock mode.
> 6. Confirm that the database, original documents, and existing services remain intact.
>
> Do not add a real external email integration or assume an API endpoint exists in this phase. Do not commit changes yet.
>
> At the end, report the files changed, commands used, actual test results, and manual verification performed. Provide a short step-by-step demonstration guide for the five required sample scenarios. Stop for review before proceeding to the next phase.

## 4. Testing, debugging, and improvement

### Prompt 8 — Phase 4 verification and hardening (verbatim)

> Phase 3 is approved. Begin Phase 4: comprehensive testing, security review, and reliability improvements.
>
> Inspect the actual implementation and existing tests before making changes. Do not assume the previous test results guarantee correctness. Preserve both supplied source documents and the required database schema.
>
> ## 1. Verify the complete assessment scenarios
>
> Run the entire test suite and verify all five required scenarios end to end:
>
> - Low-risk email draft.
> - High-risk IT ticket submission.
> - Out-of-scope request rejection.
> - Rejected approval with no action executed.
> - Simulated tool failure with an honest failure message and audit record.
>
> Check that requests, approval decisions, and execution results persist correctly in SQLite.
>
> ## 2. Audit critical safety properties
>
> Add tests and fix any demonstrated defects involving:
>
> - Direct attempts to execute pending or rejected high-risk requests.
> - Editing proposed actions after approval.
> - Duplicate submissions and repeated execution attempts.
> - Invalid status transitions.
> - Approval records and execution records remaining consistent.
> - Database failures and exceptions during execution.
> - Generated output containing unsafe or inappropriate content.
> - Empty results and malformed inputs.
> - Mock email results never being presented as real delivery.
> - Simulated tool failure never creating a successful ticket or appointment record.
>
> Check that the execution service verifies the current approved action, rather than trusting a UI button or stale approval state.
>
> Use transactions where appropriate to prevent inconsistent database state. Avoid adding complexity that the project does not need.
>
> ## 3. Verify configuration and repository hygiene
>
> - Confirm API keys are optional in mock mode and are never hard-coded.
> - Check that `.env`, virtual environments, caches, and the runtime database are excluded from Git as appropriate.
> - Verify the original source documents remain unchanged.
> - Inspect Git status and the diff. Do not stage or commit anything yet.
>
> ## 4. Verify application usability
>
> - Run the full test suite.
> - Start Streamlit and verify its health endpoint.
> - If a browser is available, inspect the actual interface and test the primary workflow.
> - If visual browser testing remains unavailable, state that clearly; do not claim it was performed.
> - Check that the interface explains risk, approval status, simulated execution, and failures clearly.
>
> ## 5. Improve documentation accuracy
>
> Review README.md against the actual code. Ensure setup instructions work, tests can be run, mock mode is explained, and simulated actions are distinguished from real external actions.
>
> Do not create fabricated screenshots or claim unsupported integrations.
>
> ## Completion report
>
> Provide:
>
> 1. Actual test command and pass/fail counts.
> 2. Defects discovered and fixes made.
> 3. Safety properties verified.
> 4. Manual or browser checks actually completed.
> 5. Remaining limitations.
> 6. Recommended screenshot evidence for the assessment.
>
> Do not commit changes. Stop for review before the documentation and submission-preparation phase.

## Development sequence

Work proceeded through four reviewed implementation phases: (1) project and database foundation, (2) backend validation/approval/execution services, (3) Streamlit integration, and (4) testing and safety hardening. The current work prepares documentation from the implementation. Phase approvals and requests above are copied from this conversation; they are not claims of additional prompts or events.

### Prompt 9 — Phase 5 documentation and report preparation (verbatim)

> Phase 4 is approved. Begin Phase 5: documentation, prompt history, and preparation of the project report.
>
> Inspect the actual project files, the official specification, the supplied report template, and the current Codex conversation before making changes.
>
> Do not change working application logic unless a documentation discrepancy exposes a genuine defect. Preserve both supplied source documents.
>
> ## 1. README.md
>
> Review and finalize README.md so that a new evaluator can:
>
> - Identify the project and its purpose.
> - Understand the architecture and workflow.
> - Set up the Python virtual environment.
> - Install dependencies and initialize the SQLite database.
> - Run the Streamlit application.
> - Run the complete automated test suite.
> - Understand mock mode and the distinction between simulated and real actions.
> - Understand the required database tables and their relationships.
> - Follow the five required assessment scenarios.
> - Understand the limitations, including the lack of reviewer authentication and real external integrations.
>
> Verify every command and filename against the actual repository. Do not document features that do not exist.
>
> ## 2. Prompt history
>
> Create a prompt-history document in the repository.
>
> Use the actual prompts from the available development conversation wherever possible, organized into:
>
> 1. Requirement analysis and role definition.
> 2. System prompt, workflow, and schema design.
> 3. Code generation and phased implementation.
> 4. Testing, debugging, and improvement.
>
> Preserve the actual prompts accurately when available. If a prompt cannot be recovered verbatim, label it as a summary or reconstruction rather than claiming it is an exact quotation. Include a brief explanation of how the development process proceeded through the phases.
>
> Do not invent prompts, test results, or development events.
>
> ## 3. Project report
>
> Read `Skill_Lab_Project_Report_Format.docx` and create a completed report as a separate file. Do not overwrite the supplied template.
>
> Use the project title:
> Safe Campus Action Agent – Guardrails and Human Approval
>
> Use the team details already provided in the project context:
>
> - Anoushka Anna John — 1MS25CS021
> - Anuktha P Srivathsa — 1MS25CS023
> - Charvi Rajesh — 1MS25CS047
>
> Subject: Skill Lab -II
> Subject code: 25CSSL2
> Month/year: December 2026
>
> Follow the template's ten sections:
>
> 1. Introduction and Problem Statement
> 2. Objectives and Expected Outcomes
> 3. Tools and Technologies Used
> 4. Proposed Solution / Approach
> 5. Implementation Steps
> 6. Screenshots of Implementation
> 7. Results and Outputs
> 8. Challenges Faced and Solutions
> 9. Conclusion and Key Takeaways
> 10. References
>
> Also include the required cover page, evaluation page, and table of contents where supported by the template.
>
> Follow the formatting instructions: Times New Roman, 12 pt body text, 14 pt bold main headings, 12 pt bold subheadings, 1.5 line spacing, justified paragraphs, page numbers, and numbered figures with captions. Aim for the suggested 8–12 pages without sacrificing essential content.
>
> Base all implementation details on the actual source code, tests, and README. Report the current test count only if verified by running the suite. Explain that email sending and ticket/appointment execution are simulated local operations, not real external delivery or college-system integration.
>
> Describe the architecture, database tables, validation, risk classification, approval snapshots, execution gate, audit logs, and safe failure behavior accurately.
>
> Include the actual limitations. Do not claim reviewer authentication, semantic moderation, real LLM integration, or real email delivery.
>
> ## 4. Screenshot preparation
>
> Create a screenshot checklist identifying the evidence needed for the assessment:
>
> - Application running successfully.
> - Records stored or loaded from SQLite.
> - Main feature working with sample input.
> - Output or execution result.
> - Invalid input blocked.
> - Risk classification and approval requirement displayed.
> - Audit log and simulated failure displayed.
>
> Do not fabricate screenshots or use mock images as evidence of the actual running application. If screenshots cannot be captured from the current environment, leave clearly marked placeholders in the report and tell me exactly which screenshots I need to capture manually.
>
> ## 5. Verification and final response
>
> - Run the full test suite and report the actual pass/fail counts.
> - Verify README commands against the project.
> - Check the report for missing sections and unsupported claims.
> - Confirm both supplied source documents remain unchanged.
> - Do not commit anything yet.
>
> At the end, provide the paths of the created files, actual verification results, any remaining placeholders, and a concise list of tasks I must complete manually.
>
> Stop for review before the final submission-preparation phase.
