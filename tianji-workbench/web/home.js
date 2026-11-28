/* 天机工作台 · 首页“今天”。公共部分在 common.js。 */
(() => {
  'use strict';

  const T = window.Tianji;
  const { $, h, when, dayName, clock, app, schedule, isPending, isConfirming, ask, confirmBox, goTo } = T;
  const NEWS_FIRST = 10;
  const draftLink = (id) => '/drafts#task=' + encodeURIComponent(id);

  /* ---------- 上次停在哪 ---------- */
  function renderLast(data) {
    const last = data.last;
    const body = [];
    if (!last) {
      body.push(h('p', { class: 'empty' }, '还没有稿子。回到对话里跟天机说想写什么，写出来的稿会出现在这里。'));
    } else {
      body.push(h('p', { class: 'last-title', text: last.title }));
      body.push(h('div', { class: 'row-meta' },
        h('span', { class: 'chip chip-kind' }, last.platform_label + ' · ' + last.type_label),
        h('span', { class: 'chip ' + (last.state === 'review_pending' || last.state === 'selection_pending' ? 'chip-warn' : '') }, last.state_label),
        last.version_count ? h('span', { class: 'chip' }, '第 ' + last.version_count + ' 版 · ' + when(last.saved_at) + ' 存的') : h('span', { class: 'chip' }, '还没有正文'),
        last.check_label ? h('span', { class: 'chip ' + (last.check_label === '被拦下' ? 'chip-warn' : 'chip-ok') }, last.check_label) : null));
      if (last.missing.length) {
        body.push(h('div', { class: 'group' }, h('h3', {}, '还差什么'), h('ul', { class: 'sub-list' }, last.missing.map((m) => h('li', { text: m })))));
      }
      body.push(h('div', { class: 'btn-row' },
        h('a', { class: 'btn btn-pri', href: draftLink(last.id) }, '打开这篇稿'),
        data.draft_count > 1 ? h('a', { class: 'btn btn-night', href: '/drafts' }, '看全部 ' + data.draft_count + ' 篇') : null));
    }
    const flow = data.last_flow;
    if (flow) {
      body.push(h('div', { class: 'group' }, h('h3', {}, '进行中的创作流程'),
        h('p', { class: 'row-text', text: '《' + flow.title + '》第 ' + flow.current + ' / ' + flow.total + ' 站“' + flow.station + '”' + (flow.waiting ? '，等你选' : '') }),
        h('div', { class: 'btn-row' }, h('a', { class: 'btn ' + (last ? 'btn-night' : 'btn-pri'), href: flow.link }, '打开这条流程'))));
    }
    $('b-last').replaceChildren(...body);
  }

  /* ---------- 等你点头 ---------- */
  function preferenceItem(item) {
    const pend = isPending('disable-preferences', item.id);
    return h('div', { class: 'row' + (pend ? ' is-pending' : ''), id: 'wait-' + item.id },
      h('div', { class: 'row-meta' }, h('span', { class: 'chip chip-kind' }, '偏好'),
        h('span', { class: 'chip' }, '适用：' + item.scope_label), h('span', { class: 'chip' }, when(item.when))),
      h('p', { class: 'row-text', text: item.text }),
      item.said ? h('p', { class: 'quote' }, '天机是从这句话猜的：“' + item.said.text + '”') : null,
      h('p', { class: 'quote' }, '以后所有这类内容都照这条来吗？'),
      pend ? h('span', { class: 'pending-note' }, '马上去掉…') : h('div', { class: 'row-actions is-left' },
        item.can_confirm ? h('button', { type: 'button', class: 'btn btn-pri btn-sm', disabled: app.busy,
          onclick: () => ask('/api/preferences/prepare-pending', { id: item.id }, { kind: 'pref-pending', id: item.id, cancel: '再想想' }) }, '以后都这样') : null,
        h('button', { type: 'button', class: 'btn btn-night btn-sm', disabled: app.busy,
          onclick: () => schedule({ kind: 'disable-preferences', id: item.id, path: '/api/preferences/disable', body: { id: item.id }, label: '这条偏好不记了' }) }, '不用记')),
      item.can_confirm ? null : h('p', { class: 'quote' }, '想让它生效，回到对话里跟天机确认。'),
      isConfirming('pref-pending', item.id) ? confirmBox() : null);
  }

  function optionsItem(item) {
    const word = item.kind === 'topic' ? '选题' : '开头';
    const picked = app.pending && app.pending.kind === 'select' && app.pending.id === item.id ? app.pending.option : null;
    return h('div', { class: 'row' + (picked ? ' is-pending' : ''), id: 'wait-' + item.id },
      h('div', { class: 'row-meta' }, h('span', { class: 'chip chip-kind' }, word), h('span', { class: 'chip' }, item.platform_label),
        item.kind === 'hook' ? h('span', { class: 'chip' }, '《' + item.title + '》') : null, h('span', { class: 'chip' }, when(item.when))),
      h('p', { class: 'quote' }, '天机给了 ' + item.options.length + ' 个' + word + '，点一个就选好。'),
      h('div', { class: 'opts' }, item.options.map((o) => h('button', { type: 'button', disabled: app.busy || !!picked,
        class: 'opt' + (picked === o.id ? ' is-on' : ''), 'aria-pressed': picked === o.id ? 'true' : 'false',
        onclick: () => schedule({ kind: 'select', id: item.id, option: o.id, path: '/api/options/select',
          body: { task: item.id, stage: item.kind, option: o.id }, label: '已选这个' + word }) },
        h('span', { class: 'opt-text', text: o.text }),
        h('span', { class: 'opt-note' }, o.mechanism + ' · ' + o.why),
        h('span', { class: 'opt-mark' }, picked === o.id ? '✓ 马上选定' : '选这个')))));
  }

  function waitingItem(item) {
    if (item.kind === 'preference') return preferenceItem(item);
    if (item.kind === 'topic' || item.kind === 'hook') return optionsItem(item);
    if (item.kind === 'review') {
      return h('div', { class: 'row', id: 'wait-' + item.id },
        h('div', { class: 'row-meta' }, h('span', { class: 'chip chip-kind' }, '稿子'),
          h('span', { class: 'chip ' + (item.check_label === '被拦下' ? 'chip-warn' : 'chip-ok') }, item.check_label), h('span', { class: 'chip' }, when(item.when))),
        h('p', { class: 'row-text', text: '《' + item.title + '》第 ' + item.version_number + ' 版等你看。' }),
        h('div', { class: 'row-actions is-left' }, h('a', { class: 'btn btn-pri btn-sm', href: draftLink(item.id) }, '去看这一版')));
    }
    if (item.kind === 'flow') {
      return h('div', { class: 'row', id: 'wait-' + item.id },
        h('div', { class: 'row-meta' }, h('span', { class: 'chip chip-kind' }, '创作流程'), h('span', { class: 'chip' }, when(item.when))),
        h('p', { class: 'row-text', text: item.text }),
        h('div', { class: 'row-actions is-left' }, h('a', { class: 'btn btn-pri btn-sm', href: item.link }, item.has_candidates ? '去选' : '去看看')));
    }
    const hint = item.kind === 'report' ? '回到对话里说“看人物报告”，核对完采访才算做完。' : '回到对话里看这几版，选定一版才会生效。';
    return h('div', { class: 'row', id: 'wait-' + item.id },
      h('div', { class: 'row-meta' }, h('span', { class: 'chip chip-kind' }, item.kind === 'report' ? '采访' : '定位')),
      h('p', { class: 'row-text', text: item.text }), h('p', { class: 'quote' }, hint));
  }

  function renderWaiting(data) {
    const items = data.waiting.items;
    $('n-waiting').textContent = items.length;
    $('b-waiting').replaceChildren(...(items.length ? items.map(waitingItem)
      : [h('p', { class: 'empty' }, '现在没有等你点头的事。')]));
  }

  /* ---------- 最近动态 ---------- */
  function newsRow(row) {
    const who = { you: '你', tianji: '天机', system: '系统' }[row.who] || '';
    return h('li', { class: 'news news-' + row.who },
      h('span', { class: 'news-time' }, clock(row.when)),
      h('span', { class: 'news-who' }, who),
      row.link ? h('a', { class: 'news-text', href: row.link, text: row.text }) : h('span', { class: 'news-text', text: row.text }));
  }

  function newsDays(rows) {
    const out = [];
    let day = null;
    let list = null;
    for (const row of rows) {
      const name = dayName(row.when);
      if (name !== day) {
        day = name;
        list = h('ul', { class: 'news-list' });
        out.push(h('div', { class: 'group' }, h('h3', {}, name), list));
      }
      list.append(newsRow(row));
    }
    return out;
  }

  function renderNews(data) {
    const rows = data.timeline;
    const today = rows.filter((r) => dayName(r.when) === '今天').length;
    $('n-news').textContent = rows.length || '';
    const body = [];
    if (rows.length) body.push(h('p', { class: 'quiet', id: 'news-count' }, '下面列了最近 ' + rows.length + ' 条' + (today ? '，其中今天 ' + today + ' 条。' : '，今天还没有新的。')));
    if (!rows.length) body.push(h('p', { class: 'empty' }, '还没有动态。在对话里和天机做过的事，会一条条出现在这里。'));
    body.push(...newsDays(rows.slice(0, NEWS_FIRST)));
    if (rows.length > NEWS_FIRST) body.push(T.fold('news-more', '再往前的 ' + (rows.length - NEWS_FIRST) + ' 条', newsDays(rows.slice(NEWS_FIRST))));
    $('b-news').replaceChildren(...body);
  }

  /* ---------- 页头和积木 ---------- */
  function renderTop(data) {
    const now = new Date();
    $('today-label').textContent = '今天 · ' + (now.getMonth() + 1) + ' 月 ' + now.getDate() + ' 日 周' + '日一二三四五六'[now.getDay()];
    T.crumbs(data);
    const waiting = data.waiting.count;
    $('hero-title').replaceChildren(...(waiting
      ? ['今天有 ', h('span', { class: 'accent' }, waiting + ' 件事'), '等你点头。'] : ['今天没有等你点头的事。']));
    $('hero-sub').textContent = (data.last && data.last.version_count
      ? '上次停在《' + data.last.title + '》第 ' + data.last.version_count + ' 版。' : '还没有写到一半的稿子。')
      + '点右边的积木，下面对应的板块会亮起来。';
    const tiles = [
      { id: 'sec-last', label: '稿件', n: data.draft_count, tone: 'block-white' },
      { id: 'sec-waiting', label: '点头', n: waiting, tone: 'block-cyan' },
      { id: 'sec-news', label: '动态', n: data.timeline.length, tone: 'block-lav' },
      { id: 'sec-inbox', label: '留言', n: data.inbox ? data.inbox.pending_count : '—', tone: 'block-orange' },
    ];
    const holder = $('blocks');
    holder.querySelectorAll('.block').forEach((b) => b.remove());
    for (const t of tiles) {
      holder.append(h('button', { type: 'button', class: 'block ' + t.tone + (app.focus === t.id ? ' is-up' : ''),
        'aria-pressed': app.focus === t.id ? 'true' : 'false', 'aria-label': t.label + '：' + t.n,
        onclick: () => { app.focus = t.id; goTo(t.id); T.render(); } },
        h('span', { class: 'block-n' }, t.n), h('span', { class: 'block-label' }, t.label)));
    }
    T.foot(data);
  }

  T.page.view = 'none';
  T.page.path = () => '/api/home';
  T.page.paint = (data) => {
    renderTop(data);
    renderLast(data);
    renderWaiting(data);
    renderNews(data);
    $('n-inbox').textContent = data.inbox ? data.inbox.pending_count : '';
    $('b-inbox').replaceChildren(...T.inboxNodes(data.inbox, data.features.inbox));
  };

  T.start().then(() => {
    const hash = decodeURIComponent(location.hash.slice(1));
    if (hash.startsWith('sec-')) goTo(hash);
  });
})();
