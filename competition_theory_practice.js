(function theoryPlugin() {
  'use strict';

  const bank = window.COMPETITION_THEORY_BANK;
  if (!bank || !Array.isArray(bank.questions)) {
    console.error('理论题库数据未加载');
    return;
  }

  const STORAGE_KEY = 'ai_trainer_competition_theory_v1';
  const SETTINGS_KEY = 'ai_trainer_competition_theory_settings_v1';
  const CHOPPED_KEY = 'ai_trainer_competition_theory_chopped_v1';
  const EXAMS_KEY = 'ai_trainer_competition_theory_exams_v1';
  const DEFAULT_AUTO_NEXT_DELAY = 2;
  const TYPE_LABEL = { single: '单选题', multi: '多选题', fill: '填空题' };
  const TYPE_ORDER = ['all', 'single', 'multi', 'fill', 'wrong'];
  let filter = 'all';
  let categoryFilter = 'all';
  let keyword = '';
  let currentId = '';
  let autoNextTimer = null;

  // 60 分钟省赛理论模拟机考状态（单选60×1分 + 多选20×1.5分 + 填空10×1分 = 100分）
  let examSession = null;
  let examReviewRecord = null;
  let examTickId = null;

  function esc(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function normalizeFill(value) {
    return String(value == null ? '' : value)
      .trim().toLowerCase().replace(/\s+/g, '')
      .replace(/[，。；;！!？?]/g, '');
  }

  function loadState() {
    try {
      const value = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
      if (value && typeof value === 'object') return value;
    } catch (_) {}
    return {};
  }

  function saveState(state) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }

  function loadExams() {
    try {
      const arr = JSON.parse(localStorage.getItem(EXAMS_KEY) || '[]');
      return Array.isArray(arr) ? arr : [];
    } catch (_) { return []; }
  }

  function saveExams(list) {
    localStorage.setItem(EXAMS_KEY, JSON.stringify(list.slice(0, 30)));
  }

  function normalizeDelay(value) {
    const number = Number(value);
    if (!Number.isFinite(number)) return DEFAULT_AUTO_NEXT_DELAY;
    return Math.round(Math.max(0.5, Math.min(60, number)) * 10) / 10;
  }

  function loadSettings() {
    try {
      const value = JSON.parse(localStorage.getItem(SETTINGS_KEY) || '{}');
      return {
        autoNext: value && value.autoNext === true,
        delay: normalizeDelay(value && value.delay),
      };
    } catch (_) {
      return { autoNext: false, delay: DEFAULT_AUTO_NEXT_DELAY };
    }
  }

  function saveSettings(settings) {
    localStorage.setItem(SETTINGS_KEY, JSON.stringify({
      autoNext: settings.autoNext === true,
      delay: normalizeDelay(settings.delay),
    }));
  }

  function loadChopped() {
    try {
      const value = JSON.parse(localStorage.getItem(CHOPPED_KEY) || '[]');
      return new Set(Array.isArray(value) ? value : []);
    } catch (_) {
      return new Set();
    }
  }

  function saveChopped(chopped) {
    localStorage.setItem(CHOPPED_KEY, JSON.stringify(Array.from(chopped)));
  }

  function cancelAutoNext() {
    if (autoNextTimer) {
      clearTimeout(autoNextTimer);
      autoNextTimer = null;
    }
  }

  function stopExamTimer() {
    if (examTickId) {
      clearInterval(examTickId);
      examTickId = null;
    }
  }

  function fmtSec(sec) {
    sec = Math.max(0, Math.floor(sec));
    const m = Math.floor(sec / 60), s = sec % 60;
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  }

  function shuffle(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }

  function recordFor(id) {
    return loadState()[id] || null;
  }

  function categoryList() {
    const map = {};
    bank.questions.forEach(q => {
      const c = q.category || 'AI基础与原理';
      map[c] = (map[c] || 0) + 1;
    });
    return Object.entries(map).sort((a, b) => b[1] - a[1]);
  }

  function filteredQuestions() {
    const state = loadState();
    const chopped = loadChopped();
    const term = keyword.trim().toLowerCase();
    return bank.questions.filter(q => {
      if (chopped.has(q.id)) return false;
      if (categoryFilter !== 'all' && (q.category || 'AI基础与原理') !== categoryFilter) return false;
      if (filter === 'wrong') {
        const r = state[q.id];
        if (!r || r.lastCorrect !== false) return false;
      } else if (filter !== 'all' && q.type !== filter) {
        return false;
      }
      if (!term) return true;
      const haystack = [q.stem, q.category || ''].concat((q.options || []).map(x => x.text)).join(' ').toLowerCase();
      return haystack.includes(term);
    });
  }

  function firstPreferred(list) {
    if (!list.length) return null;
    if (currentId) {
      const existing = list.find(q => q.id === currentId);
      if (existing) return existing;
    }
    const state = loadState();
    return list.find(q => !state[q.id]) || list[0];
  }

  function currentQuestion() {
    const list = filteredQuestions();
    const q = firstPreferred(list);
    if (q) currentId = q.id;
    return { list, q };
  }

  function displayAnswer(q) {
    if (q.type === 'fill') return q.accepted.join(' / ');
    return q.answer.split('').map(letter => {
      const option = (q.options || []).find(x => x.key === letter);
      return option ? `${letter}. ${option.text}` : letter;
    }).join('；');
  }

  function stats() {
    const state = loadState();
    let answered = 0, correct = 0, wrong = 0;
    bank.questions.forEach(q => {
      const r = state[q.id];
      if (!r) return;
      answered += 1;
      if (r.lastCorrect) correct += 1;
      else wrong += 1;
    });
    return {
      answered,
      correct,
      wrong,
      rate: answered ? Math.round(correct * 100 / answered) : 0,
    };
  }

  function savedSelection(q, record) {
    if (!record) return q.type === 'multi' ? [] : '';
    if (q.type === 'multi') return Array.isArray(record.user) ? record.user : [];
    return record.user == null ? '' : record.user;
  }

  function optionHtml(q, saved) {
    const inputType = q.type === 'multi' ? 'checkbox' : 'radio';
    return (q.options || []).map(opt => {
      const checked = q.type === 'multi' ? saved.includes(opt.key) : saved === opt.key;
      return `<label class="theory-option"><input type="${inputType}" name="theoryAnswer" value="${esc(opt.key)}" ${checked ? 'checked' : ''}><span><b>${esc(opt.key)}.</b> ${esc(opt.text).replace(/\n/g, '<br>')}</span></label>`;
    }).join('');
  }

  function isCorrect(q, user) {
    if (q.type === 'fill') {
      const value = normalizeFill(user);
      return value !== '' && q.accepted.some(x => normalizeFill(x) === value);
    }
    if (q.type === 'multi') return Array.isArray(user) && user.slice().sort().join('') === q.answer;
    return user === q.answer;
  }

  // ===== 60 分钟省赛理论模拟机考 =====
  function startMockExam() {
    cancelAutoNext();
    const singles = shuffle(bank.questions.filter(q => q.type === 'single')).slice(0, 60);
    const multis = shuffle(bank.questions.filter(q => q.type === 'multi')).slice(0, 20);
    const fills = shuffle(bank.questions.filter(q => q.type === 'fill')).slice(0, 10);
    const questions = [
      ...singles.map(q => ({ ...q, points: 1 })),
      ...multis.map(q => ({ ...q, points: 1.5 })),
      ...fills.map(q => ({ ...q, points: 1 })),
    ];
    examReviewRecord = null;
    examSession = {
      id: 'theory_exam_' + Date.now(),
      startedAt: Date.now(),
      deadlineMs: Date.now() + 60 * 60 * 1000,
      questions,
      answers: {},
      marked: {},
      idx: 0,
      showSheet: true,
    };
    stopExamTimer();
    examTickId = setInterval(() => {
      if (!examSession) { stopExamTimer(); return; }
      const left = Math.ceil((examSession.deadlineMs - Date.now()) / 1000);
      const el = document.getElementById('theoryExamTimer');
      if (el) {
        el.textContent = fmtSec(left);
        el.classList.toggle('danger', left <= 300);
      }
      if (left <= 0) {
        stopExamTimer();
        submitMockExam(true);
      }
    }, 1000);
    render();
  }

  function captureCurrentExamInput(area) {
    if (!examSession || !area) return;
    const q = examSession.questions[examSession.idx];
    if (!q) return;
    if (q.type === 'fill') {
      const input = area.querySelector('#theoryFillInput');
      if (input) {
        const val = input.value.trim();
        if (val) examSession.answers[examSession.idx] = val;
        else delete examSession.answers[examSession.idx];
      }
    } else {
      const vals = Array.from(area.querySelectorAll('input[name="theoryAnswer"]:checked')).map(x => x.value).sort();
      if (q.type === 'multi') {
        if (vals.length) examSession.answers[examSession.idx] = vals;
        else delete examSession.answers[examSession.idx];
      } else if (vals[0]) {
        examSession.answers[examSession.idx] = vals[0];
      }
    }
  }

  function submitMockExam(autoSubmit = false) {
    if (!examSession) return;
    const area = document.getElementById('theoryArea');
    captureCurrentExamInput(area);
    const answeredCount = Object.keys(examSession.answers).length;
    const total = examSession.questions.length;
    if (!autoSubmit && !confirm(`当前已答 ${answeredCount} / ${total} 题，确认交卷评分吗？`)) return;

    stopExamTimer();
    let score = 0, correct = 0, wrong = 0, unanswered = 0;
    const state = loadState();
    const details = examSession.questions.map((q, idx) => {
      const user = examSession.answers[idx];
      const hasAns = q.type === 'multi' ? (Array.isArray(user) && user.length > 0) : (user !== undefined && String(user).trim() !== '');
      if (!hasAns) {
        unanswered++;
        return { id: q.id, user: null, ok: false, points: q.points };
      }
      const ok = isCorrect(q, user);
      if (ok) {
        correct++;
        score += q.points;
      } else {
        wrong++;
        const old = state[q.id] || { attempts: 0, correctAttempts: 0 };
        state[q.id] = {
          user,
          attempts: Number(old.attempts || 0) + 1,
          correctAttempts: Number(old.correctAttempts || 0),
          lastCorrect: false,
          updatedAt: Date.now(),
        };
      }
      return { id: q.id, user, ok, points: q.points };
    });
    saveState(state);

    score = Math.round(score * 10) / 10;
    const record = {
      id: examSession.id,
      finishedAt: Date.now(),
      elapsedSec: Math.max(1, Math.round((Date.now() - examSession.startedAt) / 1000)),
      score,
      correct,
      wrong,
      unanswered,
      total,
      passed: score >= 60,
      details,
    };
    const history = loadExams();
    history.unshift(record);
    saveExams(history);

    examSession = null;
    examReviewRecord = { record, idx: 0, wrongOnly: false };
    render();
  }

  function renderMockExam(area) {
    const q = examSession.questions[examSession.idx];
    const total = examSession.questions.length;
    const left = Math.max(0, Math.ceil((examSession.deadlineMs - Date.now()) / 1000));
    const answered = Object.keys(examSession.answers).length;
    const saved = examSession.answers[examSession.idx];
    const isMarked = !!examSession.marked[examSession.idx];
    const body = q.type === 'fill'
      ? `<input id="theoryFillInput" class="theory-fill" autocomplete="off" placeholder="输入答案" value="${esc(saved || '')}">`
      : `<div class="theory-options">${optionHtml(q, q.type === 'multi' ? (saved || []) : (saved || ''))}</div>`;

    const sheet = examSession.showSheet ? `<div class="theory-card"><b>答题卡（已答 ${answered}/${total} · 单选1-60 / 多选61-80 / 填空81-90）</b><div class="theory-exam-sheet">${
      examSession.questions.map((_, i) => {
        const done = examSession.answers[i] !== undefined;
        const cur = i === examSession.idx;
        const mk = !!examSession.marked[i];
        return `<button type="button" class="theory-dot${done ? ' done' : ''}${cur ? ' cur' : ''}${mk ? ' marked' : ''}" data-exam-jump="${i}">${i + 1}</button>`;
      }).join('')
    }</div></div>` : '';

    area.innerHTML = `
      <div class="theory-shell">
        <div class="theory-exam-bar">
          <b>省赛理论模拟机考（60 分钟 · 满分 100 分）</b>
          <span>第 ${examSession.idx + 1} / ${total} 题 · 本题 ${q.points} 分</span>
          <span id="theoryExamTimer" class="theory-exam-timer${left <= 300 ? ' danger' : ''}">${fmtSec(left)}</span>
          <button class="btn ok" data-exam-action="submit">交卷评分</button>
          <button class="btn" data-exam-action="abort">退出考试</button>
        </div>
        <div class="theory-card">
          <div class="theory-card-head">
            <div><span class="theory-badge">${esc(TYPE_LABEL[q.type])}</span><span class="theory-cat-badge">${esc(q.category || 'AI基础与原理')}</span> <b>第 ${examSession.idx + 1} 题（${q.points} 分）</b></div>
            <button class="btn small ${isMarked ? 'warn' : ''}" data-exam-action="mark">${isMarked ? '★ 已标记' : '☆ 标记本题'}</button>
          </div>
          <div class="theory-stem">${esc(q.stem)}</div>
          ${body}
          <div class="theory-actions">
            <button class="btn" data-exam-action="prev" ${examSession.idx === 0 ? 'disabled' : ''}>上一题</button>
            <button class="btn primary" data-exam-action="next" ${examSession.idx === total - 1 ? 'disabled' : ''}>下一题</button>
            <button class="btn" data-exam-action="toggle-sheet">${examSession.showSheet ? '收起答题卡' : '展开答题卡'}</button>
          </div>
        </div>
        ${sheet}
      </div>`;

    area.querySelectorAll('input[name="theoryAnswer"]').forEach(el => {
      el.addEventListener('change', () => {
        captureCurrentExamInput(area);
        render();
      });
    });
    const fill = area.querySelector('#theoryFillInput');
    if (fill) {
      fill.addEventListener('input', () => captureCurrentExamInput(area));
      fill.addEventListener('keydown', e => {
        if (e.key === 'Enter' && examSession.idx < total - 1) {
          captureCurrentExamInput(area);
          examSession.idx++;
          render();
        }
      });
    }
    area.querySelectorAll('[data-exam-jump]').forEach(btn => {
      btn.addEventListener('click', () => {
        captureCurrentExamInput(area);
        examSession.idx = Number(btn.dataset.examJump);
        render();
      });
    });
    area.querySelectorAll('[data-exam-action]').forEach(btn => {
      btn.addEventListener('click', () => {
        const act = btn.dataset.examAction;
        captureCurrentExamInput(area);
        if (act === 'prev' && examSession.idx > 0) { examSession.idx--; render(); }
        else if (act === 'next' && examSession.idx < total - 1) { examSession.idx++; render(); }
        else if (act === 'mark') { examSession.marked[examSession.idx] = !examSession.marked[examSession.idx]; render(); }
        else if (act === 'toggle-sheet') { examSession.showSheet = !examSession.showSheet; render(); }
        else if (act === 'submit') submitMockExam(false);
        else if (act === 'abort') {
          if (confirm('确定放弃本次模拟机考并返回刷题吗？')) {
            stopExamTimer();
            examSession = null;
            render();
          }
        }
      });
    });
  }

  function renderExamReview(area) {
    const rec = examReviewRecord.record;
    const byId = new Map(bank.questions.map(q => [q.id, q]));
    const items = rec.details
      .map((d, origIdx) => ({ ...d, origIdx, q: byId.get(d.id) }))
      .filter(x => x.q && (!examReviewRecord.wrongOnly || !x.ok));
    const idx = Math.max(0, Math.min(examReviewRecord.idx, Math.max(0, items.length - 1)));
    examReviewRecord.idx = idx;
    const cur = items[idx];

    const detailHtml = cur ? (() => {
      const q = cur.q;
      const userDisp = cur.user == null ? '未作答' : (Array.isArray(cur.user) ? cur.user.join('') : String(cur.user));
      const opts = q.type === 'fill' ? '' : `<div class="theory-options">${(q.options || []).map(o => `<div class="theory-option"><span><b>${esc(o.key)}.</b> ${esc(o.text)}</span></div>`).join('')}</div>`;
      return `
        <div class="theory-card">
          <div class="theory-card-head">
            <div><span class="theory-badge">${esc(TYPE_LABEL[q.type])}</span><span class="theory-cat-badge">${esc(q.category || 'AI基础与原理')}</span> <b>原卷第 ${cur.origIdx + 1} 题（${cur.points} 分）</b></div>
            <div class="theory-position">当前第 ${idx + 1} / ${items.length} 题</div>
          </div>
          <div class="theory-stem">${esc(q.stem)}</div>
          ${opts}
          <div class="theory-feedback ${cur.ok ? 'ok' : 'bad'}">
            <b>${cur.ok ? '✓ 回答正确' : '✗ 回答错误 / 未答'}</b>（你的答案：${esc(userDisp)}）<br>
            正确答案：${esc(displayAnswer(q))}
            ${q.explanation ? `<div class="theory-explanation"><b>解析：</b>${esc(q.explanation)}</div>` : ''}
          </div>
          <div class="theory-actions">
            <button class="btn" data-rev-action="prev" ${idx === 0 ? 'disabled' : ''}>上一题</button>
            <button class="btn primary" data-rev-action="next" ${idx >= items.length - 1 ? 'disabled' : ''}>下一题</button>
          </div>
        </div>`;
    })() : '<div class="theory-empty">本次模拟考全部答对，没有错题！</div>';

    area.innerHTML = `
      <div class="theory-shell">
        <div class="theory-hero">
          <h2>省赛理论模拟考成绩：${rec.score} / 100 分（${rec.passed ? '已及格 ✓' : '未及格，建议复习错题'}）</h2>
          <div class="muted">折算入省赛总成绩（×15%）：<b>${(rec.score * 0.15).toFixed(2)} / 15 分</b> · 用时 ${fmtSec(rec.elapsedSec)} · 错题已自动收录至错题筛选</div>
          <div class="theory-summary">
            <span>答对 ${rec.correct}</span>
            <span>答错 ${rec.wrong}</span>
            <span>未答 ${rec.unanswered}</span>
            <span>总题数 ${rec.total}</span>
          </div>
          <div class="theory-actions">
            <button class="btn ${examReviewRecord.wrongOnly ? 'primary' : ''}" data-rev-action="toggle-wrong">${examReviewRecord.wrongOnly ? '查看全部题目' : '仅看错题与未答题'}</button>
            <button class="btn primary" data-rev-action="restart">再考一套 60 分钟模拟卷</button>
            <button class="btn" data-rev-action="back">返回理论刷题</button>
          </div>
        </div>
        ${detailHtml}
        <div class="theory-card"><b>整卷答题卡</b><div class="theory-exam-sheet">${
          items.map((x, i) => `<button type="button" class="theory-dot ${x.ok ? 'ok' : 'bad'}${i === idx ? ' cur' : ''}" data-rev-jump="${i}">${x.origIdx + 1}</button>`).join('')
        }</div></div>
      </div>`;

    area.querySelectorAll('[data-rev-jump]').forEach(btn => {
      btn.addEventListener('click', () => { examReviewRecord.idx = Number(btn.dataset.revJump); render(); });
    });
    area.querySelectorAll('[data-rev-action]').forEach(btn => {
      btn.addEventListener('click', () => {
        const act = btn.dataset.revAction;
        if (act === 'prev' && examReviewRecord.idx > 0) { examReviewRecord.idx--; render(); }
        else if (act === 'next' && examReviewRecord.idx < items.length - 1) { examReviewRecord.idx++; render(); }
        else if (act === 'toggle-wrong') { examReviewRecord.wrongOnly = !examReviewRecord.wrongOnly; examReviewRecord.idx = 0; render(); }
        else if (act === 'restart') startMockExam();
        else if (act === 'back') { examReviewRecord = null; render(); }
      });
    });
  }

  function questionHtml(q, list, record) {
    const pos = Math.max(0, list.findIndex(x => x.id === q.id)) + 1;
    const feedback = record
      ? `<div class="theory-feedback ${record.lastCorrect ? 'ok' : 'bad'}"><b>${record.lastCorrect ? '回答正确' : '回答错误'}</b><br>正确答案：${esc(displayAnswer(q))}${q.explanation ? `<div class="theory-explanation"><b>解析：</b>${esc(q.explanation)}</div>` : ''}</div>`
      : '';
    const body = q.type === 'fill'
      ? `<input id="theoryFillInput" class="theory-fill" autocomplete="off" placeholder="输入答案" value="${esc(savedSelection(q, record))}">`
      : `<div class="theory-options">${optionHtml(q, savedSelection(q, record))}</div>`;

    return `
      <div class="theory-card">
        <div class="theory-card-head">
          <div><span class="theory-badge">${esc(TYPE_LABEL[q.type])}</span><span class="theory-cat-badge">${esc(q.category || 'AI基础与原理')}</span> <b>第 ${q.number} 题</b></div>
          <div class="theory-position">当前筛选第 ${pos} / ${list.length} 题</div>
        </div>
        <div class="theory-stem">${esc(q.stem)}</div>
        ${body}
        ${feedback}
        <div class="theory-actions">
          <button class="btn" data-theory-action="prev">上一题</button>
          <button class="btn primary" data-theory-action="check">${q.type === 'fill' ? '检查答案' : '确定'}</button>
          <button class="btn" data-theory-action="next">下一题</button>
          <button class="btn" data-theory-action="random">随机一题</button>
          <button class="btn chop" data-theory-action="chop">斩题</button>
          <button class="btn warn" data-theory-action="clear">清除本题记录</button>
        </div>
      </div>`;
  }

  function render() {
    const area = document.getElementById('theoryArea');
    if (!area) return;
    if (examSession) { renderMockExam(area); return; }
    if (examReviewRecord) { renderExamReview(area); return; }

    const { list, q } = currentQuestion();
    const s = stats();
    const settings = loadSettings();
    const chopped = loadChopped();
    const state = loadState();
    const exams = loadExams();
    const activeWrong = bank.questions.filter(item => !chopped.has(item.id) && state[item.id]?.lastCorrect === false).length;
    const labels = {
      all: `全部 ${bank.counts.total}`,
      single: `单选 ${bank.counts.single}`,
      multi: `多选 ${bank.counts.multi}`,
      fill: `填空 ${bank.counts.fill}`,
      wrong: `错题 ${activeWrong}`,
    };
    const cats = categoryList();
    const historyHtml = exams.length ? `
      <div class="theory-card">
        <b>省赛理论模拟考记录（最近 ${Math.min(exams.length, 5)} 次 · 满分 100 分，占总成绩 15%）</b>
        <div class="theory-history-list">${exams.slice(0, 5).map((ex, i) => `
          <div class="theory-history-item">
            <div><b>${ex.score} 分</b>（折算 ${(ex.score * 0.15).toFixed(2)}/15） · ${ex.passed ? '<span style="color:#15803d">及格</span>' : '<span style="color:#b91c1c">未及格</span>'} · 对 ${ex.correct}/${ex.total} · ${new Date(ex.finishedAt).toLocaleString()}</div>
            <div style="display:flex;gap:6px"><button class="btn small primary" data-exam-review="${i}">整卷解析</button><button class="btn small" data-exam-del="${i}">删除</button></div>
          </div>`).join('')}
        </div>
      </div>` : '';

    area.innerHTML = `
      <div class="theory-shell">
        <div class="theory-hero">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
            <div>
              <h2>省赛理论题库与 60 分钟模拟机考</h2>
              <div class="muted">共 ${bank.counts.total} 题（含专题分类与答案解析），对标省赛 60 分钟满分 100 分机考（占总成绩 15%）。</div>
            </div>
            <button class="btn primary" data-theory-action="start-mock">📝 开始 60 分钟省赛模拟考</button>
          </div>
          <div class="theory-summary">
            <span>单选 ${bank.counts.single}</span>
            <span>多选 ${bank.counts.multi}</span>
            <span>填空 ${bank.counts.fill}</span>
            <span>模拟考：60单选 + 20多选 + 10填空 = 100分</span>
          </div>
        </div>
        <div class="theory-controls">
          <div class="theory-filter-row">
            ${TYPE_ORDER.map(key => `<button class="theory-filter ${filter === key ? 'active' : ''}" data-theory-filter="${key}">${labels[key]}</button>`).join('')}
            <select id="theoryCategory" class="theory-cat-select" aria-label="按专题筛选">
              <option value="all" ${categoryFilter === 'all' ? 'selected' : ''}>全部专题（${bank.counts.total}）</option>
              ${cats.map(([c, n]) => `<option value="${esc(c)}" ${categoryFilter === c ? 'selected' : ''}>${esc(c)}（${n}）</option>`).join('')}
            </select>
          </div>
          <input id="theorySearch" class="theory-search" placeholder="搜索题目、专题或选项" value="${esc(keyword)}">
        </div>
        <div class="theory-mode-row">
          <label class="theory-toggle"><input id="theoryAutoNext" type="checkbox" ${settings.autoNext ? 'checked' : ''}> 自动下一题</label>
          <label class="theory-delay">延时 <input id="theoryAutoNextDelay" type="number" min="0.5" max="60" step="0.5" value="${settings.delay}"> 秒</label>
          <span class="theory-chop-status">斩题模式：剩余 ${bank.counts.total - chopped.size} / 已斩 ${chopped.size}</span>
          <button class="btn small" data-theory-action="restore-chopped" ${chopped.size ? '' : 'disabled'}>恢复已斩题目</button>
        </div>
        <div class="theory-stats">
          <div class="theory-stat"><b>${s.answered}</b>已作答</div>
          <div class="theory-stat"><b>${s.correct}</b>当前答对</div>
          <div class="theory-stat"><b>${s.rate}%</b>正确率</div>
          <div class="theory-stat"><b>${s.wrong}</b>错题</div>
          <div class="theory-stat"><b>${chopped.size}</b>已斩题目</div>
        </div>
        ${q ? questionHtml(q, list, recordFor(q.id)) : '<div class="theory-empty">当前筛选或斩题循环下没有可练习题目，可调整筛选条件或恢复已斩题目。</div>'}
        ${historyHtml}
        <div class="theory-actions">
          <button class="btn warn" data-theory-action="reset-all">重置全部理论练习进度</button>
        </div>
      </div>`;

    bind(area);
  }

  function checkedAnswer(q, area) {
    if (q.type === 'fill') {
      return (area.querySelector('#theoryFillInput') || {}).value || '';
    }
    const values = Array.from(area.querySelectorAll('input[name="theoryAnswer"]:checked')).map(x => x.value);
    return q.type === 'multi' ? values.sort() : (values[0] || '');
  }

  function move(delta) {
    cancelAutoNext();
    const list = filteredQuestions();
    if (!list.length) return;
    let index = list.findIndex(q => q.id === currentId);
    if (index < 0) index = 0;
    index = (index + delta + list.length) % list.length;
    currentId = list[index].id;
    render();
  }

  function randomQuestion() {
    cancelAutoNext();
    const list = filteredQuestions();
    if (!list.length) return;
    const candidates = list.length > 1 ? list.filter(q => q.id !== currentId) : list;
    currentId = candidates[Math.floor(Math.random() * candidates.length)].id;
    render();
  }

  function scheduleAutoNext(questionId) {
    cancelAutoNext();
    const settings = loadSettings();
    if (!settings.autoNext) return;
    autoNextTimer = setTimeout(() => {
      autoNextTimer = null;
      if (currentId === questionId) move(1);
    }, Math.round(settings.delay * 1000));
  }

  function checkAnswer() {
    const area = document.getElementById('theoryArea');
    const { q } = currentQuestion();
    if (!q || !area) return;
    const user = checkedAnswer(q, area);
    if ((q.type === 'multi' && !user.length) || (q.type !== 'multi' && !String(user).trim())) {
      alert('请先作答。');
      return;
    }
    const ok = isCorrect(q, user);
    const state = loadState();
    const old = state[q.id] || { attempts: 0, correctAttempts: 0 };
    state[q.id] = {
      user,
      attempts: Number(old.attempts || 0) + 1,
      correctAttempts: Number(old.correctAttempts || 0) + (ok ? 1 : 0),
      lastCorrect: ok,
      updatedAt: Date.now(),
    };
    saveState(state);
    render();
    if (q.type !== 'fill') scheduleAutoNext(q.id);
  }

  function clearCurrent() {
    cancelAutoNext();
    const { q } = currentQuestion();
    if (!q) return;
    const state = loadState();
    delete state[q.id];
    saveState(state);
    render();
  }

  function chopCurrent() {
    cancelAutoNext();
    const list = filteredQuestions();
    const index = list.findIndex(q => q.id === currentId);
    if (index < 0) return;
    const chopped = loadChopped();
    chopped.add(currentId);
    saveChopped(chopped);
    currentId = list.length > 1 ? list[(index + 1) % list.length].id : '';
    render();
  }

  function restoreChopped() {
    cancelAutoNext();
    saveChopped(new Set());
    currentId = '';
    render();
  }

  function bind(area) {
    area.querySelectorAll('[data-theory-filter]').forEach(btn => {
      btn.addEventListener('click', () => {
        cancelAutoNext();
        filter = btn.dataset.theoryFilter || 'all';
        currentId = '';
        render();
      });
    });
    const catSel = area.querySelector('#theoryCategory');
    if (catSel) {
      catSel.addEventListener('change', () => {
        cancelAutoNext();
        categoryFilter = catSel.value || 'all';
        currentId = '';
        render();
      });
    }
    const search = area.querySelector('#theorySearch');
    if (search) {
      search.addEventListener('input', () => {
        cancelAutoNext();
        keyword = search.value || '';
        currentId = '';
        render();
        const next = document.getElementById('theorySearch');
        if (next) {
          next.focus();
          next.setSelectionRange(next.value.length, next.value.length);
        }
      });
    }
    area.querySelectorAll('[data-exam-review]').forEach(btn => {
      btn.addEventListener('click', () => {
        const list = loadExams();
        const rec = list[Number(btn.dataset.examReview)];
        if (rec) { examReviewRecord = { record: rec, idx: 0, wrongOnly: false }; render(); }
      });
    });
    area.querySelectorAll('[data-exam-del]').forEach(btn => {
      btn.addEventListener('click', () => {
        if (!confirm('确定删除这条理论模拟考记录吗？')) return;
        const list = loadExams();
        list.splice(Number(btn.dataset.examDel), 1);
        saveExams(list);
        render();
      });
    });
    area.querySelectorAll('[data-theory-action]').forEach(btn => {
      btn.addEventListener('click', () => {
        const action = btn.dataset.theoryAction;
        if (action === 'prev') move(-1);
        else if (action === 'next') move(1);
        else if (action === 'random') randomQuestion();
        else if (action === 'check') checkAnswer();
        else if (action === 'chop') chopCurrent();
        else if (action === 'clear') clearCurrent();
        else if (action === 'start-mock') startMockExam();
        else if (action === 'restore-chopped') {
          if (loadChopped().size && confirm('确定恢复全部已斩题目吗？')) restoreChopped();
        } else if (action === 'reset-all') {
          if (confirm('确定清除全部理论题练习记录和斩题记录吗？')) {
            cancelAutoNext();
            localStorage.removeItem(STORAGE_KEY);
            localStorage.removeItem(CHOPPED_KEY);
            currentId = '';
            render();
          }
        }
      });
    });
    const autoNext = area.querySelector('#theoryAutoNext');
    if (autoNext) autoNext.addEventListener('change', () => {
      const settings = loadSettings();
      settings.autoNext = autoNext.checked;
      saveSettings(settings);
      if (!autoNext.checked) cancelAutoNext();
    });
    const delay = area.querySelector('#theoryAutoNextDelay');
    if (delay) delay.addEventListener('change', () => {
      const settings = loadSettings();
      settings.delay = normalizeDelay(delay.value);
      saveSettings(settings);
      delay.value = settings.delay;
      cancelAutoNext();
    });
    const fill = area.querySelector('#theoryFillInput');
    if (fill) fill.addEventListener('keydown', e => {
      if (e.key === 'Enter') checkAnswer();
    });
  }

  function install() {
    const tabs = document.querySelector('.tabs');
    const guideArea = document.getElementById('guideArea');
    if (!tabs || !guideArea || document.getElementById('theoryArea')) return;

    const button = document.createElement('button');
    button.className = 'tab';
    button.dataset.mode = 'theory';
    button.textContent = '理论题库';
    button.addEventListener('click', () => window.setMode('theory'));
    tabs.appendChild(button);

    const area = document.createElement('div');
    area.id = 'theoryArea';
    area.className = 'hidden';
    guideArea.insertAdjacentElement('afterend', area);

    const originalSetMode = window.setMode;
    window.setMode = function (name) {
      const layout = document.querySelector('.layout');
      const taskHead = document.getElementById('taskHead');
      const taskDescription = document.getElementById('taskDescription');
      if (name !== 'theory') {
        cancelAutoNext();
        if (layout) layout.classList.remove('theory-mode');
        area.classList.add('hidden');
        if (taskHead) taskHead.classList.remove('hidden');
        originalSetMode(name);
        return;
      }

      document.querySelectorAll('.tab').forEach(x => x.classList.toggle('active', x.dataset.mode === 'theory'));
      ['examArea', 'fillArea', 'funcArea', 'guideArea'].forEach(id => document.getElementById(id)?.classList.add('hidden'));
      area.classList.remove('hidden');
      if (taskHead) taskHead.classList.add('hidden');
      if (taskDescription) taskDescription.classList.add('hidden');
      if (layout) layout.classList.add('theory-mode');
      render();
    };

    window.TheoryPractice = {
      render,
      startMockExam,
      reset: () => {
        cancelAutoNext();
        stopExamTimer();
        examSession = null;
        examReviewRecord = null;
        localStorage.removeItem(STORAGE_KEY);
        localStorage.removeItem(CHOPPED_KEY);
        currentId = '';
        render();
      },
    };
  }

  install();
})();
