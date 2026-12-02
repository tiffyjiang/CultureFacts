// Culture Facts AI Coder — frontend.
// Group members: Connor Ng - 24947750, Tiffany Yan - 51494306, Partha Khundrakpam - 12207727, Sohail Sandhu — 36449639
// Renders the pipeline, output tabs and usage report. Data below is sample
// output until the page is wired to the orchestrator's run_pipeline().

const TABS = [
  ['code', 'Code'],
  ['tests', 'Tests'],
  ['results', 'Test results'],
  ['run', 'How to run'],
];

const DONE = { bg: '#DCFCE7', fg: '#15803D', mark: '✓', status: 'Done' };

const STEPS = [
  // Mirrors orchestrator/pipeline.py: Analyst → Coder → Tester → run_tests
  { name: 'Analyst agent', desc: 'Turns raw requirements into a structured spec', call: 'mcp → send_message(spec → coder)' },
  { name: 'Coder agent', desc: 'Generates runnable app code from the spec', call: 'mcp → write_file() · send_message(code_ready → tester)' },
  { name: 'Tester agent', desc: 'Generates 10+ pytest cases for the code', call: 'mcp → write_file() · send_message(tests_ready → orchestrator)' },
  { name: 'Orchestrator', desc: 'Runs the generated test suite', call: 'mcp → run_tests()' },
];

const RESULTS = [
  ['test_random_fact_returns_fact', true],
  ['test_facts_by_country', true],
  ['test_filter_by_region', true],
  ['test_filter_by_category', true],
  ['test_search_keyword', true],
  ['test_search_no_results_message', true],
  ['test_add_favorite', true],
  ['test_remove_favorite', true],
  ['test_add_fact_valid', true],
  ['test_add_fact_rejects_empty_country', true],
  ['test_unknown_country_message', true],
  ['test_category_case_insensitive', false],
];

const USAGE = {
  'model-a': { label: 'model-a (analyst)', numApiCalls: 2, totalTokens: 3412 },
  'model-b': { label: 'model-b (coder, tester)', numApiCalls: 5, totalTokens: 18906 },
};

const CODE_TEXT = `# Name: [YOUR NAME]  Student ID: [YOUR ID]
import json, random

def load_facts(path="facts.json"):
    """Load all culture facts from the JSON file."""
    with open(path) as f:
        return json.load(f)

def random_fact(facts):
    """Return one random fact."""
    return random.choice(facts)

def filter_by_region(facts, region):
    """Return facts whose region matches."""
    return [f for f in facts if f["region"] == region]`;

const TEST_TEXT = `from culture_facts import filter_by_region, add_fact

def test_filter_by_region():
    facts = [{"region": "Asia"}, {"region": "Europe"}]
    assert filter_by_region(facts, "Asia") == [{"region": "Asia"}]

def test_add_fact_rejects_empty_country():
    ok, msg = add_fact([], country="", region="Asia",
                       category="food", text="...")
    assert ok is False`;

const $ = (id) => document.getElementById(id);

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
}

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

function renderSteps() {
  const list = $('steps');
  list.replaceChildren();
  for (const s of STEPS) {
    const row = el('div', 'step');
    const dot = el('div', 'step-dot', DONE.mark);
    dot.style.background = DONE.bg;
    dot.style.color = DONE.fg;

    const body = el('div', 'step-body');
    const head = el('div', 'step-head');
    const status = el('span', 'step-status', DONE.status);
    status.style.color = DONE.fg;
    head.append(el('span', 'step-name', s.name), status);
    body.append(head, el('div', 'step-desc', s.desc), el('div', 'step-call', s.call));

    row.append(dot, body);
    list.append(row);
  }
}

function renderResults() {
  const passed = RESULTS.filter(([, ok]) => ok).length;
  const failed = RESULTS.length - passed;
  $('stat-passed').textContent = passed;
  $('stat-failed').textContent = failed;
  $('stat-rate').textContent = `${Math.round((passed / RESULTS.length) * 100)}%`;

  const list = $('results');
  list.replaceChildren();
  for (const [name, ok] of RESULTS) {
    const row = el('div', 'result');
    const status = el('span', 'result-status', ok ? 'PASS' : 'FAIL');
    status.style.color = ok ? '#15803D' : '#B91C1C';
    row.append(el('span', 'result-name', name), status);
    list.append(row);
  }
}

function usageJson() {
  const lines = Object.entries(USAGE).map(
    ([model, u]) => `  "${model}": {"numApiCalls": ${u.numApiCalls}, "totalTokens": ${u.totalTokens}}`
  );
  return `{\n${lines.join(',\n')}\n}`;
}

function renderUsage() {
  const list = $('usage');
  list.replaceChildren();
  for (const u of Object.values(USAGE)) {
    const card = el('div', 'usage-item');
    const stats = el('div', 'usage-stats');
    for (const [label, value] of [['API calls', u.numApiCalls], ['Total tokens', u.totalTokens]]) {
      const cell = el('div');
      cell.append(el('div', 'usage-label', label), el('div', 'usage-value', value.toLocaleString('en-US')));
      stats.append(cell);
    }
    card.append(el('div', 'usage-model', u.label), stats);
    list.append(card);
  }
  $('usage-json').textContent = usageJson();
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

  $('generate-btn').addEventListener('click', () => selectTab('results'));
  $('download-btn').addEventListener('click', downloadUsage);
}

$('code-text').textContent = CODE_TEXT;
$('test-text').textContent = TEST_TEXT;
renderSteps();
renderResults();
renderUsage();
wireInput();
selectTab('code');
