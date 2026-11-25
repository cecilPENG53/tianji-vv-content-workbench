/* 天机工作台 · 平台。公共部分在 common.js。 */
(() => {
  'use strict';

  const T = window.Tianji;
  const { $, h, when, app, toast, schedule, isPending } = T;

  const view = { name: null, version: null };   // 正在看哪个平台、哪一版
  const details = {};                           // 平台名 → 读到的档案（null 表示正在读）
  const TONES = ['', 'tile-lav', 'tile-white', 'tile-mint', 'tile-orange'];

  async function pick(name) {
    view.name = name;
    view.version = null;
    T.render();
    if (details[name]) return;
    details[name] = null;
    try {
      details[name] = (await T.api('/api/platforms/show', { name })).platform;
    } catch (error) {
      delete details[name];
      toast('没读到这个平台的档案：' + error.message, { bad: true, close: true });
    }
    T.render();
  }

  function askBox(words, hint, data) {
    const copy = h('button', { type: 'button', class: 'btn btn-sec btn-sm', id: 'copy-ask', onclick: () => T.copy(words, copy, '已复制：“' + words + '”。贴到对话里就行。') }, '复制这句话');
    const queued = isPending('note', 'platform-' + words);
    return h('div', { class: 'ask-box' },
      h('span', { class: 'quiet' }, hint),
      h('p', { class: 'ask-words', id: 'ask-words', text: words }),
      h('div', { class: 'btn-row' }, copy,
        data.inbox_ready ? h('button', { type: 'button', class: 'btn btn-pri btn-sm', id: 'ask-inbox', disabled: app.busy || queued,
          onclick: () => schedule({ kind: 'note', id: 'platform-' + words, path: '/api/inbox/add', body: { text: words }, label: '这句话准备放进留言箱' }) },
          queued ? '马上放进留言箱…' : '存进留言箱') : null));
  }

  function fields(version) {
    return [
      h('dl', { class: 'defs' }, version.items.map((i) => h('div', { class: 'def' }, h('dt', {}, i.label), h('dd', { text: i.value })))),
      h('div', { class: 'group' }, h('h3', {}, '不碰的'), version.forbidden.length
        ? h('ul', { class: 'sub-list' }, version.forbidden.map((f) => h('li', { text: f })))
        : h('p', { class: 'quiet' }, '没有写。')),
    ];
  }

  function confirmed(d, data) {
    const shown = d.versions.find((v) => v.id === view.version) || d.versions[0];
    const body = [];
    body.push(h('p', { class: shown.is_current ? 'confirmed-note' : 'wait' }, shown.is_current
      ? '这是现在用的第 ' + shown.number + ' 版，你 ' + when(shown.saved_at) + ' 确认的。你当时说：“' + shown.said + '”（' + shown.said_where + '）'
      : '你在看第 ' + shown.number + ' 版，已经被后来的版本替换了。它是 ' + when(shown.saved_at) + ' 确认的，你当时说：“' + shown.said + '”'));
    if (d.versions.length > 1) {
      body.push(h('div', { class: 'version-line', role: 'group', 'aria-label': '看哪一版' }, d.versions.map((v) => h('button', { type: 'button',
        class: 'btn btn-sec btn-sm' + (v.id === shown.id ? ' is-pressed' : ''), 'aria-pressed': v.id === shown.id ? 'true' : 'false',
        onclick: () => { view.version = v.id; T.render(); } }, '第 ' + v.number + ' 版' + (v.is_current ? '（现在用的）' : '') + ' · ' + when(v.saved_at)))));
    }
    body.push(...fields(shown));
    body.push(h('p', { class: 'quiet' }, d.route));
    body.push(h('p', { class: 'quiet' }, d.draft_count
      ? '这个平台上有 ' + d.draft_count + ' 篇稿' + (d.behind_count ? '，其中 ' + d.behind_count + ' 篇是照旧档案（或没有档案时）写的，定稿前要对照现在这版再看一遍。' : '，都是照现在这版写的。')
      : '这个平台上还没有稿子。'));
    body.push(askBox(d.change, '档案只能看。想改，回到对话里说这句话，天机会一项项问你，你点头后存成新的一版：', data));
    return body;
  }

  function missing(d, data) {
    const body = [h('p', { class: 'wait' }, '还没有' + d.name + '的档案。没有档案也能写，只是天机不知道你在这个平台上的习惯。')];
    body.push(h('div', { class: 'group' }, h('h3', {}, '建档要问你这 ' + d.questions.length + ' 个问题'),
      h('ol', { class: 'questions' }, d.questions.map((q) => h('li', { class: 'question' },
        h('p', { class: 'question-text', text: q.question }),
        q.hints.length ? h('ul', { class: 'hint-list' }, q.hints.map((x) => h('li', {},
          h('span', { class: 'hint-value', text: (x.label ? x.label + '：' : '') + x.value }), h('span', { class: 'chip' }, x.basis))))
          : h('p', { class: 'quiet' }, '这一项天机没有可以参考的起点，要听你说。'))))));
    body.push(h('p', { class: 'quiet' }, '带出处的那几句只是天机准备的起点，不是替你答的。每一项都要你自己说了算。' + d.route));
    body.push(askBox(d.ask, '这些问题由对话里的天机来问。回到对话里说这句话，或者存进留言箱：', data));
    return body;
  }

  T.page.view = 'none';
  T.page.path = () => '/api/platforms';
  T.page.paint = (data) => {
    T.crumbs(data);
    const p = data.platforms;
    const body = [T.waitNote(data.features.platforms)];
    $('p-sub').textContent = p ? '五个平台里，' + p.confirmed_count + ' 个建了档案。点一个看它的档案。' : '';
    $('tiles').replaceChildren(...(p ? p.items.map((item, index) => h('button', { type: 'button',
      class: 'tile ' + TONES[index % TONES.length] + (view.name === item.name ? ' is-picked' : ''), 'aria-pressed': view.name === item.name ? 'true' : 'false',
      'data-platform': item.name, onclick: () => pick(item.name) },
      h('span', { class: 'tile-n is-word' }, item.name),
      h('span', { class: 'tile-label' }, item.has_profile ? '第 ' + item.version + ' 版' : '还没建档'))) : []));
    if (p) {
      const d = view.name ? details[view.name] : undefined;
      $('h-platform').textContent = view.name ? view.name + '的档案' : '平台档案';
      if (!view.name) body.push(h('p', { class: 'empty' }, '点上面的一个平台。'));
      else if (!d) body.push(h('p', { class: 'quiet' }, '正在读…'));
      else body.push(...(d.has_profile ? confirmed(d, data) : missing(d, data)));
    }
    $('b-platform').replaceChildren(...body.filter(Boolean));
    T.foot(data);
  };

  // 重新读取时，连已经读过的档案一起重读
  $('reload').addEventListener('click', () => { Object.keys(details).forEach((k) => delete details[k]); if (view.name) pick(view.name); });

  T.start().then(() => {
    const data = T.page.data;
    if (!data || !data.platforms) return;
    const asked = decodeURIComponent(location.hash.slice(1));
    const first = data.platforms.items.find((i) => i.name === asked) || data.platforms.items.find((i) => i.has_profile) || data.platforms.items[0];
    if (first) pick(first.name);
  });
})();
