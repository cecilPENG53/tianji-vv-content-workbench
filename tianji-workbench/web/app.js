/* 天机工作台 · 你的档案。原生 JS，没有构建步骤。正文只在内存里，不往浏览器本地存任何东西。 */
(() => {
  'use strict';

  const TOKEN = document.querySelector('meta[name="tianji-token"]').content;
  const UNDO_MS = 5000;
  const SAY = '处理网页上的留言';
  const $ = (id) => document.getElementById(id);

  const app = {
    profile: null,
    pending: null,      // 等着写入、还能撤销的那一步
    confirming: null,   // 等你点“确认”的那句话（改授权、记偏好）
    editing: null,      // 正在“改一下”的画像特征 id
    editText: '',
    noteDraft: '',
    prefDraft: { rule: '', platform: '*', purpose: '' },
    busy: false,
    lastLoad: 0,
  };

  /* ---------- 小工具 ---------- */
  function h(tag, props, ...kids) {
    const el = document.createElement(tag);
    for (const [key, value] of Object.entries(props || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (key === 'class') el.className = value;
      else if (key === 'text') el.textContent = value;
      else if (key.startsWith('on')) el.addEventListener(key.slice(2), value);
      else if (key === 'value') el.value = value;
      else el.setAttribute(key, value === true ? '' : value);
    }
    for (const kid of kids.flat(Infinity)) {
      if (kid === null || kid === undefined || kid === false) continue;
      el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
    }
    return el;
  }

  function when(iso) {
    const d = new Date(iso);
    if (!iso || Number.isNaN(d.getTime())) return '';
    const now = new Date();
    const pad = (n) => String(n).padStart(2, '0');
    const time = pad(d.getHours()) + ':' + pad(d.getMinutes());
    const day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
    const diff = Math.round((day(now) - day(d)) / 86400000);
    if (diff === 0) return '今天 ' + time;
    if (diff === 1) return '昨天 ' + time;
    const year = d.getFullYear() === now.getFullYear() ? '' : d.getFullYear() + ' 年 ';
    return year + (d.getMonth() + 1) + ' 月 ' + d.getDate() + ' 日 ' + time;
  }

  async function api(path, body, keepalive) {
    const options = body === undefined ? { method: 'GET' } : {
      method: 'POST', body: JSON.stringify(body), keepalive: !!keepalive,
      headers: { 'Content-Type': 'application/json', 'X-Tianji-Token': TOKEN },
    };
    let response;
    try {
      response = await fetch(path, Object.assign({ cache: 'no-store' }, options));
    } catch (error) {
      throw new Error('连不上天机工作台。启动它的那个窗口可能已经关了。');
    }
    let data = null;
    try { data = await response.json(); } catch (error) { /* 下面统一处理 */ }
    if (!response.ok || !data || data.ok === false) {
      throw new Error((data && data.error) || '这次没有成功，什么都没改。');
    }
    return data;
  }

  /* ---------- 反馈条 ---------- */
  let toastTimer = null;
  function toast(text, options) {
    const o = options || {};
    const region = $('toast-region');
    clearTimeout(toastTimer);
    region.replaceChildren();
    if (!text) return;
    const box = h('div', { class: 'toast' + (o.bad ? ' is-bad' : '') }, h('span', { class: 'toast-text', text }));
    if (o.undo) box.append(h('button', { type: 'button', class: 'btn btn-night btn-sm', id: 'undo', onclick: o.undo }, '撤销'));
    if (o.close) box.append(h('button', { type: 'button', class: 'btn btn-night btn-sm', onclick: () => toast('') }, '知道了'));
    if (o.bar) {
      const bar = h('span', { class: 'toast-bar', 'aria-hidden': 'true' });
      bar.style.animationDuration = o.bar + 'ms';
      bar.style.setProperty('--drain', o.bar + 'ms');
      box.append(bar);
    }
    region.append(box);
    if (o.life) toastTimer = setTimeout(() => toast(''), o.life);
  }

  /* ---------- 先标记、5 秒后写入、期间可撤销 ---------- */
  function schedule(step) {
    if (app.pending) flush();
    app.pending = step;
    step.timer = setTimeout(flush, UNDO_MS);
    render();
    toast(step.label + '。5 秒后写入，现在还能撤销。', { undo, bar: UNDO_MS });
  }

  function undo() {
    const step = app.pending;
    if (!step) return;
    clearTimeout(step.timer);
    app.pending = null;
    if (step.onUndo) step.onUndo();
    render();
    toast('已撤销，什么都没改。', { life: 3000 });
  }

  async function flush() {
    const step = app.pending;
    if (!step) return;
    clearTimeout(step.timer);
    app.pending = null;
    app.busy = true;
    render();
    toast('正在写入…');
    try {
      const done = await api(step.path, step.body);
      app.profile = done.profile;
      app.lastLoad = Date.now();
      const tail = done.verified ? ' 已从引擎读回核对。' : '';
      // 这一步写入期间如果又点了别的，反馈条留给新的那一步（它还等着撤销）。
      if (!app.pending) toast(done.message + tail, { life: 5000, bad: !done.verified && !done.demo });
    } catch (error) {
      if (step.onUndo) step.onUndo();
      toast('没写成：' + error.message, { bad: true, close: true });
      load(true);
    } finally {
      app.busy = false;
      render();
    }
  }

  window.addEventListener('pagehide', () => {
    const step = app.pending;
    if (!step) return;
    clearTimeout(step.timer);
    app.pending = null;
    api(step.path, step.body, true).catch(() => {});
  });

  const isPending = (kind, id) => !!app.pending && app.pending.kind === kind && app.pending.id === id;

  /* ---------- 读取 ---------- */
  async function load(quiet) {
    try {
      const data = await api('/api/profile');
      app.profile = data.profile;
      app.lastLoad = Date.now();
      $('load-error').hidden = true;
      render();
      if (!quiet) toast('已重新读取。', { life: 2000 });
    } catch (error) {
      const box = $('load-error');
      box.textContent = '没读到资料：' + error.message;
      box.hidden = false;
    }
  }

  /* ---------- 通用小块 ---------- */
  function sourceChips(sources) {
    return (sources || []).map((s) => (s.turn_id
      ? h('a', { class: 'chip chip-src', href: '#turn-' + s.turn_id, 'data-jump': s.turn_id }, s.label)
      : h('span', { class: 'chip' }, '依据：' + s.label)));
  }

  const CONSENT = [['store', '存下来'], ['personalization', '用来更懂你'], ['public', '可以写进公开内容']];

  function consentRow(id, consent, changeable) {
    const canEdit = changeable && app.profile.features.consent_update.state === 'ready';
    return h('div', { class: 'consent', role: 'group', 'aria-label': '你给这一条的授权' }, CONSENT.map(([key, label]) => {
      const on = !!consent[key];
      const inner = [h('span', { class: 'mark', 'aria-hidden': 'true' }, on ? '✓' : '✕'), on ? label : '不' + label.replace(/^可以/, '')];
      const cls = 'consent-item ' + (on ? 'is-on' : 'is-no');
      if (!canEdit || key === 'store') return h('span', { class: cls }, inner);
      return h('button', { type: 'button', class: cls, 'aria-pressed': on ? 'true' : 'false', disabled: app.busy,
        'aria-label': label + '：' + (on ? '可以' : '不可以') + '。点一下修改', onclick: () => askConsent(id, key, !on) }, inner);
    }));
  }

  /* ---------- 改授权、记偏好：先看到一句完整的话，点了确认才写 ---------- */
  const isConfirming = (kind, id) => !!app.confirming && app.confirming.kind === kind && app.confirming.id === id;

  async function ask(path, body, extra) {
    if (app.busy) return;
    if (app.pending) await flush();
    try {
      const got = await api(path, body);
      app.confirming = Object.assign({ ticket: got.ticket, sentence: got.sentence }, extra);
      render();
      const yes = $('confirm-yes');
      if (yes) yes.focus();
    } catch (error) {
      toast('现在改不了：' + error.message, { bad: true, close: true });
    }
  }

  function askConsent(id, key, value) {
    ask('/api/consent/prepare', { id, [key]: value }, { kind: 'consent', id, cancel: '不改了' });
  }

  function confirmBox() {
    const c = app.confirming;
    return h('div', { class: 'confirm pop', role: 'group', 'aria-label': '请确认这句话' },
      h('span', { class: 'quiet' }, '点“确认”后，天机会把下面这句话原样记成你说的：'),
      h('p', { class: 'confirm-words', id: 'confirm-words', text: '“' + c.sentence + '”' }),
      h('div', { class: 'btn-row' },
        h('button', { type: 'button', class: 'btn btn-pri btn-sm', id: 'confirm-yes', onclick: confirmYes }, '确认'),
        h('button', { type: 'button', class: 'btn btn-sec btn-sm', id: 'confirm-no', onclick: confirmNo }, c.cancel)));
  }

  function confirmNo() {
    app.confirming = null;
    render();
    toast('没有改，什么都没写。', { life: 2500 });
  }

  async function confirmYes() {
    const c = app.confirming;
    if (!c) return;
    app.confirming = null;
    app.busy = true;
    render();
    toast('正在写入…');
    try {
      const done = await api('/api/confirm', { ticket: c.ticket });
      app.profile = done.profile;
      app.lastLoad = Date.now();
      if (c.onDone) c.onDone();
      toast(done.message + (done.verified ? ' 已从引擎读回核对。' : ''), { life: 5000, bad: !done.verified });
    } catch (error) {
      toast('没写成：' + error.message, { bad: true, close: true });
      load(true);
    } finally {
      app.busy = false;
      render();
    }
  }

  function waitNote(feature) {
    const f = app.profile.features[feature];
    if (f.state === 'ready') return null;
    if (f.state === 'demo') return h('p', { class: 'demo-flag' }, '示例数据 · ' + f.note);
    return h('p', { class: 'wait' }, f.note);
  }

  function fold(key, summary, body, open) {
    return h('details', { class: 'fold', 'data-key': key, open: open }, h('summary', {}, summary), h('div', { class: 'fold-body' }, body));
  }

  /* ---------- 1 人物事实 ---------- */
  function factRow(f) {
    const pend = isPending('disable-facts', f.id);
    const asking = isConfirming('consent', f.id);
    return h('article', { class: 'row' + (f.in_use ? '' : ' is-off') + (pend ? ' is-pending' : ''), id: 'fact-' + f.id },
      h('p', { class: 'row-text', text: f.text }),
      h('div', { class: 'row-meta' },
        h('span', { class: 'chip chip-kind' }, f.kind_label),
        h('span', { class: 'chip ' + (f.in_use ? '' : 'chip-off') }, f.status_label),
        sourceChips(f.sources)),
      h('div', { class: 'row-foot' },
        consentRow(f.id, f.consent, f.in_use),
        pend ? h('span', { class: 'pending-note' }, '马上停用…')
          : f.in_use ? h('div', { class: 'row-actions' }, h('button', { type: 'button', class: 'btn btn-sec btn-sm', disabled: app.busy,
            onclick: () => disable('facts', f.id, '这条事实') }, '停用这条')) : null),
      asking ? confirmBox() : null);
  }

  function renderFacts() {
    const facts = app.profile.facts;
    $('n-facts').textContent = facts.in_use_count;
    const body = [waitNote('consent_update')];
    if (!facts.groups.length) body.push(h('p', { class: 'empty' }, '还没有记下任何事实。回到对话里做一次采访，或者把资料交给天机。'));
    for (const g of facts.groups) {
      body.push(h('div', { class: 'group' }, h('h3', {}, g.section), h('div', { class: 'rows' }, g.items.map(factRow))));
    }
    if (facts.empty_sections.length && facts.groups.length) {
      body.push(h('p', { class: 'quiet' }, '还没聊到：' + facts.empty_sections.join('、') + '。没聊到的，天机不会替你补。'));
    }
    if (facts.retired.length) body.push(fold('facts-retired', '已停用或被替代的 ' + facts.retired.length + ' 条', facts.retired.map(factRow)));
    $('b-facts').replaceChildren(...body.filter(Boolean));
  }

  function disable(collection, id, what) {
    schedule({ kind: 'disable-' + collection, id, path: '/api/' + (collection === 'facts' ? 'facts' : 'preferences') + '/disable',
      body: { id }, label: '已标记停用' + what });
  }

  /* ---------- 2 长期偏好 ---------- */
  function prefRow(p) {
    const pend = isPending('disable-preferences', p.id);
    const tone = p.status === 'active' ? 'chip-ok' : p.status === 'pending' ? 'chip-warn' : 'chip-off';
    return h('article', { class: 'row' + (p.status === 'active' || p.status === 'pending' ? '' : ' is-off') + (pend ? ' is-pending' : ''), id: 'pref-' + p.id },
      h('p', { class: 'row-text', text: p.rule }),
      h('div', { class: 'row-meta' },
        h('span', { class: 'chip ' + tone }, p.status_label),
        h('span', { class: 'chip chip-kind' }, '适用：' + p.scope_label),
        sourceChips(p.sources)),
      p.confirmed ? h('p', { class: 'quote' }, '你确认时说：“' + p.confirmed.text + '” · ' + when(p.confirmed.when)) : null,
      p.status === 'pending' ? h('p', { class: 'quote' }, '这条还没生效。回到对话里跟天机确认后，它才会照着来。') : null,
      pend ? h('span', { class: 'pending-note' }, '马上停用…')
        : p.can_disable ? h('div', { class: 'row-actions' }, h('button', { type: 'button', class: 'btn btn-sec btn-sm', disabled: app.busy,
          onclick: () => disable('preferences', p.id, '这条偏好') }, '停用')) : null);
  }

  function prefForm() {
    const d = app.prefDraft;
    const platforms = [['*', '所有平台'], ['douyin', '抖音'], ['xiaohongshu', '小红书'], ['moments', '朋友圈'], ['shipinhao', '视频号'], ['x', 'X']];
    return h('form', { class: 'form', onsubmit: (e) => { e.preventDefault(); addPref(); } },
      h('label', {}, '新增一条规矩', h('textarea', { rows: '2', value: d.rule, placeholder: '比如：标题不用感叹号', maxlength: '300',
        oninput: (e) => { d.rule = e.target.value; } })),
      h('div', { class: 'form-grid' },
        h('label', {}, '用在哪个平台', h('select', { class: 'field', onchange: (e) => { d.platform = e.target.value; } },
          platforms.map(([v, t]) => h('option', { value: v, selected: d.platform === v }, t)))),
        h('label', {}, '用在哪类内容（不填就是全部）', h('input', { class: 'field', type: 'text', value: d.purpose, maxlength: '60',
          placeholder: '比如：口播稿', oninput: (e) => { d.purpose = e.target.value; } }))),
      h('div', { class: 'btn-row' }, h('button', { type: 'submit', class: 'btn btn-pri', disabled: app.busy }, '记成长期偏好')));
  }

  function addPref() {
    const d = app.prefDraft;
    const rule = d.rule.trim();
    if (!rule) { toast('先写一句规矩。', { life: 2500 }); return; }
    ask('/api/preferences/prepare', { rule, platform: d.platform, purpose: d.purpose.trim() || '*' },
      { kind: 'pref', id: 'new', cancel: '先不记', onDone: () => { app.prefDraft = { rule: '', platform: '*', purpose: '' }; } });
  }

  function renderPrefs() {
    const prefs = app.profile.preferences;
    $('n-prefs').textContent = prefs.in_use_count;
    const body = [];
    if (!prefs.items.length) body.push(h('p', { class: 'empty' }, '还没有长期偏好。你在对话里说“以后都这样”的规矩，会出现在这里。'));
    else body.push(h('div', { class: 'rows' }, prefs.items.map(prefRow)));
    body.push(app.profile.features.preference_add.state === 'ready' ? prefForm() : waitNote('preference_add'));
    if (isConfirming('pref', 'new')) body.push(confirmBox());
    $('b-prefs').replaceChildren(...body.filter(Boolean));
  }

  /* ---------- 3 定位 ---------- */
  function defs(items) {
    return h('dl', { class: 'defs' }, items.map((i) => h('div', { class: 'def' }, h('dt', {}, i.label), h('dd', { text: i.value }))));
  }

  function renderPosition() {
    const pos = app.profile.positioning;
    $('n-position').textContent = pos.active ? '已确认' : '还没定';
    const body = [];
    if (pos.active) {
      const a = pos.active;
      body.push(a.confirmed
        ? h('p', { class: 'confirmed-note' }, '这是你 ' + when(a.confirmed.when) + ' 确认的定位。你当时说：',
          h('a', { href: '#turn-' + a.confirmed.turn_id, 'data-jump': a.confirmed.turn_id }, '“' + a.confirmed.text + '”'))
        : h('p', { class: 'confirmed-note' }, '这是当前生效的定位。'));
      body.push(defs(a.fields));
      body.push(h('div', { class: 'group' }, h('h3', {}, '内容支柱'), h('div', { class: 'chips' }, a.pillars.map((p) => h('span', { class: 'chip chip-kind' }, p)))));
      if (a.credibility.length) body.push(h('div', { class: 'group' }, h('h3', {}, '凭什么可信'), h('ul', { class: 'sub-list' }, a.credibility.map((c) => h('li', { text: c })))));
      if (a.assumptions.length) body.push(h('div', { class: 'group' }, h('h3', {}, '还没验证的假设'), h('ul', { class: 'sub-list' }, a.assumptions.map((c) => h('li', { text: c })))));
    } else {
      body.push(h('p', { class: 'empty' }, pos.candidate_count
        ? '还没有确认过的定位。天机给过 ' + pos.candidate_count + ' 个候选，回到对话里选定一个，它才会生效。'
        : '还没有定位。回到对话里跟天机说“帮我做定位”。'));
    }
    if (pos.active && pos.candidate_count) body.push(h('p', { class: 'quiet' }, '另外还有 ' + pos.candidate_count + ' 个没生效的候选或旧版本。'));
    if (pos.axes) {
      const x = pos.axes;
      body.push(h('div', { class: 'axes' },
        h('h3', {}, '最近一次创作定下的五个方向'),
        defs(x.items),
        h('p', { class: 'quiet' }, x.platform_label + ' · ' + when(x.when) + ' 在对话里定的' + (x.confirmed ? '，你当时说：“' + x.confirmed.text + '”' : ''))));
    } else {
      body.push(h('p', { class: 'quiet' }, '使命、题型、钩子、语气、形式这五个方向，要等你在对话里定过一次创作简报后才有。'));
    }
    $('b-position').replaceChildren(...body);
  }

  /* ---------- 4 采访原话 ---------- */
  function turnBox(t) {
    const who = [t.kind_label, t.confirms, t.channel_label, t.from_file, when(t.when)].filter(Boolean);
    return h('div', { class: 'turn ' + (t.is_yours ? 'turn-a' : 'turn-q'), id: 'turn-' + t.id },
      h('div', { class: 'turn-who' }, who.map((w, i) => h('span', {}, (i ? '· ' : '') + w))),
      h('p', { class: 'turn-text', text: t.text }),
      t.is_yours ? consentRow(t.id, t.consent, t.is_statement) : null,
      isConfirming('consent', t.id) ? confirmBox() : null);
  }

  function renderTurns() {
    const iv = app.profile.interviews;
    $('n-turns').textContent = iv.yours_count;
    const body = [waitNote('consent_update')];
    if (!iv.sessions.length && !iv.loose.length) body.push(h('p', { class: 'empty' }, '还没有原话。做过采访、或者在对话里让天机记下的话，会原样出现在这里。'));
    iv.sessions.forEach((s, index) => {
      const rounds = s.rounds.map((r) => h('div', { class: 'round' }, h('span', { class: 'round-label' }, r.label),
        r.question ? turnBox(r.question) : null, r.answers.map(turnBox)));
      body.push(fold('session-' + s.id, [h('span', {}, s.type_label), h('span', { class: 'chip' }, s.state_label), h('span', { class: 'chip' }, '问了 ' + s.asked_count + ' 问')],
        rounds.length ? rounds : h('p', { class: 'quiet' }, '这次采访还没有内容。'), index === 0));
    });
    if (iv.loose.length) body.push(fold('turns-loose', '采访以外你说的话（' + iv.loose.length + ' 段）', iv.loose.map(turnBox)));
    $('b-turns').replaceChildren(...body.filter(Boolean));
  }

  /* ---------- 5 画像 ---------- */
  function meter(level) {
    const n = level === 'high' ? 3 : level === 'medium' ? 2 : 1;
    return h('span', { class: 'meter', 'aria-hidden': 'true' }, [1, 2, 3].map((i) => h('i', { class: i <= n ? 'on' : '' })));
  }

  function traitRow(t, canAct) {
    const pend = app.pending && app.pending.kind === 'trait' && app.pending.id === t.id ? app.pending : null;
    const status = pend && pend.action === 'confirm' ? 'confirmed' : pend && pend.action === 'reject' ? 'rejected' : t.status;
    const label = pend ? { confirm: '你说对', reject: '你说不对', edit: '改成你的说法', delete: '马上删掉' }[pend.action] : t.status_label;
    const tone = status === 'confirmed' ? 'chip-ok' : status === 'rejected' ? 'chip-off' : 'chip-warn';
    const text = pend && pend.action === 'edit' ? pend.body.statement : t.statement;
    const off = status === 'rejected' || (pend && pend.action === 'delete');
    const row = h('article', { class: 'row' + (off ? ' is-off' : '') + (pend ? ' is-pending' : ''), id: 'trait-' + t.id });
    if (app.editing === t.id) {
      row.append(h('div', { class: 'edit pop' },
        h('label', { for: 'edit-' + t.id }, '改成你觉得对的说法'),
        h('textarea', { id: 'edit-' + t.id, rows: '3', value: app.editText, maxlength: '500', oninput: (e) => { app.editText = e.target.value; } }),
        h('div', { class: 'btn-row' },
          h('button', { type: 'button', class: 'btn btn-pri btn-sm', onclick: () => saveEdit(t) }, '改好了'),
          h('button', { type: 'button', class: 'btn btn-sec btn-sm', onclick: () => { app.editing = null; render(); } }, '不改了'))));
    } else {
      row.append(h('p', { class: 'row-text', text }));
    }
    row.append(h('div', { class: 'row-meta' },
      h('span', { class: 'chip ' + tone }, label),
      h('span', { class: 'chip' }, meter(t.confidence), t.confidence_label),
      t.evidence.map((e) => (e.turn_id
        ? h('a', { class: 'chip chip-src', href: '#turn-' + e.turn_id, 'data-jump': e.turn_id }, e.kind_label + ' · ' + e.note)
        : h('span', { class: 'chip' }, '依据：' + e.kind_label + (e.note ? ' · ' + e.note : '')))),
      t.updated_at ? h('span', { class: 'chip' }, '更新于 ' + when(t.updated_at)) : null));
    if (canAct && !pend && app.editing !== t.id) {
      const act = (action, text2, cls) => h('button', { type: 'button', class: 'btn btn-sm ' + cls, disabled: app.busy, onclick: () => traitAction(t, action) }, text2);
      row.append(h('div', { class: 'row-actions' },
        t.status !== 'confirmed' ? act('confirm', '说得对', 'btn-pri') : null,
        t.status !== 'rejected' ? act('reject', '不太对', 'btn-sec') : null,
        h('button', { type: 'button', class: 'btn btn-sec btn-sm', disabled: app.busy, onclick: () => { app.editing = t.id; app.editText = t.statement; render(); focusEdit(t.id); } }, '改一下'),
        act('delete', '删掉', 'btn-sec')));
    }
    return row;
  }

  function focusEdit(id) {
    const box = $('edit-' + id);
    if (box) { box.focus(); box.setSelectionRange(box.value.length, box.value.length); }
  }

  function traitAction(t, action) {
    const labels = { confirm: '已标记：这条说得对', reject: '已标记：这条不太对', delete: '已标记删掉这条' };
    schedule({ kind: 'trait', id: t.id, action, path: '/api/portrait/' + action, body: { id: t.id }, label: labels[action] });
  }

  function saveEdit(t) {
    const statement = app.editText.trim();
    app.editing = null;
    if (!statement || statement === t.statement) { render(); return; }
    schedule({ kind: 'trait', id: t.id, action: 'edit', path: '/api/portrait/edit', body: { id: t.id, statement }, label: '已改成你的说法' });
  }

  function renderPortrait() {
    const portrait = app.profile.portrait;
    const body = [waitNote('portrait')];
    $('n-portrait').textContent = portrait ? portrait.count : '';
    if (portrait) {
      const canAct = ['ready', 'demo'].includes(app.profile.features.portrait_actions.state);
      if (!canAct) body.push(waitNote('portrait_actions'));
      if (portrait.report) {
        body.push(h('div', { class: 'report' },
          h('span', { class: 'report-title' }, '这段时间天机眼里的你 · ' + (portrait.report.period || '')),
          h('p', { class: 'report-text', text: portrait.report.summary }),
          portrait.report.generated_at ? h('span', { class: 'quiet' }, when(portrait.report.generated_at) + ' 写的') : null));
      }
      if (!portrait.count) body.push(h('p', { class: 'empty' }, '天机还没有形成对你的理解。多聊几次，这里会慢慢长出来。'));
      if (portrait.waiting_count) body.push(h('p', { class: 'quiet' }, '有 ' + portrait.waiting_count + ' 条在等你看：说得对就点头，不对就推翻。'));
      for (const g of portrait.groups) {
        body.push(h('div', { class: 'group' }, h('h3', {}, g.dimension), h('div', { class: 'rows' }, g.items.map((t) => traitRow(t, canAct)))));
      }
      body.push(h('p', { class: 'quiet' }, '画像只用来让天机更懂你，不会写进公开内容。'));
    }
    $('b-portrait').replaceChildren(...body.filter(Boolean));
  }

  /* ---------- 6 留言 ---------- */
  function saveNote() {
    const text = app.noteDraft.trim();
    if (!text) { toast('先写一句再存。', { life: 2500 }); return; }
    app.noteDraft = '';
    schedule({ kind: 'note', id: 'new', draft: text, path: '/api/inbox/add', body: { text }, label: '留言准备存进留言箱',
      onUndo: () => { app.noteDraft = text; } });
  }

  async function copySay(button) {
    let ok = false;
    try { await navigator.clipboard.writeText(SAY); ok = true; } catch (error) {
      const box = h('textarea', { value: SAY, readonly: true, 'aria-hidden': 'true' });
      document.body.append(box); box.select();
      try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      box.remove();
    }
    button.textContent = ok ? '已复制' : '请手动复制';
    toast(ok ? '已复制：“' + SAY + '”。贴到对话里就行。' : '没能自动复制，请手动选中这句话。', { life: 3500, bad: !ok });
    setTimeout(() => { button.textContent = '复制这句话'; }, 2500);
  }

  function renderInbox() {
    const inbox = app.profile.inbox;
    const body = [waitNote('inbox')];
    $('n-inbox').textContent = inbox ? inbox.pending_count : '';
    if (inbox) {
      body.push(h('div', { class: 'edit' },
        h('label', { for: 'note' }, '想让它写什么、改什么，写在这里'),
        h('textarea', { id: 'note', rows: '3', value: app.noteDraft, maxlength: '2000', placeholder: '比如：把涨价那篇的结尾改短一点',
          oninput: (e) => { app.noteDraft = e.target.value; } }),
        h('div', { class: 'btn-row' }, h('button', { type: 'button', class: 'btn btn-pri', disabled: app.busy, onclick: saveNote }, '存进留言箱'))));
      if (isPending('note', 'new')) {
        body.push(h('div', { class: 'note is-pending pop' }, h('p', { class: 'note-text', text: app.pending.draft }), h('span', { class: 'note-when' }, '马上存入…')));
      }
      if (!inbox.items.length && !isPending('note', 'new')) body.push(h('p', { class: 'quiet' }, '留言箱是空的。'));
      for (const item of inbox.items) {
        body.push(h('div', { class: 'note' }, h('p', { class: 'note-text', text: item.text }),
          h('span', { class: 'note-when' }, when(item.created_at) + ' · 等天机处理')));
      }
      const copy = h('button', { type: 'button', class: 'btn btn-pri btn-sm', onclick: () => copySay(copy) }, '复制这句话');
      body.push(h('div', { class: 'say' },
        h('span', { class: 'quiet' }, '回到对话里说这句话，天机就照着留言去做：'),
        h('div', { class: 'say-line' }, h('span', { class: 'say-words' }, SAY), copy)));
    }
    $('b-inbox').replaceChildren(...body.filter(Boolean));
  }

  /* ---------- 页头、积木、导航 ---------- */
  function sectionList() {
    const p = app.profile;
    return [
      { id: 'sec-facts', label: '人物事实', short: '事实', n: p.facts.in_use_count, tone: '' },
      { id: 'sec-prefs', label: '长期偏好', short: '偏好', n: p.preferences.in_use_count, tone: 'tile-lav' },
      { id: 'sec-position', label: '定位', short: '定位', n: p.positioning.active ? '已确认' : '还没定', tone: 'tile-white' },
      { id: 'sec-turns', label: '采访原话', short: '原话', n: p.interviews.yours_count, tone: 'tile-mint' },
      { id: 'sec-portrait', label: '天机眼里的你', short: '画像', n: p.portrait ? p.portrait.count : '待更新', tone: 'tile-orange' },
      { id: 'sec-inbox', label: '给天机留言', short: '留言', n: p.inbox ? p.inbox.pending_count : '待更新', tone: 'tile-night' },
    ];
  }

  function goTo(id) {
    const card = $(id);
    if (!card) return;
    const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    card.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'start' });
    document.querySelectorAll('.card.is-lit').forEach((c) => c.classList.remove('is-lit'));
    card.classList.add('is-lit');
    setTimeout(() => card.classList.remove('is-lit'), 2400);
  }

  function renderChrome() {
    const p = app.profile;
    const fake = [['portrait', '画像'], ['inbox', '留言']].filter(([key]) => p.features[key].state === 'demo').map(([, name]) => name);
    $('crumbs').replaceChildren(...[
      h('span', { class: 'pill' }, '资料文件夹：' + p.workspace.name),
      p.workspace.synthetic ? h('span', { class: 'pill pill-warn' }, '合成工作区，里面是演练数据') : null,
      fake.length ? h('span', { class: 'pill pill-demo' }, '示例模式：' + fake.join('和') + '是虚构的') : null].filter(Boolean));
    const list = sectionList();
    $('tiles').replaceChildren(...list.map((s) => h('button', { type: 'button', class: 'tile ' + s.tone, onclick: () => goTo(s.id),
      'aria-label': s.label + '：' + s.n }, h('span', { class: 'tile-n' + (typeof s.n === 'number' ? '' : ' is-word') }, s.n), h('span', { class: 'tile-label' }, s.short))));
    $('nav-sections').replaceChildren(...list.map((s) => h('a', { class: 'nav-sub', href: '#' + s.id, 'data-section': s.id,
      onclick: (e) => { e.preventDefault(); goTo(s.id); } }, h('span', {}, s.label), typeof s.n === 'number' ? h('span', { class: 'nav-sub-n' }, s.n) : null)));
    $('page-foot').replaceChildren(...[
      h('span', {}, '资料上次保存：' + when(p.workspace.updated_at)),
      h('span', {}, '页面读取于 ' + when(new Date(app.lastLoad).toISOString())),
      p.engine.version ? h('span', {}, '天机引擎 ' + p.engine.version) : null].filter(Boolean));
    spy();
  }

  let observer = null;
  function spy() {
    if (observer) observer.disconnect();
    if (!('IntersectionObserver' in window)) return;
    observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        document.querySelectorAll('.nav-sub').forEach((a) => a.classList.toggle('is-here', a.dataset.section === entry.target.id));
      }
    }, { rootMargin: '-20% 0px -70% 0px' });
    document.querySelectorAll('main > .card').forEach((card) => observer.observe(card));
  }

  /* ---------- 整页重画，保留折叠状态和输入焦点 ---------- */
  function render() {
    if (!app.profile) return;
    const folds = {};
    document.querySelectorAll('details[data-key]').forEach((d) => { folds[d.dataset.key] = d.open; });
    const active = document.activeElement;
    const focusId = active && active.id && ['TEXTAREA', 'INPUT', 'SELECT'].includes(active.tagName) ? active.id : null;
    const caret = focusId && active.selectionStart !== undefined ? active.selectionStart : null;
    renderChrome();
    renderFacts();
    renderPrefs();
    renderPosition();
    renderTurns();
    renderPortrait();
    renderInbox();
    document.querySelectorAll('details[data-key]').forEach((d) => { if (d.dataset.key in folds) d.open = folds[d.dataset.key]; });
    if (focusId && $(focusId)) {
      $(focusId).focus();
      if (caret !== null) { try { $(focusId).setSelectionRange(caret, caret); } catch (error) { /* select 没有光标 */ } }
    }
  }

  /* ---------- 点“依据”跳到那段原话 ---------- */
  document.addEventListener('click', (event) => {
    const link = event.target.closest('[data-jump]');
    if (!link) return;
    event.preventDefault();
    const target = $('turn-' + link.dataset.jump);
    if (!target) { toast('这段原话现在不在页面上。', { life: 2500 }); return; }
    for (let node = target.parentElement; node; node = node.parentElement) {
      if (node.tagName === 'DETAILS') node.open = true;
    }
    const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    target.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'center' });
    target.classList.remove('is-flash');
    void target.offsetWidth;
    target.classList.add('is-flash');
  });

  $('reload').addEventListener('click', () => { if (app.pending) flush(); else load(false); });
  document.addEventListener('visibilitychange', () => {
    const idle = !app.pending && !app.confirming && !app.busy && !app.editing && !app.noteDraft && !app.prefDraft.rule;
    if (document.visibilityState === 'visible' && idle && Date.now() - app.lastLoad > 5000) load(true);
  });

  load(true);
})();
