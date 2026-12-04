// Culture Facts AI Coder — frontend.
// Group 14 members: Connor Ng - 24947750 · Tiffany Yan - 51494306 · Partha Khundrakpam - 12207727 · Sohail Sandhu - 36449639
// Sends the description and requirements to the backend (api.py → run_pipeline()),
// then renders the pipeline steps, generated code and tests, test results and usage report.

const TABS = [
  ['code', 'Code'],
  ['tests', 'Tests'],
  ['results', 'Test results'],
  ['run', 'How to run'],
];

// Mirrors orchestrator/pipeline.py: Analyst → Coder → Tester → run_tests.
// `key` matches the step names the backend returns.
const STEPS = [
  { key: 'analyst', name: 'Analyst agent', desc: 'Turns raw requirements into a structured spec', call: 'mcp → send_message(spec → coder)' },
  { key: 'coder', name: 'Coder agent', desc: 'Generates runnable app code from the spec', call: 'mcp → write_file() · send_message(code_ready → tester)' },
  { key: 'tester', name: 'Tester agent', desc: 'Generates 10+ pytest cases for the code', call: 'mcp → write_file() · send_message(tests_ready → orchestrator)' },
  { key: 'orchestrator', name: 'Orchestrator', desc: 'Runs the generated test suite', call: 'mcp → run_tests()' },
];

// How each step status looks: dot colors, the mark inside the dot, and the label
const STEP_STYLES = {
  idle: { bg: '#F3F4F6', fg: '#4B5563', mark: null, label: 'Waiting' },
  running: { bg: '#DBEAFE', fg: '#1D4ED8', mark: '…', label: 'Running…' },
  done: { bg: '#DCFCE7', fg: '#15803D', mark: '✓', label: 'Done' },
  failed: { bg: '#FEE2E2', fg: '#B91C1C', mark: '✕', label: 'Failed' },
  skipped: { bg: '#F3F4F6', fg: '#4B5563', mark: '–', label: 'Skipped' },
};

const PLACEHOLDER_CODE = '# Click "Generate code & tests" to run the pipeline.';
const NOT_GENERATED = '# Not generated: the pipeline stopped before this step.';

const $ = (id) => document.getElementById(id);

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
}

// ---------- Tabs ----------

let activeTab = 'code';

function renderTabs() {
  const bar = $('tabs');
  bar.replaceChildren();
  for (const [id, label] of TABS) {
    const btn = el('button', 'tab', label);
    btn.type = 'button';
    btn.setAttribute('role', 'tab');
    btn.id = `tab-${id}`;
    btn.setAttribute('aria-controls', `panel-${id}`);
    btn.setAttribute('aria-selected', String(id === activeTab));
    btn.addEventListener('click', () => selectTab(id));
    bar.append(btn);
  }
}

function selectTab(id) {
  activeTab = id;
  for (const [tabId] of TABS) {
    $(`panel-${tabId}`).hidden = tabId !== id;
  }
  renderTabs();
}

// ---------- Pipeline steps ----------

// statuses: { analyst: { status, seconds }, ... }; missing steps show as idle
function renderSteps(statuses = {}) {
  const list = $('steps');
  list.replaceChildren();
  STEPS.forEach((s, i) => {
    const { status = 'idle', seconds } = statuses[s.key] || {};
    const style = STEP_STYLES[status] || STEP_STYLES.idle;

    const row = el('div', 'step');
    const dot = el('div', 'step-dot', style.mark ?? String(i + 1));
    dot.style.background = style.bg;
    dot.style.color = style.fg;

    const body = el('div', 'step-body');
    const head = el('div', 'step-head');
    const showTime = (status === 'done' || status === 'failed') && seconds != null;
    const label = showTime ? `${style.label} · ${seconds}s` : style.label;
    const statusEl = el('span', 'step-status', label);
    statusEl.style.color = style.fg;
    head.append(el('span', 'step-name', s.name), statusEl);
    body.append(head, el('div', 'step-desc', s.desc), el('div', 'step-call', s.call));

    row.append(dot, body);
    list.append(row);
  });
}

function allSteps(status) {
  return Object.fromEntries(STEPS.map((s) => [s.key, { status }]));
}

function stepName(key) {
  const step = STEPS.find((s) => s.key === key);
  return step ? step.name : key;
}

// ---------- Code and tests ----------

// Show the files under `prefix` (e.g. "app/") with a chip per file; skips empty __init__.py files
function renderFiles(fileContents, prefix, chipsId, codeId, emptyText) {
  const files = Object.entries(fileContents || {})
    .filter(([path, content]) => path.startsWith(prefix) && !path.endsWith('__init__.py') && content != null);

  const chips = $(chipsId);
  chips.replaceChildren(...files.map(([path]) => el('span', 'chip chip-blue mono', path.split('/').pop())));
  chips.hidden = files.length === 0;

  $(codeId).textContent = files.length === 0
    ? emptyText
    : files.length === 1
      ? files[0][1]
      : files.map(([path, content]) => `# ---- ${path} ----\n${content}`).join('\n\n');
}

// ---------- Test results ----------

function renderResults(testResults) {
  const list = $('results');
  list.replaceChildren();
  $('results-output').hidden = true;

  if (!testResults) {
    for (const id of ['stat-passed', 'stat-failed', 'stat-rate']) $(id).textContent = '–';
    list.append(el('div', 'result muted', 'No test results yet.'));
    return;
  }

  const { passed, total, tests = [], output = '' } = testResults;
  $('stat-passed').textContent = passed;
  $('stat-failed').textContent = total - passed;  // failures and errors
  $('stat-rate').textContent = total > 0 ? `${Math.round((passed / total) * 100)}%` : '–';

  for (const { name, passed: ok } of tests) {
    const row = el('div', 'result');
    const status = el('span', 'result-status', ok ? 'PASS' : 'FAIL');
    status.style.color = ok ? 'var(--pass)' : 'var(--fail)';
    row.append(el('span', 'result-name', name), status);
    list.append(row);
  }

  // No per-test lines (e.g. pytest could not import the code): show pytest's own output instead
  if (tests.length === 0) {
    list.append(el('div', 'result muted', 'pytest did not report individual tests. Its output is below.'));
    $('results-output').textContent = output;
    $('results-output').hidden = !output;
  }
}

// ---------- Usage report ----------

let currentUsage = {};

function usageJson() {
  return JSON.stringify(currentUsage, null, 2);
}

function renderUsage(usage = {}) {
  currentUsage = usage;
  const list = $('usage');
  list.replaceChildren();

  const entries = Object.entries(usage);
  if (entries.length === 0) {
    list.append(el('div', 'muted', 'No API calls yet.'));
  }
  for (const [model, u] of entries) {
    const card = el('div', 'usage-item');
    const stats = el('div', 'usage-stats');
    for (const [label, value] of [['API calls', u.numApiCalls], ['Total tokens', u.totalTokens]]) {
      const cell = el('div');
      cell.append(el('div', 'usage-label', label), el('div', 'usage-value', value.toLocaleString('en-US')));
      stats.append(cell);
    }
    card.append(el('div', 'usage-model', model), stats);
    list.append(card);
  }

  $('usage-json').textContent = usageJson();
  $('download-btn').disabled = entries.length === 0;
}

function downloadUsage() {
  const blob = new Blob([usageJson()], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'usage_report.json';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// ---------- Messages and backend status ----------

function showError(message) {
  $('error-banner').textContent = message;
  $('error-banner').hidden = false;
}

function hideError() {
  $('error-banner').hidden = true;
}

let backendReady = false;

function setStatus(kind, text) {
  $('status-dot').className = `status-dot status-${kind}`;
  $('status-text').textContent = text;
}

async function checkHealth() {
  try {
    const response = await fetch('/api/health');
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const health = await response.json();
    backendReady = health.api_key_set;
    if (health.api_key_set) {
      setStatus('ok', 'Gemini · MCP ready');
    } else {
      setStatus('warn', 'API key missing: add GEMINI_API_KEY to .env and restart api.py');
    }
  } catch {
    backendReady = false;
    setStatus('error', 'Backend offline: start it with python api.py');
  }
  if (!running) $('generate-btn').disabled = !backendReady;
}

// ---------- Generate ----------

let running = false;
let timer = null;

function setRunning(isRunning) {
  running = isRunning;
  $('generate-btn').disabled = isRunning || !backendReady;
  clearInterval(timer);

  if (!isRunning) {
    $('generate-label').textContent = 'Generate code & tests';
    return;
  }
  const started = Date.now();
  const tick = () => {
    const s = Math.floor((Date.now() - started) / 1000);
    $('generate-label').textContent = `Generating… ${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  };
  tick();
  timer = setInterval(tick, 1000);
}

// Fill every section from the pipeline result returned by /api/generate
function renderRun(result) {
  renderSteps(Object.fromEntries((result.steps || []).map((s) => [s.name, s])));
  renderFiles(result.file_contents, 'app/', 'code-chips', 'code-text', NOT_GENERATED);
  renderFiles(result.file_contents, 'tests/', 'test-chips', 'test-text', NOT_GENERATED);
  renderResults(result.test_results);
  renderUsage(result.usage);
}

async function generate() {
  const requirements = $('reqs').value;
  const description = $('desc').value;
  if (!requirements.trim()) {
    showError('Please enter at least one requirement.');
    $('reqs').focus();
    return;
  }

  hideError();
  setRunning(true);
  renderSteps(allSteps('running'));

  try {
    const response = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ requirements, description }),
    });
    const body = await response.json().catch(() => ({}));

    if (!response.ok) {
      // 400 empty requirements, 409 run in progress, 500 crash
      const detail = typeof body.detail === 'string' ? body.detail : `Request failed (HTTP ${response.status}).`;
      showError(detail);
      renderSteps();
      return;
    }

    renderRun(body);
    if (!body.success) {
      showError(`${stepName(body.failed_agent)} failed: ${body.error}`);
    }
    // Show test results when there are some; otherwise whatever code was generated
    selectTab(body.test_results ? 'results' : 'code');
  } catch {
    showError('Could not reach the backend. Is api.py still running?');
    renderSteps();
    await checkHealth();
  } finally {
    setRunning(false);
  }
}

// ---------- Inputs ----------

function wireInput() {
  const fileInput = $('upload-input');
  $('upload-btn').addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', async () => {
    const file = fileInput.files[0];
    if (file) $('reqs').value = await file.text();
    fileInput.value = '';
  });

  $('clear-btn').addEventListener('click', () => {
    $('desc').value = '';
    $('reqs').value = '';
    $('desc').focus();
  });

  $('generate-btn').addEventListener('click', generate);
  $('download-btn').addEventListener('click', downloadUsage);
}

// ---------- Start ----------

renderSteps();
renderFiles({}, 'app/', 'code-chips', 'code-text', PLACEHOLDER_CODE);
renderFiles({}, 'tests/', 'test-chips', 'test-text', PLACEHOLDER_CODE);
renderResults(null);
renderUsage({});
wireInput();
selectTab('code');
checkHealth();
