/**
 * Sorting Algorithm Game Lab — Frontend Application
 * Full game logic: WebSocket, visualization, all game modes, scoring, audio
 */

'use strict';

// ─────────────────────────────────────────────────────────────
// CONSTANTS & CONFIG
// ─────────────────────────────────────────────────────────────
const API_BASE = 'http://localhost:8000';
const WS_BASE  = 'ws://localhost:8000';
const TOAST_DURATION = 2800;

const ALGO_INFO_DEFAULT = {
  bubble:    { best:'O(n)', average:'O(n²)', worst:'O(n²)', space:'O(1)', stable:true,  concept:'Adjacent swap', description:'Bubble Sort repeatedly compares adjacent elements and swaps them if out of order.', fun_fact:'Named because larger elements "bubble up" to the top with each pass.' },
  selection: { best:'O(n²)', average:'O(n²)', worst:'O(n²)', space:'O(1)', stable:false, concept:'Find minimum', description:'Selection Sort finds the minimum element in the unsorted portion and places it at the front each pass.', fun_fact:'Always makes exactly n-1 swaps regardless of input.' },
  insertion: { best:'O(n)', average:'O(n²)', worst:'O(n²)', space:'O(1)', stable:true,  concept:'Insert in place', description:'Insertion Sort builds a sorted subarray by inserting each element into its correct position.', fun_fact:'The algorithm most people naturally use when sorting playing cards in hand!' },
  merge:     { best:'O(n log n)', average:'O(n log n)', worst:'O(n log n)', space:'O(n)', stable:true, concept:'Divide & conquer', description:'Merge Sort recursively splits the array in half, sorts each half, and merges them back together.', fun_fact:'Invented by John von Neumann in 1945. Forms the basis of Python\'s built-in sort (Timsort).' },
  quick:     { best:'O(n log n)', average:'O(n log n)', worst:'O(n²)', space:'O(log n)', stable:false, concept:'Pivot & partition', description:'Quick Sort selects a pivot element and partitions the array into elements ≤ pivot and > pivot.', fun_fact:'Despite O(n²) worst case, Quick Sort is often fastest in practice due to excellent cache performance.' },
};

const MODE_INFO = {
  learn:       { label:'Learn Mode',    emoji:'🎥', instruction:'Watch the algorithm execute step by step. Use Play, Prev/Next, and the scrubber.' },
  challenge:   { label:'Challenge Mode', emoji:'🧠', instruction:'Select TWO bars by clicking them, then choose Compare or Swap. Perform the algorithm yourself!' },
  time_attack: { label:'Time Attack',   emoji:'⚡', instruction:'Same as Challenge Mode — but race the clock! Every second of remaining time = bonus points.' },
  puzzle:      { label:'Puzzle Mode',   emoji:'🧩', instruction:'The array is partially sorted. Complete the remaining steps to finish the algorithm.' },
};

const STEP_TYPE_LABELS = {
  init:            { label:'Initialize', emoji:'🎬', badge:'type-badge-init' },
  compare:         { label:'Comparing',  emoji:'🔍', badge:'type-badge-compare' },
  swap:            { label:'Swapping',   emoji:'🔄', badge:'type-badge-swap' },
  sorted_partial:  { label:'Sorted ✓',  emoji:'✅', badge:'type-badge-sorted' },
  complete:        { label:'Complete!',  emoji:'🎉', badge:'type-badge-complete' },
  divide:          { label:'Dividing',   emoji:'✂️',  badge:'type-badge-divide' },
  merge_start:     { label:'Merging',    emoji:'🔗', badge:'type-badge-merge_start' },
  merge_complete:  { label:'Merged ✓',  emoji:'✅', badge:'type-badge-sorted' },
  base_case:       { label:'Base Case',  emoji:'📍', badge:'type-badge-init' },
  pivot_select:    { label:'Pivot',      emoji:'🎯', badge:'type-badge-pivot' },
  pivot_place:     { label:'Pivot Set',  emoji:'🎯', badge:'type-badge-pivot' },
  partition_done:  { label:'Partition',  emoji:'📂', badge:'type-badge-divide' },
  place:           { label:'Placing',    emoji:'📌', badge:'type-badge-merge_start' },
  find_min_start:  { label:'Seeking Min',emoji:'🔎', badge:'type-badge-default' },
  new_minimum:     { label:'New Min',    emoji:'⬇️',  badge:'type-badge-default' },
  pick_key:        { label:'Key Picked', emoji:'🔑', badge:'type-badge-default' },
  insert:          { label:'Inserting',  emoji:'📥', badge:'type-badge-sorted' },
  shift:           { label:'Shifting',   emoji:'➡️',  badge:'type-badge-default' },
  no_swap:         { label:'In Place',   emoji:'✔️',  badge:'type-badge-sorted' },
  early_termination:{ label:'Early Exit',emoji:'⚡', badge:'type-badge-complete' },
};

// ─────────────────────────────────────────────────────────────
// STATE
// ─────────────────────────────────────────────────────────────
const state = {
  selectedAlgo: 'bubble',
  selectedMode: 'learn',
  arraySize: 10,
  speed: 1.0,

  sessionId:    null,
  sessionData:  null,
  steps:        [],
  currentStep:  0,
  totalSteps:   0,
  currentArray: [],
  score:        0,
  stepsCorrect: 0,
  stepsWrong:   0,
  isPlaying:    false,
  isRunning:    false,
  gameStatus:   'idle',   // idle | running | paused | complete
  timerInterval: null,
  startTime:    null,
  timeLimit:    null,
  elapsedTime:  0,

  // Challenge mode
  selectedBars:  [],
  ws:            null,
  autoPlayTimer: null,

  // Leaderboard (localStorage)
  leaderboard: JSON.parse(localStorage.getItem('sortingGameLB') || '[]'),
};

// ─────────────────────────────────────────────────────────────
// AUDIO ENGINE
// ─────────────────────────────────────────────────────────────
const Audio = (() => {
  let ctx = null;

  function getCtx() {
    if (!ctx) {
      try { ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch(e) {}
    }
    return ctx;
  }

  function beep(freq = 440, dur = 0.08, type = 'sine', gain = 0.12) {
    const c = getCtx();
    if (!c) return;
    const osc = c.createOscillator();
    const g   = c.createGain();
    osc.connect(g);
    g.connect(c.destination);
    osc.type = type;
    osc.frequency.setValueAtTime(freq, c.currentTime);
    g.gain.setValueAtTime(gain, c.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, c.currentTime + dur);
    osc.start(c.currentTime);
    osc.stop(c.currentTime + dur);
  }

  return {
    compare:  () => beep(600, 0.07, 'sine', 0.08),
    swap:     () => beep(300, 0.12, 'triangle', 0.12),
    correct:  () => { beep(660, 0.1, 'sine', 0.1); setTimeout(() => beep(880, 0.1, 'sine', 0.1), 100); },
    wrong:    () => beep(200, 0.2, 'sawtooth', 0.1),
    complete: () => { [523, 659, 784, 1047].forEach((f,i) => setTimeout(() => beep(f, 0.15, 'sine', 0.15), i*120)); },
    tick:     () => beep(800, 0.04, 'sine', 0.06),
    hint:     () => beep(440, 0.15, 'sine', 0.08),
    sorted:   () => beep(880, 0.1, 'sine', 0.1),
  };
})();

// ─────────────────────────────────────────────────────────────
// WEBSOCKET
// ─────────────────────────────────────────────────────────────
function connectWebSocket(sessionId) {
  if (state.ws) { try { state.ws.close(); } catch(e){} }

  const ws = new WebSocket(`${WS_BASE}/ws/${sessionId}`);
  state.ws = ws;

  ws.onopen = () => {
    console.log('[WS] Connected');
    ws.send(JSON.stringify({ action: 'start' }));
  };

  ws.onmessage = (evt) => {
    try {
      const msg = JSON.parse(evt.data);
      handleWSMessage(msg);
    } catch(e) { console.error('[WS] Parse error', e); }
  };

  ws.onerror = (e) => console.error('[WS] Error', e);
  ws.onclose = () => console.log('[WS] Disconnected');
}

function wsSend(data) {
  if (state.ws && state.ws.readyState === WebSocket.OPEN) {
    state.ws.send(JSON.stringify(data));
  }
}

function handleWSMessage(msg) {
  const { event, data } = msg;

  if (event === 'step') {
    updateStepDisplay(data.step, data);
    updateHUD(data);

  } else if (event === 'feedback') {
    handleChallengeFeedback(data);

  } else if (event === 'complete') {
    handleCompletion(data);

  } else if (event === 'hint') {
    handleHintResponse(data);

  } else if (event === 'paused') {
    state.gameStatus = 'paused';
    updatePlayPauseBtn();

  } else if (event === 'resumed') {
    state.gameStatus = 'running';
    updatePlayPauseBtn();

  } else if (event === 'auto_play_done') {
    state.isPlaying = false;
    updatePlayPauseBtn();
    updateControlButtons();

  } else if (event === 'error') {
    console.warn('[WS] Server error:', msg.message);
  }
}

// ─────────────────────────────────────────────────────────────
// APP ENTRY
// ─────────────────────────────────────────────────────────────
function enterApp() {
  document.getElementById('landing-screen').style.opacity = '0';
  document.getElementById('landing-screen').style.transform = 'scale(1.05)';
  document.getElementById('landing-screen').style.transition = 'all 0.5s ease';
  setTimeout(() => {
    document.getElementById('landing-screen').classList.add('hidden');
    document.getElementById('app').classList.remove('hidden');
    document.getElementById('app').classList.add('fade-in');
    loadAlgorithmInfo('bubble');
  }, 500);
}

function switchView(view) {
  document.getElementById('view-game').classList.toggle('hidden', view !== 'game');
  document.getElementById('view-leaderboard').classList.toggle('hidden', view !== 'leaderboard');
  document.getElementById('nav-game').classList.toggle('active', view === 'game');
  document.getElementById('nav-leaderboard').classList.toggle('active', view === 'leaderboard');

  if (view === 'leaderboard') renderLeaderboard();
}

// ─────────────────────────────────────────────────────────────
// ALGO & MODE SELECTION
// ─────────────────────────────────────────────────────────────
function selectAlgo(algo) {
  state.selectedAlgo = algo;
  document.querySelectorAll('.algo-btn').forEach(b => {
    b.classList.toggle('selected', b.dataset.algo === algo);
  });
  loadAlgorithmInfo(algo);
}

function selectMode(mode) {
  state.selectedMode = mode;
  document.querySelectorAll('.mode-btn').forEach(b => {
    b.classList.toggle('selected', b.dataset.mode === mode);
  });
}

function updateArraySize(val) {
  state.arraySize = parseInt(val);
  document.getElementById('array-size-val').textContent = val;
}

function updateSpeedConfig(val) {
  const speeds = [0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4, 6, 8];
  const s = speeds[parseInt(val) - 1] || 1;
  state.speed = s;
  document.getElementById('speed-config-val').textContent = s + '×';
  document.getElementById('speed-label').textContent = s + '×';
  document.getElementById('speed-slider').value = val;
}

function changeSpeed(val) {
  const speeds = [0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4, 6, 8];
  const s = speeds[parseInt(val) - 1] || 1;
  state.speed = s;
  document.getElementById('speed-label').textContent = s + '×';
  document.getElementById('speed-config-val').textContent = s + '×';
  document.getElementById('speed-config-slider').value = val;
  if (state.isPlaying) {
    stopAutoPlay();
    startAutoPlay();
  }
}

function loadAlgorithmInfo(algo) {
  const info = ALGO_INFO_DEFAULT[algo];
  if (!info) return;

  const tc = { best: info.best, average: info.average, worst: info.worst };
  document.getElementById('info-best').textContent  = tc.best;
  document.getElementById('info-worst').textContent = tc.worst;
  document.getElementById('info-avg').textContent   = tc.average;
  document.getElementById('info-space').textContent = info.space;
  document.getElementById('info-stable').textContent = info.stable ? '✅ Yes' : '❌ No';
  document.getElementById('info-concept').textContent = info.concept;
  document.getElementById('info-description').textContent = info.description;
  document.getElementById('info-funfact').textContent = '🤔 ' + (info.fun_fact || '');

  // Also try fetching live from API
  fetch(`${API_BASE}/api/algorithms/${algo}`)
    .then(r => r.ok ? r.json() : null)
    .then(data => {
      if (!data) return;
      document.getElementById('info-best').textContent  = data.time_complexity?.best  || tc.best;
      document.getElementById('info-worst').textContent = data.time_complexity?.worst || tc.worst;
      document.getElementById('info-avg').textContent   = data.time_complexity?.average || tc.average;
      document.getElementById('info-space').textContent = data.space_complexity || info.space;
      document.getElementById('info-stable').textContent = data.stable ? '✅ Yes' : '❌ No';
      document.getElementById('info-concept').textContent = data.key_concept || info.concept;
      document.getElementById('info-description').textContent = data.description || info.description;
      document.getElementById('info-funfact').textContent = '🤔 ' + (data.fun_fact || info.fun_fact || '');
    })
    .catch(() => {});
}

// ─────────────────────────────────────────────────────────────
// GAME START
// ─────────────────────────────────────────────────────────────
async function startGame() {
  const btn = document.getElementById('btn-start-game');
  btn.textContent = '⏳ Loading...';
  btn.disabled = true;

  stopAutoPlay();
  clearTimerInterval();
  resetSelectedBars();

  try {
    const resp = await fetch(`${API_BASE}/api/sessions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        algorithm: state.selectedAlgo,
        mode: state.selectedMode,
        array_size: state.arraySize,
      }),
    });

    if (!resp.ok) throw new Error('Failed to create session');
    const data = await resp.json();

    // Store session info
    state.sessionId  = data.session_id;
    state.steps      = [];
    state.totalSteps = data.total_steps;
    state.currentStep = data.current_step_index || data.puzzle_start_step || 0;
    state.currentArray = data.current_array;
    state.score      = 0;
    state.stepsCorrect = 0;
    state.stepsWrong   = 0;
    state.gameStatus   = 'running';
    state.timeLimit    = data.time_limit;
    state.isPlaying    = false;
    state.elapsedTime  = 0;
    state.startTime    = Date.now();

    // Fetch all steps upfront for learn mode and scrubber
    await fetchAllSteps();

    // Setup UI based on mode
    setupModeUI();

    // Initial visualization
    if (state.steps.length > 0) {
      const firstStep = state.steps[state.currentStep] || state.steps[0];
      renderBars(firstStep.array_state, [], []);
      updateExplanationPanel(firstStep);
    } else {
      renderBars(state.currentArray, [], []);
    }

    updateHUDFromState();
    updateControlButtons();

    // Start WebSocket for real-time updates
    connectWebSocket(state.sessionId);

    // Start timer
    startTimerInterval();

    // Auto-start play in learn mode
    if (state.selectedMode === 'learn') {
      setTimeout(() => startAutoPlay(), 600);
    }

    visualizerCard().classList.add('active');
    showToast('🎮 Game started! ' + (MODE_INFO[state.selectedMode]?.instruction || ''), 'complete', 3500);

  } catch (err) {
    console.error('Start game error:', err);
    showToast('❌ Could not connect to backend. Is the server running?', 'incorrect', 4000);
  } finally {
    btn.textContent = '🚀 Start Game';
    btn.disabled = false;
  }
}

async function fetchAllSteps() {
  try {
    const resp = await fetch(`${API_BASE}/api/algorithms/${state.selectedAlgo}/steps?size=${state.arraySize}`);
    if (!resp.ok) return;
    const data = await resp.json();
    state.steps      = data.steps || [];
    state.totalSteps = data.total_steps || state.steps.length;
    state.currentArray = data.array || state.currentArray;

    // For puzzle mode, advance partial state
    if (state.selectedMode === 'puzzle') {
      const puzzleStep = Math.floor(state.totalSteps * 0.4);
      state.currentStep = puzzleStep;
    } else {
      state.currentStep = 0;
    }

    // Setup scrubber
    const scrubber = document.getElementById('step-scrubber');
    scrubber.max = Math.max(0, state.totalSteps - 1);
    scrubber.value = state.currentStep;
    updateStepCounter();
  } catch(e) {
    console.warn('Could not pre-fetch steps:', e);
  }
}

function setupModeUI() {
  const mode = state.selectedMode;
  const isChallenge = ['challenge', 'time_attack', 'puzzle'].includes(mode);

  // Show/hide panels
  el('challenge-panel').style.display = isChallenge ? 'block' : 'none';
  el('step-scrubber-wrap').style.display = mode === 'learn' ? 'flex' : 'none';
  el('hud-timer-wrap').style.display = mode === 'time_attack' ? 'flex' : 'none';
  el('hud-timer-divider').style.display = mode === 'time_attack' ? 'block' : 'none';
  el('header-timer-chip').style.display = mode === 'time_attack' ? 'flex' : 'none';

  // Prev/Next only in learn mode
  el('btn-prev').style.display = mode === 'learn' ? '' : 'none';
  el('btn-next').style.display = mode === 'learn' ? '' : 'none';
  el('btn-play-pause').textContent = mode === 'learn' ? '▶ Play' : '▶ Auto';

  // Update challenge instructions
  if (isChallenge) {
    el('challenge-instructions').textContent = MODE_INFO[mode]?.instruction || '';
  }
}

// ─────────────────────────────────────────────────────────────
// CONTROLS
// ─────────────────────────────────────────────────────────────
function togglePlayPause() {
  if (state.isPlaying) {
    stopAutoPlay();
    if (state.selectedMode === 'learn') wsSend({ action: 'stop_auto_play' });
  } else {
    startAutoPlay();
  }
}

function startAutoPlay() {
  if (!state.sessionId || state.gameStatus === 'complete') return;
  state.isPlaying = true;
  updatePlayPauseBtn();
  updateControlButtons();

  if (state.steps.length > 0) {
    // Local auto-play using pre-fetched steps
    runLocalAutoPlay();
  } else {
    // Delegate to backend via WS
    wsSend({ action: 'auto_play', speed: state.speed });
  }
}

function runLocalAutoPlay() {
  const delay = Math.max(100, 1200 / state.speed);

  function tick() {
    if (!state.isPlaying || state.currentStep >= state.totalSteps - 1) {
      state.isPlaying = false;
      updatePlayPauseBtn();
      updateControlButtons();
      return;
    }
    state.currentStep++;
    const step = state.steps[state.currentStep];
    if (step) {
      renderFromStep(step);
      updateStepCounter();
      updateHUDFromState();
    }
    state.autoPlayTimer = setTimeout(tick, delay);
  }

  tick();
}

function stopAutoPlay() {
  state.isPlaying = false;
  if (state.autoPlayTimer) { clearTimeout(state.autoPlayTimer); state.autoPlayTimer = null; }
  updatePlayPauseBtn();
  updateControlButtons();
}

function nextStep() {
  stopAutoPlay();
  if (state.steps.length > 0) {
    state.currentStep = Math.min(state.currentStep + 1, state.totalSteps - 1);
    renderFromStep(state.steps[state.currentStep]);
    updateStepCounter();
    updateHUDFromState();
  } else {
    wsSend({ action: 'next_step' });
  }
}

function prevStep() {
  stopAutoPlay();
  if (state.steps.length > 0) {
    state.currentStep = Math.max(state.currentStep - 1, 0);
    renderFromStep(state.steps[state.currentStep]);
    updateStepCounter();
    updateHUDFromState();
  } else {
    wsSend({ action: 'prev_step' });
  }
}

function scrubToStep(val) {
  const idx = parseInt(val);
  state.currentStep = idx;
  if (state.steps[idx]) {
    renderFromStep(state.steps[idx]);
    updateStepCounter();
    updateHUDFromState();
  }
}

function resetGame() {
  stopAutoPlay();
  clearTimerInterval();
  resetSelectedBars();

  if (state.sessionId) {
    fetch(`${API_BASE}/api/sessions/${state.sessionId}/reset`, { method: 'POST' })
      .catch(() => {});
  }

  state.currentStep  = state.selectedMode === 'puzzle' ? Math.floor(state.totalSteps * 0.4) : 0;
  state.score        = 0;
  state.stepsCorrect = 0;
  state.stepsWrong   = 0;
  state.isPlaying    = false;
  state.gameStatus   = 'running';
  state.elapsedTime  = 0;
  state.startTime    = Date.now();

  const step = state.steps[state.currentStep];
  if (step) {
    renderFromStep(step);
  }

  updateHUDFromState();
  updateStepCounter();
  updateControlButtons();
  startTimerInterval();

  showToast('↺ Game reset!', 'complete', 2000);
}

function updateControlButtons() {
  const running = !!state.sessionId;
  el('btn-play-pause').disabled = !running;
  el('btn-reset').disabled = !running;
  el('btn-prev').disabled = !running || state.currentStep <= 0;
  el('btn-next').disabled = !running || state.currentStep >= state.totalSteps - 1;
}

function updatePlayPauseBtn() {
  const btn = el('btn-play-pause');
  if (state.isPlaying) {
    btn.textContent = '⏸ Pause';
    btn.classList.add('primary');
  } else {
    btn.textContent = state.selectedMode === 'learn' ? '▶ Play' : '▶ Auto';
    btn.classList.remove('primary');
  }
}

// ─────────────────────────────────────────────────────────────
// VISUALIZATION
// ─────────────────────────────────────────────────────────────
function renderFromStep(step) {
  if (!step) return;
  const activeIndices = step.indices || [];
  const sortedIndices = step.sorted_indices || [];
  const arr = step.array_state || state.currentArray;

  // Determine bar types
  const typeMap = {};
  const stepType = step.type;

  sortedIndices.forEach(i => { typeMap[i] = 'sorted'; });

  if (stepType === 'compare') {
    activeIndices.forEach(i => { typeMap[i] = 'compare'; });
    Audio.compare();
  } else if (stepType === 'swap') {
    activeIndices.forEach(i => { typeMap[i] = 'swap'; });
    Audio.swap();
  } else if (stepType === 'pivot_select' || stepType === 'pivot_place') {
    activeIndices.forEach(i => { typeMap[i] = 'pivot'; });
  } else if (stepType === 'pick_key') {
    activeIndices.forEach(i => { typeMap[i] = 'key'; });
  } else if (stepType === 'find_min_start' || stepType === 'new_minimum') {
    activeIndices.forEach(i => { typeMap[i] = 'minimum'; });
    if (step.min_index !== undefined && step.min_index !== null) typeMap[step.min_index] = 'minimum';
  } else if (stepType === 'insert' || stepType === 'merge_complete') {
    activeIndices.forEach(i => { typeMap[i] = 'insert'; });
    Audio.sorted();
  } else if (stepType === 'place') {
    activeIndices.forEach(i => { typeMap[i] = 'place'; });
  } else if (stepType === 'shift') {
    activeIndices.forEach(i => { typeMap[i] = 'key'; });
  } else if (stepType === 'complete') {
    arr.forEach((_, i) => { typeMap[i] = 'sorted'; });
    Audio.complete();
  } else if (stepType === 'sorted_partial') {
    // already handled above via sortedIndices
  }

  renderBars(arr, activeIndices, sortedIndices, typeMap);
  updateExplanationPanel(step);
  state.currentArray = arr;
  
  // Call smart voice narrator
  if (typeof VoiceEngine !== 'undefined') {
    VoiceEngine.narrateStep(step, state.selectedMode);
  }
}

function renderBars(arr, activeIndices = [], sortedIndices = [], typeMap = {}) {
  const container = el('bars-container');
  const maxVal = Math.max(...arr, 1);
  const containerH = 260;

  // Rebuild DOM or update existing bars
  const existing = container.querySelectorAll('.bar-wrapper');
  const needRebuild = existing.length !== arr.length;

  if (needRebuild) {
    container.innerHTML = '';
    arr.forEach((val, i) => {
      const wrapper = document.createElement('div');
      wrapper.className = 'bar-wrapper';
      wrapper.id = `bar-wrapper-${i}`;
      wrapper.onclick = () => onBarClick(i);

      const bar = document.createElement('div');
      bar.className = 'bar default';
      bar.id = `bar-${i}`;

      const valueLabel = document.createElement('div');
      valueLabel.className = 'bar-value';
      valueLabel.id = `bar-value-${i}`;
      valueLabel.textContent = val;

      const indexLabel = document.createElement('div');
      indexLabel.className = 'bar-index';
      indexLabel.textContent = i;

      wrapper.appendChild(bar);
      wrapper.appendChild(valueLabel);
      wrapper.appendChild(indexLabel);
      container.appendChild(wrapper);
    });
  }

  // Update heights and colors
  arr.forEach((val, i) => {
    const bar = document.getElementById(`bar-${i}`);
    const valEl = document.getElementById(`bar-value-${i}`);
    const wrapEl = document.getElementById(`bar-wrapper-${i}`);
    if (!bar) return;

    const heightPct = (val / maxVal) * containerH;
    bar.style.height = `${Math.max(4, heightPct)}px`;

    if (valEl) valEl.textContent = val;

    // Set bar class
    const barType = typeMap[i] || 'default';
    bar.className = 'bar ' + barType;

    // Highlight selected bars in challenge mode
    if (state.selectedBars.includes(i)) {
      bar.classList.add('selected');
    }

    // Wrapper highlight
    if (wrapEl) {
      wrapEl.style.filter = activeIndices.includes(i)
        ? 'drop-shadow(0 0 8px currentColor)'
        : '';
    }
  });
}

// ─────────────────────────────────────────────────────────────
// STEP & HUD UPDATES
// ─────────────────────────────────────────────────────────────
function updateStepDisplay(step, sessionData) {
  if (!step) return;
  renderFromStep(step);
  if (sessionData) {
    state.currentStep = sessionData.current_step_index || 0;
    updateHUDFromSessionData(sessionData);
  }
  updateStepCounter();
}

function updateHUD(sessionData) {
  updateHUDFromSessionData(sessionData);
}

function updateHUDFromSessionData(data) {
  if (!data) return;
  state.score = data.score || 0;
  state.stepsCorrect = data.steps_correct || 0;
  state.stepsWrong   = data.steps_wrong || 0;
  state.currentStep  = data.current_step_index || 0;
  state.totalSteps   = data.total_steps || state.totalSteps;
  renderHUDValues();
}

function updateHUDFromState() {
  renderHUDValues();
}

function renderHUDValues() {
  el('hud-score').textContent   = state.score;
  el('hud-correct').textContent = state.stepsCorrect;
  el('hud-wrong').textContent   = state.stepsWrong;
  el('hud-step').textContent    = `${state.currentStep} / ${state.totalSteps}`;
  el('header-score-val').textContent = state.score;

  const pct = state.totalSteps > 0 ? Math.round((state.currentStep / state.totalSteps) * 100) : 0;
  el('hud-progress-bar').style.width = pct + '%';
  el('hud-progress-pct').textContent = pct + '%';

  // Scrubber sync
  const scrubber = document.getElementById('step-scrubber');
  if (scrubber && !scrubber.matches(':active')) scrubber.value = state.currentStep;
  updateStepCounter();
}

function updateStepCounter() {
  el('step-counter-label').textContent = `${state.currentStep} / ${Math.max(state.totalSteps - 1, 0)}`;
}

function updateExplanationPanel(step) {
  if (!step) return;
  const typeInfo = STEP_TYPE_LABELS[step.type] || { label: step.type, emoji: '📌', badge: 'type-badge-default' };

  const badge = el('explanation-badge');
  badge.className = `explanation-type-badge ${typeInfo.badge}`;
  badge.innerHTML = `${typeInfo.emoji} ${typeInfo.label}`;

  el('explanation-text').textContent = step.explanation || '';
  el('explanation-text').style.animation = 'none';
  requestAnimationFrame(() => { el('explanation-text').style.animation = ''; });
}

// ─────────────────────────────────────────────────────────────
// CHALLENGE MODE
// ─────────────────────────────────────────────────────────────
function onBarClick(index) {
  const mode = state.selectedMode;
  if (!['challenge', 'time_attack', 'puzzle'].includes(mode)) return;
  if (state.gameStatus !== 'running') return;

  const idx = state.selectedBars.indexOf(index);
  if (idx !== -1) {
    state.selectedBars.splice(idx, 1);
  } else {
    if (state.selectedBars.length >= 2) state.selectedBars.shift();
    state.selectedBars.push(index);
  }

  // Animate click
  const wrapper = el(`bar-wrapper-${index}`);
  if (wrapper) {
    wrapper.classList.add('clicked');
    setTimeout(() => wrapper.classList.remove('clicked'), 300);
  }

  updateSelectedInfo();
  updateActionButtons();
  renderBars(state.currentArray, state.selectedBars, [], computeTypeMap());
  Audio.tick();
}

function computeTypeMap() {
  const tm = {};
  // Re-apply sorted from current step
  const step = state.steps[state.currentStep];
  const sorted = (step?.sorted_indices) || [];
  sorted.forEach(i => { tm[i] = 'sorted'; });
  return tm;
}

function updateSelectedInfo() {
  const sel = state.selectedBars;
  if (sel.length === 0) {
    el('selected-info').textContent = 'Selected: none — click bars to select them';
  } else if (sel.length === 1) {
    el('selected-info').textContent = `Selected: [${sel[0]}] = ${state.currentArray[sel[0]]} — select one more`;
  } else {
    el('selected-info').textContent = `Selected: [${sel[0]}]=${state.currentArray[sel[0]]} and [${sel[1]}]=${state.currentArray[sel[1]]}`;
  }
}

function updateActionButtons() {
  const ready = state.selectedBars.length === 2;
  el('btn-compare').disabled = !ready;
  el('btn-swap').disabled    = !ready;
}

function resetSelectedBars() {
  state.selectedBars = [];
  el('selected-info').textContent = 'Selected: none';
  el('btn-compare').disabled = true;
  el('btn-swap').disabled    = true;
}

async function submitCompare() { await submitChallengeAction('compare'); }
async function submitSwap()    { await submitChallengeAction('swap'); }

async function submitChallengeAction(actionType) {
  if (!state.sessionId || state.selectedBars.length < 2) return;
  const indices = [...state.selectedBars];

  try {
    const resp = await fetch(`${API_BASE}/api/sessions/${state.sessionId}/action`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action_type: actionType, indices }),
    });

    const data = await resp.json();
    handleChallengeFeedback(data);
  } catch(e) {
    console.error('Action submit error:', e);
  }
}

function handleChallengeFeedback(data) {
  resetSelectedBars();

  if (data.feedback === 'correct') {
    if (typeof VoiceEngine !== 'undefined') VoiceEngine.narrateFeedback('correct');
    
    state.score = data.score;
    state.stepsCorrect = data.steps_correct;
    state.currentArray = data.current_array || state.currentArray;
    const step = data.step_just_done;
    if (step) renderFromStep(step);
    updateHUDFromSessionData(data);
    showToast(data.message || '✅ Correct!', 'correct');
    Audio.correct();

    // Animate score
    el('hud-score').classList.remove('score-pop');
    requestAnimationFrame(() => el('hud-score').classList.add('score-pop'));

    if (data.next_step) {
      const ns = data.next_step;
      // Show array state preview
      if (ns.array_state) renderBars(ns.array_state, [], ns.sorted_indices || [], {});
    }

  } else if (data.feedback === 'incorrect') {
    if (typeof VoiceEngine !== 'undefined') VoiceEngine.narrateFeedback('wrong');

    state.score = data.score;
    state.stepsWrong = data.steps_wrong;
    updateHUDFromSessionData(data);
    showToast(data.hint || data.message || '❌ Incorrect!', 'incorrect');
    Audio.wrong();

    // Shake bars
    shakeActiveIndices(state.selectedBars);

  } else if (data.feedback === 'complete') {
    handleCompletion(data);

  } else if (data.feedback === 'timeout') {
    if (typeof VoiceEngine !== 'undefined') VoiceEngine.narrateFeedback('timeout');

    clearTimerInterval();
    showToast('⏰ Time\'s up!', 'incorrect', 4000);
    state.gameStatus = 'complete';
  }

  state.stepsCorrect = data.steps_correct || state.stepsCorrect;
  state.stepsWrong   = data.steps_wrong   || state.stepsWrong;
  renderHUDValues();
}

function shakeActiveIndices(indices) {
  indices.forEach(i => {
    const bar = el(`bar-${i}`);
    if (bar) {
      bar.style.animation = 'none';
      bar.getBoundingClientRect();
      bar.style.animation = 'bar-shake 0.4s ease';
    }
  });
}

async function useHint() {
  if (!state.sessionId) return;
  try {
    const resp = await fetch(`${API_BASE}/api/sessions/${state.sessionId}/hint`, {
      method: 'POST',
    });
    const data = await resp.json();
    handleHintResponse(data);
  } catch(e) {
    console.error('Hint error:', e);
  }
}

function handleHintResponse(data) {
  if (data.error) { showToast(data.error, 'incorrect'); return; }
  Audio.hint();
  
  if (typeof VoiceEngine !== 'undefined') VoiceEngine.narrateFeedback('hint');

  const hints = [];
  if (data.hint_type) hints.push(`Action: ${data.hint_type.toUpperCase()}`);
  if (data.hint_indices?.length) hints.push(`Indices: [${data.hint_indices.join(', ')}]`);
  if (data.hint_explanation) hints.push(data.hint_explanation);

  showToast('💡 ' + hints.join(' — '), 'hint', 4000);
  state.score = data.score || state.score;
  updateHUDFromSessionData(data);

  // Visually highlight hint indices
  if (data.hint_indices?.length) {
    const step = { type: data.hint_type, indices: data.hint_indices, array_state: state.currentArray, sorted_indices: [] };
    renderFromStep(step);
    setTimeout(() => {
      const curStep = state.steps[state.currentStep];
      if (curStep) renderFromStep(curStep);
    }, 2000);
  }
}

// ─────────────────────────────────────────────────────────────
// COMPLETION
// ─────────────────────────────────────────────────────────────
function handleCompletion(data) {
  clearTimerInterval();
  stopAutoPlay();
  state.gameStatus = 'complete';
  state.score = data.final_score || data.score || state.score;

  Audio.complete();

  // Mark all bars as sorted
  setTimeout(() => {
    renderBars(data.final_array || state.currentArray, [], Array.from({length: state.currentArray.length}, (_,i)=>i), {});
  }, 300);

  // Save to leaderboard
  const record = {
    algorithm: state.selectedAlgo,
    mode: state.selectedMode,
    score: state.score,
    accuracy: data.accuracy || 100,
    time_taken: data.elapsed_time || 0,
    steps_correct: data.steps_correct || state.stepsCorrect,
    timestamp: Date.now(),
  };
  state.leaderboard.push(record);
  state.leaderboard.sort((a,b) => b.score - a.score);
  state.leaderboard = state.leaderboard.slice(0, 50);
  localStorage.setItem('sortingGameLB', JSON.stringify(state.leaderboard));

  // Submit to backend
  if (state.sessionId) {
    fetch(`${API_BASE}/api/sessions/${state.sessionId}/submit-score`, { method: 'POST' }).catch(() => {});
  }

  setTimeout(() => showCompletionModal(data), 600);
}

function showCompletionModal(data) {
  const accuracy = data.accuracy || 100;
  const elapsed  = data.elapsed_time || 0;
  const correctCount = data.steps_correct || state.stepsCorrect;

  el('modal-emoji').textContent = accuracy >= 80 ? '🏆' : accuracy >= 50 ? '🎉' : '💪';
  el('modal-title').textContent = 'Algorithm Complete!';
  el('modal-subtitle').textContent = accuracy >= 90
    ? 'Flawless performance! You\'re a sorting master!'
    : accuracy >= 70
    ? 'Great job! Keep practicing to improve.'
    : 'Nice effort! Try again to boost your accuracy.';

  el('modal-score').textContent = state.score;
  el('modal-accuracy').textContent = accuracy + '%';
  el('modal-time').textContent = formatTime(elapsed);
  el('modal-correct').textContent = correctCount;

  // Bonus breakdown
  const bonusList = el('bonus-list');
  bonusList.innerHTML = '';
  const bonuses = [
    { label: 'Base Score', val: state.stepsCorrect * 10 },
    { label: 'Completion Bonus', val: data.completion_bonus || 50 },
    ...(data.no_mistake_bonus ? [{ label: '🌟 No-Mistake Bonus', val: data.no_mistake_bonus }] : []),
    ...(data.time_bonus ? [{ label: '⏱ Time Bonus', val: data.time_bonus }] : []),
  ];

  bonuses.forEach(b => {
    const row = document.createElement('div');
    row.className = 'bonus-item';
    row.innerHTML = `<span class="bonus-item-label">${b.label}</span><span class="bonus-item-value">+${b.val}</span>`;
    bonusList.appendChild(row);
  });

  el('modal-overlay').classList.add('show');
}

function closeModal(e) {
  if (!e || e.target === el('modal-overlay')) {
    el('modal-overlay').classList.remove('show');
  }
}

function restartGame() {
  el('modal-overlay').classList.remove('show');
  startGame();
}

// ─────────────────────────────────────────────────────────────
// TIMER
// ─────────────────────────────────────────────────────────────
function startTimerInterval() {
  clearTimerInterval();
  state.startTime = Date.now();

  state.timerInterval = setInterval(() => {
    state.elapsedTime = (Date.now() - state.startTime) / 1000;

    if (state.timeLimit) {
      const remaining = Math.max(0, state.timeLimit - state.elapsedTime);
      const formatted = formatTime(remaining);
      el('hud-timer').textContent = formatted;
      el('header-timer-val').textContent = formatted;

      // Warning colors
      if (remaining <= 10) {
        el('hud-timer').style.color = 'var(--error)';
        if (Math.floor(remaining) !== Math.floor(remaining + 0.1)) Audio.tick();
      } else if (remaining <= 30) {
        el('hud-timer').style.color = 'var(--warning)';
      }

      if (remaining <= 0 && state.gameStatus === 'running') {
        clearTimerInterval();
        showToast('⏰ Time\'s up!', 'incorrect', 4000);
        state.gameStatus = 'complete';
      }
    }
  }, 100);
}

function clearTimerInterval() {
  if (state.timerInterval) { clearInterval(state.timerInterval); state.timerInterval = null; }
}

function formatTime(seconds) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m.toString().padStart(2,'0')}:${s.toString().padStart(2,'0')}`;
}

// ─────────────────────────────────────────────────────────────
// LEADERBOARD
// ─────────────────────────────────────────────────────────────
function renderLeaderboard() {
  const container = el('leaderboard-list');
  if (!state.leaderboard.length) {
    container.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:30px;font-size:14px;">No scores yet. Play a game to appear here!</p>';
    return;
  }

  const algoEmojis = { bubble:'🫧', selection:'🔍', insertion:'🃏', merge:'🔗', quick:'⚡' };
  const modeEmojis = { learn:'🎥', challenge:'🧠', time_attack:'⏱', puzzle:'🧩' };

  container.innerHTML = state.leaderboard.slice(0, 20).map((r, i) => {
    const rankClass = i === 0 ? 'top1' : i === 1 ? 'top2' : i === 2 ? 'top3' : '';
    const rankDisplay = i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : `#${i+1}`;
    const date = new Date(r.timestamp).toLocaleDateString();
    return `
      <div class="leaderboard-row">
        <span class="lb-rank ${rankClass}">${rankDisplay}</span>
        <span class="lb-algo">${algoEmojis[r.algorithm]||'🧮'} ${r.algorithm.charAt(0).toUpperCase()+r.algorithm.slice(1)}</span>
        <span class="lb-mode">${modeEmojis[r.mode]||'🎮'} ${r.mode.replace('_',' ')}</span>
        <span style="color:var(--text-muted);font-size:11px;">${r.accuracy||100}% acc · ${date}</span>
        <span class="lb-score">${r.score}</span>
      </div>
    `;
  }).join('');
}

// ─────────────────────────────────────────────────────────────
// TOAST NOTIFICATIONS
// ─────────────────────────────────────────────────────────────
let toastTimeout = null;

function showToast(message, type = 'complete', duration = TOAST_DURATION) {
  const toast = el('feedback-toast');
  toast.className = `feedback-toast ${type}`;
  toast.textContent = message;

  if (toastTimeout) clearTimeout(toastTimeout);
  requestAnimationFrame(() => {
    toast.classList.add('show');
    toastTimeout = setTimeout(() => toast.classList.remove('show'), duration);
  });
}

// ─────────────────────────────────────────────────────────────
// UTILITIES
// ─────────────────────────────────────────────────────────────
function el(id) { return document.getElementById(id); }
function visualizerCard() { return el('visualizer-card'); }

// Shake animation CSS injection
const shakeStyle = document.createElement('style');
shakeStyle.textContent = `
  @keyframes bar-shake {
    0%,100% { transform: translateX(0); }
    20%      { transform: translateX(-5px); }
    40%      { transform: translateX(5px); }
    60%      { transform: translateX(-4px); }
    80%      { transform: translateX(4px); }
  }
`;
document.head.appendChild(shakeStyle);

// ─────────────────────────────────────────────────────────────
// KEYBOARD SHORTCUTS
// ─────────────────────────────────────────────────────────────
document.addEventListener('keydown', (e) => {
  if (e.target.tagName === 'INPUT') return;
  switch(e.code) {
    case 'Space':
      e.preventDefault();
      if (state.sessionId) togglePlayPause();
      break;
    case 'ArrowRight':
      if (state.selectedMode === 'learn') nextStep();
      break;
    case 'ArrowLeft':
      if (state.selectedMode === 'learn') prevStep();
      break;
    case 'KeyR':
      if (state.sessionId) resetGame();
      break;
    case 'KeyH':
      if (['challenge','time_attack','puzzle'].includes(state.selectedMode)) useHint();
      break;
  }
});

// ─────────────────────────────────────────────────────────────
// VOICE ENGINE BINDINGS
// ─────────────────────────────────────────────────────────────
function toggleVoice(enabled) { 
  if (typeof VoiceEngine !== 'undefined') VoiceEngine.setEnabled(enabled); 
}
function updateVoiceSpeed(val) { 
  if (typeof VoiceEngine !== 'undefined') VoiceEngine.setSpeed(Number(val)); 
  const elVal = document.getElementById('voice-speed-val');
  if (elVal) elVal.textContent = Number(val).toFixed(1) + '×'; 
}
function changeVoice(val) { 
  if (typeof VoiceEngine !== 'undefined') VoiceEngine.setVoice(val); 
}

// ─────────────────────────────────────────────────────────────
// INIT
// ─────────────────────────────────────────────────────────────
(function init() {
  loadAlgorithmInfo('bubble');
  updateControlButtons();
  
  if (typeof VoiceEngine !== 'undefined') {
    VoiceEngine.init();
  }

  // Keyboard shortcut tooltip
  console.log('%c🎮 Sorting Algorithm Game Lab', 'font-size:20px;font-weight:bold;color:#6366f1');
  console.log('%cKeyboard shortcuts: Space=Play/Pause, ←/→=Step, R=Reset, H=Hint', 'color:#94a3b8');
})();
