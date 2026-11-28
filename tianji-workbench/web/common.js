/* 天机工作台 · 三个页面共用的部分。原生 JS，没有构建步骤。正文只在内存里，不往浏览器本地存任何东西。 */
window.Tianji = (() => {
  'use strict';

  const TOKEN = document.querySelector('meta[name="tianji-token"]').content;
  const UNDO_MS = 5000;
  const SAY = '处理网页上的留言';
  const $ = (id) => document.getElementById(id);

  const app = {
    pending: null,      // 等着写入、还能撤销的那一步
    confirming: null,   // 等你点“确认”的那句话
    busy: false,
    lastLoad: 0,
    noteDraft: '',
  };

  // 每个页面填这几项：读哪个接口、怎么画、写完要不要服务顺带回整页数据。
  // request 可选：有的页面要带着查找条件去读（用 POST，不把你搜的词放进网址）。
  const page = { view: 'none', data: null, path: () => '', request: null, paint: () => {}, idle: () => true };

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

  const pad = (n) => String(n).padStart(2, '0');
  const dayStart = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();

  function dayName(iso) {
    const d = new Date(iso);
    if (!iso || Number.isNaN(d.getTime())) return '';
    const now = new Date();
    const diff = Math.round((dayStart(now) - dayStart(d)) / 86400000);
    if (diff === 0) return '今天';
    if (diff === 1) return '昨天';
    if (diff === 2) return '前天';
    const year = d.getFullYear() === now.getFullYear() ? '' : d.getFullYear() + ' 年 ';
    return year + (d.getMonth() + 1) + ' 月 ' + d.getDate() + ' 日';
  }

  function clock(iso) {
    const d = new Date(iso);
    return !iso || Number.isNaN(d.getTime()) ? '' : pad(d.getHours()) + ':' + pad(d.getMinutes());
  }

  const when = (iso) => (dayName(iso) ? dayName(iso) + ' ' + clock(iso) : '');

  async function api(path, body, keepalive, signal) {
    const options = body === undefined ? { method: 'GET' } : {
      method: 'POST', body: JSON.stringify(Object.assign({ view: page.view }, body)), keepalive: !!keepalive,
      headers: { 'Content-Type': 'application/json', 'X-Tianji-Token': TOKEN },
    };
    if (signal) options.signal = signal;
    let response;
    try {
      response = await fetch(path, Object.assign({ cache: 'no-store' }, options));
    } catch (error) {
      if (error && error.name === 'AbortError') throw error;   // 换页或重读时主动放弃的，不算连不上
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

  /* ---------- 读取和重画 ---------- */
  function render() {
    if (!page.data) return;
    const folds = {};
    document.querySelectorAll('details[data-key]').forEach((d) => { folds[d.dataset.key] = d.open; });
    const active = document.activeElement;
    const focusId = active && active.id && ['TEXTAREA', 'INPUT', 'SELECT'].includes(active.tagName) ? active.id : null;
    const caret = focusId && active.selectionStart !== undefined ? active.selectionStart : null;
    page.paint(page.data);
    document.querySelectorAll('details[data-key]').forEach((d) => { if (d.dataset.key in folds) d.open = folds[d.dataset.key]; });
    if (focusId && $(focusId)) {
      $(focusId).focus();
      if (caret !== null) { try { $(focusId).setSelectionRange(caret, caret); } catch (error) { /* select 没有光标 */ } }
    }
  }

  // 第一次读到资料之前，页面顶上写明“正在读取”，板块里也写，免得看起来像是空的。
  function loading(on) {
    const box = $('load-error');
    document.body.classList.toggle('is-loading', on);
    if (on) {
      box.textContent = '正在读取你的资料……资料多的时候要等几秒。';
      box.classList.add('is-loading-note');
      box.hidden = false;
    } else if (box.classList.contains('is-loading-note')) {
      box.classList.remove('is-loading-note');
      box.hidden = true;
    }
  }

  let reading = null;   // 正在进行的那次读取；新的读取开始或离开页面时放弃它
  async function load(quiet) {
    const path = page.path();
    if (reading) reading.abort();
    const controller = new AbortController();
    reading = controller;
    const first = !page.data;
    if (first) loading(true);
    try {
      const request = page.request ? page.request() : [path];
      const got = await api(request[0], request[1], false, controller.signal);
      if (path !== page.path()) return false;   // 读的过程中换了一篇，这份不要了
      page.data = got.page || got.profile;
      app.lastLoad = Date.now();
      loading(false);
      $('load-error').hidden = true;
      render();
      if (!quiet) toast('已重新读取。', { life: 2000 });
      return true;
    } catch (error) {
      if (controller.signal.aborted) return false;
      loading(false);
      const box = $('load-error');
      box.textContent = '没读到资料：' + error.message;
      box.hidden = false;
      return false;
    } finally {
      if (reading === controller) reading = null;
    }
  }

  // 写完以后：档案页用服务顺带回来的整页档案，别的页自己重读一遍。
  async function settle(done) {
    if (done && done.profile && page.view === 'profile') {
      page.data = done.profile;
      app.lastLoad = Date.now();
    } else {
      await load(true);
    }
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

  async function write(path, body, hooks) {
    const o = hooks || {};
    app.busy = true;
    render();
    toast('正在写入…');
    try {
      const done = await api(path, body);
      if (o.onDone) o.onDone(done);
      await settle(done);
      // 这一步写入期间如果又点了别的，反馈条留给新的那一步（它还等着撤销）。
      if (!app.pending) toast(done.message + (done.verified ? ' 已从引擎读回核对。' : ''), { life: o.life || 5000, bad: !done.verified && !done.demo });
      return done;
    } catch (error) {
      if (o.onFail) o.onFail();
      toast('没写成：' + error.message, { bad: true, close: true });
      await load(true);
      return null;
    } finally {
      app.busy = false;
      render();
    }
  }

  function flush() {
    const step = app.pending;
    if (!step) return Promise.resolve();
    clearTimeout(step.timer);
    app.pending = null;
    return write(step.path, step.body, { onDone: step.onDone, onFail: step.onUndo });
  }

  window.addEventListener('pagehide', () => {
    if (reading) reading.abort();
    const step = app.pending;
    if (!step) return;
    clearTimeout(step.timer);
    app.pending = null;
    api(step.path, step.body, true).catch(() => {});
  });

  const isPending = (kind, id) => !!app.pending && app.pending.kind === kind && app.pending.id === id;

  /* ---------- 要引用你原话的修改：先看到一句完整的话，点了确认才写 ---------- */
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

  function confirmYes() {
    const c = app.confirming;
    if (!c) return;
    app.confirming = null;
    write('/api/confirm', { ticket: c.ticket }, { onDone: c.onDone });
  }

  /* ---------- 页面上都会用到的小块 ---------- */
  function waitNote(feature) {
    if (feature.state === 'ready') return null;
    if (feature.state === 'demo') return h('p', { class: 'demo-flag' }, '示例数据 · ' + feature.note);
    return h('p', { class: 'wait' }, feature.note);
  }

  function fold(key, summary, body, open) {
    return h('details', { class: 'fold', 'data-key': key, open: open }, h('summary', {}, summary), h('div', { class: 'fold-body' }, body));
  }

  async function copy(text, button, done) {
    let ok = false;
    try { await navigator.clipboard.writeText(text); ok = true; } catch (error) {
      const box = h('textarea', { value: text, readonly: true, 'aria-hidden': 'true' });
      document.body.append(box); box.select();
      try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      box.remove();
    }
    const label = button.textContent;
    button.textContent = ok ? '已复制' : '请手动复制';
    toast(ok ? done : '没能自动复制，请手动选中再复制。', { life: 3500, bad: !ok });
    setTimeout(() => { button.textContent = label; }, 2500);
  }

  function sayBox() {
    const button = h('button', { type: 'button', class: 'btn btn-pri btn-sm', onclick: () => copy(SAY, button, '已复制：“' + SAY + '”。贴到对话里就行。') }, '复制这句话');
    return h('div', { class: 'say' },
      h('span', { class: 'quiet' }, '回到对话里说这句话，天机就照着留言去做：'),
      h('div', { class: 'say-line' }, h('span', { class: 'say-words' }, SAY), button));
  }

  function saveNote() {
    const text = app.noteDraft.trim();
    if (!text) { toast('先写一句再存。', { life: 2500 }); return; }
    app.noteDraft = '';
    schedule({ kind: 'note', id: 'new', draft: text, path: '/api/inbox/add', body: { text }, label: '留言准备存进留言箱',
      onUndo: () => { app.noteDraft = text; } });
  }

  function noteList(items, empty) {
    const out = [];
    if (isPending('note', 'new')) {
      out.push(h('div', { class: 'note is-pending pop' }, h('p', { class: 'note-text', text: app.pending.draft }), h('span', { class: 'note-when' }, '马上存入…')));
    }
    if (!items.length && !isPending('note', 'new')) out.push(h('p', { class: 'quiet' }, empty));
    for (const item of items) {
      out.push(h('div', { class: 'note' }, h('p', { class: 'note-text', text: item.text }),
        h('span', { class: 'note-when' }, when(item.created_at) + ' · 等天机处理' + (item.target ? ' · 针对某一篇稿' : ''))));
    }
    return out;
  }

  // “给天机留言”整块：首页和档案页共用。
  function inboxNodes(inbox, feature) {
    const body = [waitNote(feature)];
    if (inbox) {
      body.push(h('div', { class: 'edit' },
        h('label', { for: 'note' }, '想让它写什么、改什么，写在这里'),
        h('textarea', { id: 'note', rows: '3', value: app.noteDraft, maxlength: '2000', placeholder: '比如：把涨价那篇的结尾改短一点',
          oninput: (e) => { app.noteDraft = e.target.value; } }),
        h('div', { class: 'btn-row' }, h('button', { type: 'button', class: 'btn btn-pri', disabled: app.busy, onclick: saveNote }, '存进留言箱'))));
      body.push(noteList(inbox.items, '留言箱是空的。'));
      body.push(sayBox());
    }
    return body.flat().filter(Boolean);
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

  function crumbs(data, extra) {
    const fake = [['portrait', '画像'], ['inbox', '留言']].filter(([key]) => data.features[key].state === 'demo').map(([, name]) => name);
    $('crumbs').replaceChildren(...[
      extra,
      h('span', { class: 'pill' }, '资料文件夹：' + data.workspace.name),
      data.workspace.synthetic ? h('span', { class: 'pill pill-warn' }, '合成工作区，里面是演练数据') : null,
      fake.length ? h('span', { class: 'pill pill-demo' }, '示例模式：' + fake.join('和') + '是虚构的') : null].flat().filter(Boolean));
  }

  function foot(data) {
    $('page-foot').replaceChildren(...[
      h('span', {}, '资料上次保存：' + when(data.workspace.updated_at)),
      h('span', {}, '页面读取于 ' + when(new Date(app.lastLoad).toISOString())),
      data.engine.version ? h('span', {}, '天机引擎 ' + data.engine.version) : null,
      data.engine.note ? h('span', {}, data.engine.note) : null].filter(Boolean));
  }

  function start() {
    $('reload').addEventListener('click', () => { if (app.pending) flush(); else load(false); });
    document.addEventListener('visibilitychange', () => {
      const idle = !app.pending && !app.confirming && !app.busy && !app.noteDraft && page.idle();
      if (document.visibilityState === 'visible' && idle && Date.now() - app.lastLoad > 5000) load(true);
    });
    return load(true);
  }

  return { $, h, when, dayName, clock, api, toast, app, page, render, load, write, schedule, undo, flush, isPending, isConfirming, ask,
    confirmBox, waitNote, fold, copy, sayBox, noteList, inboxNodes, goTo, crumbs, foot, start, SAY };
})();
