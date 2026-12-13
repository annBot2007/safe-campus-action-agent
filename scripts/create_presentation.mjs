import fs from 'node:fs/promises';
import fsSync from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUTPUT_DIR = path.join(ROOT, 'presentation-output');
const OUTPUT = process.env.PRESENTATION_OUTPUT || path.join(OUTPUT_DIR, 'Safe_Campus_Action_Agent_Presentation.pptx');
const BUILD = path.join(ROOT, '.presentation-build');
const SCREEN = path.join(ROOT, 'screenshots');
const RUNTIME_ROOT = 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1210-742-0_26.1210.742.0_x64__3k8sg7r9htsxt/dependencies';
const SKILL_DIR = 'C:/Users/shali/.codex/plugins/cache/openai-primary-runtime/presentations/26.1210.11222/skills/Presentations';
const ARTIFACT_TOOL = process.env.ARTIFACT_TOOL_PATH || path.join(RUNTIME_ROOT, 'node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs');
const RUNTIME_PYTHON = process.env.PRESENTATION_PYTHON || path.join(RUNTIME_ROOT, 'python/python.exe');
process.env.RUNTIME_NODE_MODULES ||= path.join(RUNTIME_ROOT, 'node/node_modules');

if (await exists(OUTPUT)) throw new Error(`Refusing to overwrite existing output: ${OUTPUT}`);
await fs.mkdir(BUILD, { recursive: true });
await fs.mkdir(OUTPUT_DIR, { recursive: true });
const { Presentation, PresentationFile } = await import(pathToFileURL(ARTIFACT_TOOL).href);

const C = {
  bg: '#071827', panel: '#102B3B', panel2: '#163747', teal: '#35D0C4', tealDark: '#103C42',
  white: '#F5F8FA', muted: '#A8BBC7', line: '#31505F', amber: '#F1C66B', red: '#F28A91', green: '#84D8B0',
};
const FONT = 'Arial';
const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });

function addText(slide, text, x, y, w, h, opts = {}) {
  const s = slide.shapes.add({
    geometry: 'textbox', name: opts.name || `text-${slide.shapes.items.length}`,
    position: { left: x, top: y, width: w, height: h }, fill: 'none',
    line: { style: 'solid', fill: 'none', width: 0 },
  });
  s.text = text;
  s.text.insets = 0;
  s.text.style = {
    fontFamily: FONT, fontSize: `${opts.size ?? 17}pt`, color: opts.color || C.white,
    bold: !!opts.bold, italic: !!opts.italic, alignment: opts.align || 'left',
    verticalAlignment: opts.valign || 'middle',
  };
  return s;
}

function addRect(slide, x, y, w, h, fill, opts = {}) {
  return slide.shapes.add({
    geometry: opts.geometry || 'roundRect', name: opts.name || `shape-${slide.shapes.items.length}`,
    position: { left: x, top: y, width: w, height: h }, fill,
    line: { style: 'solid', fill: opts.stroke || 'none', width: opts.stroke ? 1 : 0 },
    borderRadius: opts.radius ?? 'rounded-xl',
  });
}

function addLine(slide, x1, y1, x2, y2, color = C.line, width = 2) {
  return slide.shapes.add({ geometry: 'line', position: { left: x1, top: y1, width: x2 - x1, height: y2 - y1 }, fill: 'none', line: { style: 'solid', fill: color, width } });
}

function addImage(slide, file, x, y, w, h, alt, crop) {
  const bytes = fsSync.readFileSync(path.join(SCREEN, file));
  const blob = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  return slide.images.add({ blob, contentType: 'image/jpeg', alt, fit: 'contain', ...(crop ? { crop } : {}), position: { left: x, top: y, width: w, height: h } });
}

function bodySlide(title, section, number) {
  const slide = deck.slides.add();
  slide.background.fill = C.bg;
  addText(slide, section.toUpperCase(), 64, 28, 700, 22, { size: 10, color: C.teal, bold: true });
  addText(slide, title, 64, 57, 1152, 52, { size: 30, bold: true, name: 'Slide title' });
  addLine(slide, 64, 122, 1216, 122, C.line, 1);
  addText(slide, 'SAFE CAMPUS ACTION AGENT  |  SKILL LAB II', 64, 682, 900, 18, { size: 9, color: C.muted });
  addText(slide, String(number).padStart(2, '0'), 1170, 678, 46, 24, { size: 11, color: C.teal, align: 'right' });
  return slide;
}

function panel(slide, title, body, x, y, w, h, options = {}) {
  addRect(slide, x, y, w, h, options.fill || C.panel, { stroke: options.stroke });
  addText(slide, title, x + 20, y + 16, w - 40, 30, { size: options.titleSize || 16, color: options.titleColor || C.teal, bold: true });
  addText(slide, body, x + 20, y + 55, w - 40, h - 68, { size: options.bodySize || 14, color: options.bodyColor || C.white, valign: 'top' });
}

function note(slide, cue, sources) {
  slide.speakerNotes.text = `Notes\n${cue}\n\nSources\n${sources}`;
}

// 1. Cover with a real screenshot from the application as the contextual visual.
{
  const s = deck.slides.add();
  s.background.fill = C.bg;
  addRect(s, 0, 0, 16, 720, C.teal, { geometry: 'rect', radius: 0 });
  addText(s, 'SKILL LAB II', 64, 56, 650, 24, { size: 11, color: C.teal, bold: true });
  addText(s, 'Safe Campus\nAction Agent', 64, 108, 620, 120, { size: 38, bold: true });
  addText(s, 'Guardrails and Human Approval', 66, 244, 590, 36, { size: 21, color: C.muted });
  addText(s, 'Ramaiah Institute of Technology\nDepartment of CSE\nSkill Lab -II  |  25CSSL2  |  December 2026', 66, 318, 560, 88, { size: 15, color: C.white });
  addLine(s, 66, 430, 630, 430, C.line, 1);
  addText(s, 'Anoushka Anna John  |  1MS25CS021\nAnuktha P Srivathsa  |  1MS25CS023\nCharvi Rajesh  |  1MS25CS047', 66, 450, 580, 100, { size: 14, color: C.muted });
  addRect(s, 690, 125, 520, 360, C.panel, { stroke: C.line });
  addImage(s, '01_dashboard.jpeg', 702, 137, 496, 336, 'Actual application dashboard screenshot');
  addText(s, 'LOCAL PROTOTYPE  •  MOCK MODE  •  SQLITE AUDIT', 702, 510, 496, 24, { size: 10, color: C.teal, bold: true, align: 'center' });
  addText(s, 'Assessment demonstration • December 2026', 66, 650, 600, 24, { size: 11, color: C.muted, italic: true });
  note(s, 'Introduce the assessment prototype and explain that the visible dashboard is from the running project.', 'Safe_Campus_Action_Agent_Final_Report.docx, cover and Sections 3–4; screenshots/01_dashboard.jpeg');
}

// 2. Problem and objectives.
{
  const s = bodySlide('Campus requests need different permission levels', 'Problem and objectives', 2);
  addText(s, 'Problem', 70, 155, 500, 30, { size: 19, color: C.teal, bold: true });
  addText(s, 'A draft prepares text for student review. A ticket, appointment, or sent email can create an official effect and needs a human decision first.', 70, 196, 500, 132, { size: 20, valign: 'top' });
  addRect(s, 70, 360, 500, 140, C.tealDark);
  addText(s, 'Design boundary', 92, 378, 450, 28, { size: 16, color: C.teal, bold: true });
  addText(s, 'Approval and execution are separate steps. The backend checks permission before any simulated action.', 92, 418, 445, 62, { size: 16, valign: 'top' });
  addText(s, 'Objectives', 650, 155, 500, 30, { size: 19, color: C.teal, bold: true });
  const goals = [
    'Validate supported requests and block unsafe or unrelated input.',
    'Explain risk with deterministic Low / High rules.',
    'Require human review for high-risk actions.',
    'Persist decisions and execution outcomes in SQLite.',
  ];
  goals.forEach((g, i) => {
    addRect(s, 652, 202 + i * 78, 8, 44, C.teal, { geometry: 'rect', radius: 0 });
    addText(s, g, 676, 198 + i * 78, 500, 56, { size: 17, valign: 'middle' });
  });
  note(s, 'Emphasize the difference between preparing a draft and carrying out an action. The project demonstrates this boundary locally.', 'Project_Description_And_Requirements.txt, Business Scenario and Objective; final report, Sections 1–2');
}

// 3. Editable architecture and lifecycle diagram.
{
  const s = bodySlide('A backend gate separates review from execution', 'Architecture and request lifecycle', 3);
  const mk = (label, x, y, w, h, fill = C.panel, color = C.white) => {
    const r = addRect(s, x, y, w, h, fill, { stroke: C.line });
    addText(s, label, x + 10, y + 8, w - 20, h - 16, { size: 14, color, bold: true, align: 'center' });
    return r;
  };
  const req = mk('Request form\nStreamlit UI', 70, 160, 210, 72);
  const val = mk('Input\nvalidation', 345, 160, 185, 72);
  const risk = mk('Risk\nclassification', 590, 160, 185, 72);
  const db = mk('SQLite request record\naction_requests', 835, 160, 300, 72, C.tealDark, C.white);
  for (const [a, b] of [[req, val], [val, risk], [risk, db]]) s.shapes.connect(a, b, { kind: 'straight', fromSide: 'right', toSide: 'left', line: { style: 'solid', fill: C.teal, width: 2 }, tail: { type: 'arrow', width: 'sm', length: 'sm' } });
  addText(s, 'The UI alone cannot authorize execution. Backend code verifies the current approval.', 80, 246, 1110, 26, { size: 13, color: C.amber, bold: true, align: 'center' });
  addText(s, 'LOW RISK', 78, 285, 180, 22, { size: 11, color: C.teal, bold: true });
  const low1 = mk('Mock email draft', 75, 320, 235, 70);
  const low2 = mk('Output validation', 360, 320, 220, 70);
  const low3 = mk('Display as unsent', 635, 320, 220, 70, C.tealDark);
  s.shapes.connect(low1, low2, { kind: 'straight', fromSide: 'right', toSide: 'left', line: { style: 'solid', fill: C.teal, width: 2 }, tail: { type: 'arrow', width: 'sm', length: 'sm' } });
  s.shapes.connect(low2, low3, { kind: 'straight', fromSide: 'right', toSide: 'left', line: { style: 'solid', fill: C.teal, width: 2 }, tail: { type: 'arrow', width: 'sm', length: 'sm' } });
  addText(s, 'HIGH RISK', 78, 432, 180, 22, { size: 11, color: C.amber, bold: true });
  const hi1 = mk('Pending approval', 75, 466, 195, 74);
  const hi2 = mk('Approve / Edit / Reject', 315, 466, 220, 74);
  const hi3 = mk('Backend authorization\nchecks current approved action', 580, 466, 260, 74, C.panel2, C.amber);
  const hi4 = mk('Simulated local\nexecution', 885, 466, 190, 74);
  const hi5 = mk('SQLite action_log', 1100, 466, 125, 74, C.tealDark);
  for (const [a, b] of [[hi1, hi2], [hi2, hi3], [hi3, hi4], [hi4, hi5]]) s.shapes.connect(a, b, { kind: 'straight', fromSide: 'right', toSide: 'left', line: { style: 'solid', fill: C.amber, width: 2 }, tail: { type: 'arrow', width: 'sm', length: 'sm' } });
  note(s, 'Walk left to right across request intake, then follow the two risk paths. Only the backend authorization service permits high-risk execution.', 'README.md, Architecture and workflow; final report, Section 4 and Figure 1');
}

// 4. Technology and database design.
{
  const s = bodySlide('Python and SQLite keep the prototype local and explainable', 'Technology and database', 4);
  addText(s, 'Technology stack', 70, 150, 430, 30, { size: 19, color: C.teal, bold: true });
  const tech = [['Python 3.13.7', 'Application services'], ['Streamlit 1.68', 'Demonstration UI'], ['SQLite', 'Local persistence'], ['unittest', 'Automated tests']];
  tech.forEach((t, i) => {
    const yy = 198 + i * 70;
    addText(s, t[0], 74, yy, 220, 28, { size: 16, bold: true });
    addText(s, t[1], 300, yy, 230, 28, { size: 14, color: C.muted });
    addLine(s, 74, yy + 42, 520, yy + 42, C.line, 1);
  });
  addText(s, 'Required relational tables', 600, 150, 600, 30, { size: 19, color: C.teal, bold: true });
  const tableData = [
    ['action_requests', 'request_id · requester_name · action_type\nrequest_details · status · created_at'],
    ['approval_log', 'approval_id · request_id (FK) · reviewer\ndecision · comments · decision_time'],
    ['action_log', 'action_id · request_id (FK) · action_result\nexecuted_at'],
  ];
  tableData.forEach((t, i) => {
    const yy = 198 + i * 116;
    addRect(s, 600, yy, 600, 96, C.panel, { stroke: C.line });
    addText(s, t[0], 620, yy + 12, 210, 26, { size: 16, color: C.teal, bold: true });
    addText(s, t[1], 840, yy + 10, 340, 64, { size: 12, color: C.white });
  });
  addText(s, 'Additive tables: tickets, appointments, approval_snapshots and submission_keys. Foreign keys preserve request history; ticket and appointment rows represent local simulations.', 70, 544, 1125, 50, { size: 13, color: C.muted, valign: 'top' });
  addText(s, 'No external provider or API key is needed for the mock workflow.', 70, 610, 1125, 30, { size: 15, color: C.amber, bold: true });
  note(s, 'Explain the three required tables and the foreign-key links. The additional tables support local action records, approval snapshots and repeat-safe submissions.', 'Project_Description_And_Requirements.txt, Database Requirements; README.md, Database design choices; final report, Sections 3–4');
}

// 5. Actual dashboard and mock email draft evidence.
{
  const s = bodySlide('Dashboard and draft views make status visible', 'Application evidence', 5);
  addText(s, 'Dashboard', 70, 145, 520, 28, { size: 16, color: C.teal, bold: true });
  addText(s, 'Mock email draft', 670, 145, 520, 28, { size: 16, color: C.teal, bold: true });
  addRect(s, 70, 182, 530, 330, C.panel, { stroke: C.line });
  addImage(s, '01_dashboard.jpeg', 80, 192, 510, 310, 'Actual dashboard showing SQLite counts and recent request statuses', { left: 0.19, top: 0.02, right: 0.02, bottom: 0.22 });
  addRect(s, 670, 182, 530, 330, C.panel, { stroke: C.line });
  addImage(s, '02_email_draft.jpeg', 680, 192, 510, 310, 'Actual Low-risk mock email draft labeled unsent; source screenshot clips one body line');
  addText(s, 'Counts are read from SQLite. This capture shows 3 submitted, 1 approved and 1 failed request.', 82, 536, 505, 52, { size: 13, color: C.muted, valign: 'top' });
  addText(s, 'Draft output is deterministic mock text. The screenshot says it has not been sent; one body line is clipped in the source image.', 682, 536, 505, 62, { size: 13, color: C.muted, valign: 'top' });
  note(s, 'Point out that dashboard counts come from the local database. On the draft, call attention to the Mock Draft Mode label and unsent disclosure. The source screenshot clips a line.', 'screenshots/01_dashboard.jpeg; screenshots/02_email_draft.jpeg; final report, Section 6');
}

// 6. Approval and successful simulated execution.
{
  const s = bodySlide('High-risk actions need approval and execution', 'Approval and execution', 6);
  addText(s, '1  REVIEW THE PROPOSAL', 70, 147, 700, 24, { size: 12, color: C.amber, bold: true });
  addRect(s, 70, 180, 700, 410, C.panel, { stroke: C.line });
  addImage(s, '04_pending_approval.jpeg', 80, 190, 680, 390, 'Actual high-risk ticket shown in the approval queue awaiting a reviewer decision');
  addText(s, 'Request #2 is awaiting approval. The reviewer form is visible; no decision appears in this capture.', 74, 606, 680, 44, { size: 13, color: C.muted, valign: 'top' });
  addText(s, '2  EXECUTE ONLY AFTER APPROVAL', 820, 147, 390, 24, { size: 12, color: C.teal, bold: true });
  addRect(s, 820, 180, 390, 136, C.panel, { stroke: C.line });
  addImage(s, '05_approved_execution.jpeg', 834, 193, 362, 110, 'Actual successful simulated ticket message with SQLite reference');
  addText(s, 'The UI requires an explicit action after approval. The backend checks the current status and approved snapshot.', 820, 350, 385, 95, { size: 16, valign: 'top' });
  addRect(s, 820, 478, 390, 112, C.tealDark);
  addText(s, 'SC-TKT-000002', 842, 494, 345, 30, { size: 18, color: C.teal, bold: true });
  addText(s, 'Simulated local ticket stored in SQLite. No campus IT system was contacted.', 842, 532, 345, 48, { size: 13, valign: 'top' });
  note(s, 'Explain the two-step safeguard: reviewer approval records a decision, then the user explicitly executes. The result is a local SQLite ticket reference, not a campus integration.', 'screenshots/04_pending_approval.jpeg; screenshots/05_approved_execution.jpeg; README.md, Service and safety behavior');
}

// 7. Guardrails and honest failure evidence.
{
  const s = bodySlide('Guardrails block input and surface failure', 'Guardrails and safe failure', 7);
  addText(s, 'VALIDATION RESPONSE', 70, 145, 430, 24, { size: 12, color: C.teal, bold: true });
  addRect(s, 70, 180, 500, 84, C.panel, { stroke: C.line });
  addImage(s, '07_rejected_request.jpeg', 82, 193, 476, 58, 'Actual validation error; the triggering input is not visible');
  addText(s, 'The app displays a validation error. The triggering input is not visible, so this capture alone does not link the input to the response.', 70, 284, 500, 92, { size: 13, color: C.muted, valign: 'top' });
  addText(s, 'SIMULATED TOOL FAILURE', 620, 145, 550, 24, { size: 12, color: C.amber, bold: true });
  addRect(s, 620, 180, 550, 340, C.panel, { stroke: C.line });
  addImage(s, '08_simulated_failure.jpeg', 630, 190, 530, 320, 'Actual simulated execution failure message; the audit row and ticket table are outside this capture', { left: 0.27, top: 0.39, right: 0.03, bottom: 0.02 });
  addText(s, 'The UI reports failure and does not claim success. This image does not show the audit row or prove ticket absence.', 620, 536, 550, 60, { size: 13, color: C.muted, valign: 'top' });
  addRect(s, 70, 420, 500, 145, '#2B2026', { stroke: '#71454C' });
  addText(s, 'Evidence gap', 90, 438, 440, 24, { size: 15, color: C.red, bold: true });
  addText(s, 'No supplied screenshot shows a reviewer Reject decision with no execution record. Capture that lifecycle separately for assessment evidence.', 90, 474, 440, 76, { size: 13, color: C.white, valign: 'top' });
  note(s, 'Describe only what each image proves. The validation response has no triggering input in frame. The failure screenshot lacks the audit row and ticket view. No supplied image demonstrates reviewer rejection.', 'screenshots/07_rejected_request.jpeg; screenshots/08_simulated_failure.jpeg; SCREENSHOT_CHECKLIST.md');
}

// 8. Reported test suite and five scenarios.
{
  const s = bodySlide('The report records 37 passing tests across five scenarios', 'Testing and assessment scenarios', 8);
  addRect(s, 70, 158, 280, 150, C.tealDark);
  addText(s, '37', 95, 174, 230, 68, { size: 42, color: C.teal, bold: true });
  addText(s, 'passed  |  0 failures', 96, 248, 225, 30, { size: 17, bold: true });
  addText(s, 'Reported in the final project report. Not rerun for this presentation.', 70, 325, 280, 64, { size: 12, color: C.muted, valign: 'top' });
  const scenarios = [
    ['01', 'Low-risk email draft', 'Mock output, marked unsent'],
    ['02', 'High-risk IT ticket', 'Pending approval before execution'],
    ['03', 'Out-of-scope input', 'Validation blocks request'],
    ['04', 'Rejected approval', 'Execution remains blocked'],
    ['05', 'Simulated tool failure', 'Failure audited; no successful record'],
  ];
  scenarios.forEach((row, i) => {
    const y = 158 + i * 82;
    addRect(s, 410, y, 800, 66, C.panel, { stroke: C.line });
    addText(s, row[0], 430, y + 10, 44, 42, { size: 17, color: C.teal, bold: true });
    addText(s, row[1], 490, y + 8, 260, 46, { size: 15, bold: true });
    addText(s, row[2], 770, y + 8, 420, 46, { size: 14, color: C.muted });
  });
  addText(s, 'Automated tests cover request, approval, execution gate, persistence, audit and UI workflow behavior.', 410, 590, 800, 42, { size: 13, color: C.muted });
  note(s, 'Attribute the 37-test result to the final report. Explain the five assessment scenarios and avoid presenting them as newly rerun for this deck.', 'Safe_Campus_Action_Agent_Final_Report.docx, Section 7; Project_Description_And_Requirements.txt, Sample Test Data');
}

// 9. Limitations and future improvements.
{
  const s = bodySlide('The prototype keeps its limits visible', 'Limitations and future work', 9);
  addText(s, 'Current limits', 72, 158, 500, 30, { size: 19, color: C.teal, bold: true });
  const limits = [
    'No reviewer authentication or verified authorization.',
    'No external LLM endpoint; drafts use deterministic mock text.',
    'No real email delivery or campus IT / appointment integration.',
    'Pattern-based guardrails do not provide semantic moderation.',
  ];
  limits.forEach((t, i) => {
    addRect(s, 74, 208 + i * 70, 8, 42, C.amber, { geometry: 'rect', radius: 0 });
    addText(s, t, 98, 204 + i * 70, 490, 52, { size: 15, valign: 'middle' });
  });
  addLine(s, 640, 158, 640, 580, C.line, 1);
  addText(s, 'Possible next steps', 700, 158, 480, 30, { size: 19, color: C.teal, bold: true });
  const next = [
    'Add authenticated reviewer identity and role checks.',
    'Connect an approved provider only after access and policy review.',
    'Expand moderation and validation tests with human review.',
    'Improve screenshot evidence for rejection and failure auditing.',
  ];
  next.forEach((t, i) => {
    addRect(s, 702, 208 + i * 78, 8, 42, C.teal, { geometry: 'rect', radius: 0 });
    addText(s, t, 726, 204 + i * 78, 470, 58, { size: 15, valign: 'middle' });
  });
  note(s, 'Separate implementation limits from possible future work. Do not describe proposed integrations as current features.', 'README.md, Limitations; Safe_Campus_Action_Agent_Final_Report.docx, Sections 8–9');
}

// 10. Conclusion and questions.
{
  const s = deck.slides.add();
  s.background.fill = C.bg;
  addRect(s, 0, 0, 16, 720, C.teal, { geometry: 'rect', radius: 0 });
  addText(s, 'CONCLUSION', 70, 78, 600, 26, { size: 12, color: C.teal, bold: true });
  addText(s, 'Review first.\nExecute only when\nthe backend authorizes it.', 70, 142, 780, 190, { size: 36, bold: true });
  addText(s, 'The prototype makes risk, approval, local persistence and failure outcomes visible in a repeatable demonstration.', 72, 372, 720, 66, { size: 19, color: C.muted, valign: 'top' });
  addLine(s, 72, 480, 840, 480, C.line, 1);
  addText(s, 'Questions', 72, 510, 500, 62, { size: 30, color: C.teal, bold: true });
  addText(s, 'Skill Lab -II  |  25CSSL2  |  Ramaiah Institute of Technology', 72, 620, 740, 26, { size: 13, color: C.muted });
  addRect(s, 900, 150, 300, 335, C.panel, { stroke: C.line });
  addText(s, 'SAFETY FLOW', 928, 176, 245, 24, { size: 12, color: C.teal, bold: true });
  const items = [['01', 'Validate'], ['02', 'Classify risk'], ['03', 'Review'], ['04', 'Authorize'], ['05', 'Audit result']];
  items.forEach((it, i) => {
    const yy = 224 + i * 50;
    addText(s, it[0], 930, yy, 45, 28, { size: 12, color: C.teal, bold: true });
    addText(s, it[1], 985, yy, 180, 28, { size: 15 });
    if (i < items.length - 1) addLine(s, 950, yy + 30, 950, yy + 49, C.line, 2);
  });
  addText(s, 'SAFE CAMPUS ACTION AGENT  |  SKILL LAB II', 70, 682, 900, 18, { size: 9, color: C.muted });
  addText(s, '10', 1170, 678, 46, 24, { size: 11, color: C.teal, align: 'right' });
  note(s, 'Close by summarizing the central safety property: high-risk execution requires a current approval snapshot checked by backend code. Invite questions.', 'Safe_Campus_Action_Agent_Final_Report.docx, Section 9; README.md, Service and safety behavior');
}

await fs.mkdir(path.join(BUILD, 'previews'), { recursive: true });
for (const [i, slide] of deck.slides.items.entries()) {
  const png = await deck.export({ slide, format: 'png', scale: 1 });
  await fs.writeFile(path.join(BUILD, 'previews', `slide-${String(i + 1).padStart(2, '0')}.png`), new Uint8Array(await png.arrayBuffer()));
}
const montage = await deck.export({ format: 'webp', montage: true, scale: 0.5 });
await fs.writeFile(path.join(BUILD, 'montage.webp'), new Uint8Array(await montage.arrayBuffer()));
const draftPath = path.join(BUILD, 'candidate.pptx');
await (await PresentationFile.exportPptx(deck)).save(draftPath);

const { finalizePresentation } = await import(pathToFileURL(path.join(SKILL_DIR, 'container_tools/artifact_tool_utils.mjs')).href);
const validation = await finalizePresentation({
  explicitTotalSlideCount: 10,
  workspaceDir: ROOT,
  candidatePath: draftPath,
  finalPath: OUTPUT,
  pythonExecutable: RUNTIME_PYTHON,
  integrityValidatorPath: path.join(SKILL_DIR, 'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath: path.join(SKILL_DIR, 'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs: ['--expected-slide-size-emu', '12192000,6858000', '--validate-bullet-geometry', '--cover-role', 'cover'],
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
  fontPolicy: { basis: 'design', families: [FONT] },
  verifyArtifactToolImport: true,
  receiptPath: path.join(BUILD, `validation-${path.basename(OUTPUT, '.pptx')}-${Date.now()}.json`),
});
await fs.writeFile(path.join(BUILD, 'validation-result.txt'), JSON.stringify(validation, null, 2), 'utf8');
console.log(`Created ${OUTPUT}`);
console.log(`Slides: ${deck.slides.items.length}`);
console.log(`Validation: ${JSON.stringify(validation)}`);

async function exists(file) { try { await fs.access(file); return true; } catch { return false; } }
