/* 天机工作台 · 收藏箱。公共部分在 common.js。 */
(() => {
  'use strict';

  const T = window.Tianji;
  const { $, h, when, app, toast, schedule, isPending } = T;

  // 查找条件和展开的原文只放在内存里。
  const want = { query: '', tags: [], platform: '', stopped: false };
  const draft = { query: '' };
  const opened = {};    // 收藏编号 → 读到的原文（null 表示正在读）

  const filtering = () => !!(want.query || want.tags.length || want.platform || want.stopped);

  function search(changes) {
    Object.assign(want, changes);
    T.load(true);
  }

  async function open(item) {
    if (item.id in opened) { delete opened[item.id]; T.render(); return; }
    opened[item.id] = null;
    T.render();
    try {
      opened[item.id] = (await T.api('/api/saves/show', { id: item.id })).save;
    } catch (error) {
      delete opened[item.id];
      toast('没读到原文：' + error.message, { bad: true, close: true });
    }
    T.render();
  }

  function original(item) {
    const detail = opened[item.id];
    if (detail === undefined) return null;
    if (detail === null) return h('p', { class: 'quiet' }, '正在读原文…');
    return h('div', { class: 'original pop' },
      h('span', { class: 'original-label' }, '原文'),
      h('p', { class: 'original-text', text: detail.text }),
      h('p', { class: 'quote' }, '你存的时候说：“' + detail.said + '”（' + detail.said_where + '）'),
      detail.used_in.length ? h('p', { class: 'quote' }, '用进过：', detail.used_in.map((u, i) => [i ? '、' : '',
        u.task_id ? h('a', { href: '/drafts#task=' + encodeURIComponent(u.task_id), text: u.label }) : u.label])) : null);
  }

  function saveCard(item, data) {
    const pend = isPending('disable-saves', item.id);
    const asked = isPending('note', 'promote-' + item.id);
    const state = !item.in_use ? h('span', { class: 'chip chip-off' }, '已停用')
      : item.promoted ? h('span', { class: 'chip chip-ok' }, '已升格为学习条目')
        : item.can_promote ? h('span', { class: 'chip chip-warn' }, '可以升格为学习条目') : null;
    return h('article', { class: 'row save' + (item.in_use ? '' : ' is-off') + (pend ? ' is-pending' : ''), id: 'save-' + item.id },
      h('p', { class: 'row-text save-gist', text: item.gist }),
      h('div', { class: 'row-meta' }, state,
        item.tags.map((t) => h('button', { type: 'button', class: 'tag' + (want.tags.includes(t.label) ? ' is-on' : ''),
          'aria-pressed': want.tags.includes(t.label) ? 'true' : 'false', title: '只看带这个标签的', onclick: () => toggleTag(t.label) },
          h('span', { class: 'tag-kind' }, t.kind), t.value))),
      h('div', { class: 'row-meta' },
        h('span', { class: 'chip' }, when(item.saved_at) + ' 存的'),
        h('span', { class: 'chip' }, item.how),
        item.origin ? h('span', { class: 'chip' }, '出处：' + item.origin + (item.author ? ' · ' + item.author : '')) : null,
        item.use_count ? h('span', { class: 'chip chip-kind' }, '用进过 ' + item.use_count + ' 版稿子') : h('span', { class: 'chip' }, '还没用过')),
      item.can_promote ? h('p', { class: 'quote' }, '这条已经用进过稿子。想把它拆细了收进学习库，要由天机讲给你听、你点头才行，这一步在对话里做。') : null,
      original(item),
      pend ? h('span', { class: 'pending-note' }, '马上停用…') : h('div', { class: 'row-actions is-left' },
        h('button', { type: 'button', class: 'btn btn-sec btn-sm', 'aria-expanded': item.id in opened ? 'true' : 'false', onclick: () => open(item) },
          item.id in opened ? '收起原文' : '看原文'),
        item.can_promote && data.features.inbox.state === 'ready' ? h('button', { type: 'button', class: 'btn btn-pri btn-sm', disabled: app.busy || asked,
          onclick: () => schedule({ kind: 'note', id: 'promote-' + item.id, path: '/api/inbox/add', label: '这句话准备放进留言箱',
            body: { text: '把这条收藏升格成学习条目：' + item.gist + '（收藏编号 ' + item.id + '）' } }) }, asked ? '马上放进留言箱…' : '留言让天机来办') : null,
        item.in_use ? h('button', { type: 'button', class: 'btn btn-sec btn-sm', disabled: app.busy,
          onclick: () => schedule({ kind: 'disable-saves', id: item.id, path: '/api/saves/disable', body: { id: item.id }, label: '已标记停用这条收藏' }) }, '停用') : null));
  }

  function toggleTag(label) {
    search({ tags: want.tags.includes(label) ? want.tags.filter((t) => t !== label) : want.tags.concat(label) });
  }

  function finder(data) {
    const s = data.saves;
    const platforms = [''].concat(data.platform_names || []);
    return h('form', { class: 'form finder', role: 'search', onsubmit: (e) => { e.preventDefault(); search({ query: draft.query.trim() }); } },
      h('div', { class: 'form-grid' },
        h('label', {}, '按词找（要点、标签、出处、原文里有这个词）', h('input', { class: 'field', id: 'find-words', type: 'search', value: draft.query, maxlength: '100',
          placeholder: '比如：结尾', oninput: (e) => { draft.query = e.target.value; } })),
        h('label', {}, '只看哪个平台的', h('select', { class: 'field', id: 'find-platform', onchange: (e) => search({ platform: e.target.value }) },
          platforms.map((p) => h('option', { value: p, selected: want.platform === p }, p || '所有平台'))))),
      s.facets.map((f) => h('div', { class: 'tag-line' }, h('span', { class: 'tag-line-name' }, f.kind),
        f.tags.map((t) => h('button', { type: 'button', class: 'tag' + (want.tags.includes(t.label) ? ' is-on' : ''),
          'aria-pressed': want.tags.includes(t.label) ? 'true' : 'false', onclick: () => toggleTag(t.label) }, t.value)))),
      h('div', { class: 'btn-row' },
        h('button', { type: 'submit', class: 'btn btn-pri btn-sm' }, '找'),
        h('button', { type: 'button', class: 'btn btn-sec btn-sm' + (want.stopped ? ' is-pressed' : ''), id: 'show-stopped', 'aria-pressed': want.stopped ? 'true' : 'false',
          onclick: () => search({ stopped: !want.stopped }) }, want.stopped ? '✓ 连已停用的一起看' : '连已停用的一起看'),
        filtering() ? h('button', { type: 'button', class: 'btn btn-sec btn-sm', id: 'clear-find',
          onclick: () => { draft.query = ''; search({ query: '', tags: [], platform: '', stopped: false }); } }, '清掉条件，看全部') : null));
  }

  T.page.view = 'none';
  T.page.request = () => ['/api/saves/search', { query: want.query, tags: want.tags, platform: want.platform, include_stopped: want.stopped }];
  T.page.path = () => JSON.stringify(T.page.request());
  T.page.idle = () => !draft.query || draft.query.trim() === want.query;
  T.page.paint = (data) => {
    T.crumbs(data);
    const s = data.saves;
    $('n-saves').textContent = s ? s.in_use_count : '';
    const body = [T.waitNote(data.features.saves)];
    if (s) {
      $('s-sub').textContent = s.total
        ? '一共 ' + s.total + ' 条，在用 ' + s.in_use_count + ' 条' + (s.promote_count ? '，其中 ' + s.promote_count + ' 条用进过稿子、可以升格为学习条目' : '') + '。'
        : '';
      if (!s.total) {
        body.push(h('p', { class: 'empty' }, '收藏箱还是空的。在对话里把看到的好内容丢给天机，说“存一下”，它讲完要点、你点头后就会出现在这里。'));
      } else {
        body.push(finder(data));
        body.push(h('p', { class: 'quiet', id: 'found-line' }, filtering() || s.filtered
          ? '按现在的条件找到 ' + s.found + ' 条。' + (s.found ? '' : '换个说法，或者只按标签、平台筛。这里是按字面找的，不懂近义词。')
          : '最近存的排在前面。'));
        body.push(h('div', { class: 'rows' }, s.items.map((i) => saveCard(i, data))));
        if (s.truncated) body.push(h('p', { class: 'quiet' }, '太多了，只列了前 200 条。加个条件缩小范围。'));
      }
      body.push(h('p', { class: 'quiet' }, '收藏是别人的内容，只用来帮你写：借角度、结构、手法，不会原样进稿子，也不会写成你的经历。'));
    }
    $('b-saves').replaceChildren(...body.filter(Boolean));
    T.foot(data);
  };

  T.start();
})();
