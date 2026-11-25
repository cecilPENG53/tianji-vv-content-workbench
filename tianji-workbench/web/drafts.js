/* 天机工作台 · 稿件页：列表和单篇。公共部分在 common.js。 */
(() => {
  'use strict';

  const T = window.Tianji;
  const { $, h, when, app, toast, schedule } = T;

  // 你改过、还没存成新版本的段落只放在内存里；换一篇或刷新就没了，所以离开前会提醒。
  const draft = { edits: {}, editing: null, editText: '', asking: null, askText: '', diff: false };
  const resetDraft = () => Object.assign(draft, { edits: {}, editing: null, editText: '', asking: null, askText: '', diff: false });
  const dirty = () => Object.keys(draft.edits).length > 0;

  function route() {
    const args = new URLSearchParams(location.hash.slice(1));
    return { task: args.get('task'), version: args.get('v') };
  }
  const link = (task, version) => '/drafts#task=' + encodeURIComponent(task) + (version ? '&v=' + encodeURIComponent(version) : '');

  /* ---------- 列表 ---------- */
  function listCard(d) {
    return h('a', { class: 'draft-card', href: link(d.id) },
      h('span', { class: 'draft-card-title', text: d.title }),
      h('span', { class: 'row-meta' },
        h('span', { class: 'chip chip-kind' }, d.platform_label + ' · ' + d.type_label),
        h('span', { class: 'chip ' + (d.state === 'review_pending' || d.state === 'selection_pending' ? 'chip-warn' : d.state === 'approved' || d.state === 'exported' ? 'chip-ok' : '') }, d.state_label),
        d.version_count ? h('span', { class: 'chip' }, '第 ' + d.version_count + ' 版 · ' + when(d.saved_at) + ' 存的') : h('span', { class: 'chip' }, '还没有正文'),
        d.check_label ? h('span', { class: 'chip ' + (d.check_label === '被拦下' ? 'chip-warn' : 'chip-ok') }, d.check_label) : null),
      d.missing.length ? h('span', { class: 'quote', text: d.missing[0] }) : null);
  }

  function paintList(data) {
    $('d-one').hidden = true;
    $('d-list').hidden = false;
    T.crumbs(data);
    document.title = '稿件 · 天机工作台';
    $('d-title').textContent = '稿件';
    $('d-sub').textContent = data.items.length
      ? '一共 ' + data.items.length + ' 篇，' + data.with_text_count + ' 篇有正文。最近动过的排在前面。'
      : '';
    setActions([]);
    $('d-list').replaceChildren(...(data.items.length ? data.items.map(listCard)
      : [h('p', { class: 'empty' }, '还没有稿子。回到对话里跟天机说想写什么，写出来的稿会出现在这里。')]));
  }

  /* ---------- 单篇 ---------- */
  function setActions(nodes) {
    const reload = $('reload');
    $('d-actions').replaceChildren(...nodes.filter(Boolean), reload);
  }

  const currentText = (p) => (p.id in draft.edits ? draft.edits[p.id] : p.text);

  function fullText(data) {
    const title = (data.titles.items.find((t) => t.chosen) || {}).text || data.task.title;
    return [title].concat(data.version.paragraphs.map(currentText)).join('\n\n');
  }

  async function save(data) {
    const version = data.version;
    const body = { task: data.task.id, base: version.id, paragraphs: version.paragraphs.map((p) => ({ id: p.id, text: currentText(p) })) };
    const done = await T.write('/api/drafts/save', body, { life: 9000, onDone: () => { resetDraft(); history.replaceState(null, '', link(data.task.id)); } });
    if (done) T.goTo('sec-check');
  }

  function paragraph(p, data) {
    const editable = data.version.is_latest && !app.busy;
    const edited = p.id in draft.edits;
    const box = h('div', { class: 'para' + (edited ? ' is-edited' : ''), id: 'para-' + p.id });
    if (draft.diff && p.old !== null) {
      box.append(h('p', { class: 'para-old pop', text: p.is_new ? '上一版没有这一段。' : '上一版：' + p.old }));
    }
    if (draft.editing === p.id) {
      box.append(h('div', { class: 'edit pop' },
        h('label', { for: 'edit-' + p.id }, '直接改这一段'),
        h('textarea', { id: 'edit-' + p.id, rows: '3', value: draft.editText, maxlength: '5000', oninput: (e) => { draft.editText = e.target.value; } }),
        h('div', { class: 'btn-row' },
          h('button', { type: 'button', class: 'btn btn-pri btn-sm', onclick: () => {
            const text = draft.editText.trim();
            draft.editing = null;
            if (!text) { toast('段落不能是空的。想删掉这段，留言让天机改。', { life: 3500 }); T.render(); return; }
            if (text === p.text) delete draft.edits[p.id]; else draft.edits[p.id] = text;
            T.render();
          } }, '改好了'),
          h('button', { type: 'button', class: 'btn btn-sec btn-sm', onclick: () => { draft.editing = null; T.render(); } }, '不改了'))));
    } else {
      box.append(h('p', { class: 'para-text' + (draft.diff && p.old !== null ? ' is-changed' : ''), text: currentText(p) }));
    }
    if (draft.asking === p.id) {
      box.append(h('div', { class: 'edit pop' },
        h('label', { for: 'ask-' + p.id }, '想让天机怎么改这段'),
        h('input', { id: 'ask-' + p.id, class: 'field', type: 'text', value: draft.askText, maxlength: '300', placeholder: '比如：改得更口语一点',
          oninput: (e) => { draft.askText = e.target.value; } }),
        h('div', { class: 'btn-row' },
          h('button', { type: 'button', class: 'btn btn-pri btn-sm', onclick: () => {
            const want = draft.askText.trim();
            if (!want) { toast('先写一句想怎么改。', { life: 2500 }); return; }
            const head = p.text.length > 14 ? p.text.slice(0, 14) + '…' : p.text;
            const text = '第 ' + p.number + ' 段（“' + head + '”）：' + want;
            draft.asking = null; draft.askText = '';
            schedule({ kind: 'note', id: 'new', draft: text, path: '/api/inbox/add', body: { text, target: data.version.id },
              label: '这句话准备放进留言箱', onUndo: () => { draft.asking = p.id; draft.askText = want; } });
          } }, '放进留言箱'),
          h('button', { type: 'button', class: 'btn btn-sec btn-sm', onclick: () => { draft.asking = null; T.render(); } }, '算了'))));
    }
    const basis = p.basis.map((b) => {
      const text = b.label + (b.note ? '（' + b.note + '）' : '');
      return b.turn_id ? h('a', { class: 'chip chip-src', href: '/profile#turn-' + b.turn_id, title: '去看这段原话' }, text)
        : h('span', { class: 'chip chip-kind' }, '依据：' + text);
    });
    const idle = draft.editing !== p.id && draft.asking !== p.id;
    box.append(h('div', { class: 'para-foot' },
      h('span', { class: 'para-no' }, '第 ' + p.number + ' 段'),
      edited ? h('span', { class: 'chip chip-warn' }, '改过，还没存') : null,
      basis,
      idle && editable ? h('span', { class: 'para-actions' },
        h('button', { type: 'button', class: 'btn-mini', onclick: () => { draft.editing = p.id; draft.editText = currentText(p); draft.asking = null; T.render(); focus('edit-' + p.id); } }, '自己改'),
        data.notes ? h('button', { type: 'button', class: 'btn-mini', onclick: () => { draft.asking = p.id; draft.askText = ''; draft.editing = null; T.render(); focus('ask-' + p.id); } }, '让天机改这段') : null) : null));
    return box;
  }

  function focus(id) {
    const box = $(id);
    if (box) { box.focus(); try { box.setSelectionRange(box.value.length, box.value.length); } catch (error) { /* 不要紧 */ } }
  }

  function paintTitles(data) {
    const t = data.titles;
    const body = [];
    if (!t.items.length) body.push(h('p', { class: 'empty' }, '这篇还没有标题，也还没有选题。'));
    if (t.items.length && t.source === 'topic') {
      body.push(h('p', { class: 'quiet' }, '引擎现在不单独存标题，这里列的是这篇的选题方向。等天机把标题单独记下来，这里会换成标题。'));
    }
    for (const item of t.items) {
      body.push(h('div', { class: 'title-row' + (item.ok ? '' : ' is-over') + (item.chosen ? ' is-chosen' : '') },
        h('span', { class: 'title-text', text: item.text }),
        h('span', { class: 'title-meta' },
          h('span', { class: 'title-count' }, item.count + ' / ' + item.limit),
          h('span', { class: 'title-note' }, item.ok ? (item.chosen ? '✓ 在用' : '候选') : '超了 ' + item.over_by + ' 个字，不能用'))));
    }
    $('b-title').replaceChildren(...body);
  }

  function paintCheck(data) {
    const c = data.version && data.version.check;
    if (!c) { $('b-check').replaceChildren(h('p', { class: 'empty' }, '还没有正文，没有可检查的。')); return; }
    const body = [h('p', { class: 'check-label ' + (c.passed ? 'is-ok' : 'is-bad') }, c.label), h('p', { text: c.summary })];
    if (c.blockers.length) body.push(h('div', { class: 'group' }, h('h3', {}, '被拦的原因'), h('ul', { class: 'sub-list' }, c.blockers.map((b) => h('li', { text: b })))));
    if (c.reminders && c.reminders.length) {   // 为表达设计的经历：只提醒，不拦
      body.push(h('div', { class: 'group', id: 'b-reminders' }, h('h3', {}, c.reminder_title),
        h('ul', { class: 'sub-list' }, c.reminders.map((r) => h('li', { text: '“' + r + '”' }))),
        c.reminder_note ? h('p', { class: 'quiet', text: c.reminder_note }) : null));
    }
    if (c.warnings.length) body.push(h('div', { class: 'group' }, h('h3', {}, '要留意的'), h('ul', { class: 'sub-list' }, c.warnings.map((b) => h('li', { text: b })))));
    if (c.seconds) body.push(h('p', { class: 'quiet' }, '照正常语速念出来，大约 ' + c.seconds + ' 秒。'));
    if (dirty()) body.push(h('p', { class: 'quiet' }, '这是对已存的这一版的检查。你刚改的内容要存成新版本后才会检查。'));
    $('b-check').replaceChildren(...body);
  }

  function paintUsed(data) {
    const u = data.version && data.version.used;
    const groups = !u ? [] : [
      ['你的原话', u.words.map((w) => (w.turn_id ? h('a', { href: '/profile#turn-' + w.turn_id, text: w.label }) : w.label)), 'count-cyan'],
      ['关于你的事', u.facts, 'count-mint'],
      ['方法卡', u.methods.map((m) => m.label), 'count-lav'],
      ['别的资料', u.others.map((m) => m.label), 'count-white'],
      ['照着的长期偏好', u.preferences, 'count-orange'],
      ['用到的收藏', u.saves, 'count-white'],
    ].filter((g) => g[1].length);
    const body = groups.map(([name, items, tone]) => h('div', { class: 'used' },
      h('span', { class: 'count ' + tone }, items.length),
      h('div', { class: 'used-body' }, h('span', { class: 'used-name' }, name), h('ul', { class: 'sub-list' }, items.map((i) => h('li', {}, i))))));
    if (!groups.length) body.push(h('p', { class: 'empty' }, data.version ? '引擎没有记下这一版用了哪些资料。' : '还没有正文。'));
    else body.push(h('p', { class: 'quiet' }, '只列引擎记下来的。没有列在这里的，天机没有用。'));
    $('b-used').replaceChildren(...body);
  }

  function paintNotes(data) {
    $('n-notes').textContent = data.notes ? data.notes.pending_count : '';
    const body = [T.waitNote(data.features.inbox)];
    if (data.notes) {
      body.push(T.noteList(data.notes.items, data.version ? '这篇还没有留言。点某一段下面的“让天机改这段”，写一句就行。' : '这篇还没有留言。'));
      body.push(T.sayBox());
    }
    $('b-notes').replaceChildren(...body.flat().filter(Boolean));
  }

  function paintOne(data) {
    $('d-list').hidden = true;
    $('d-one').hidden = false;
    const v = data.version;
    T.crumbs(data, [h('a', { class: 'pill pill-link', href: '/drafts' }, '← 全部稿件'),
      h('span', { class: 'pill pill-kind' }, data.task.platform_label + ' · ' + data.task.type_label),
      h('span', { class: 'pill ' + (data.task.state === 'review_pending' ? 'pill-warn' : '') }, data.task.state_label)]);
    document.title = data.task.title + ' · 天机工作台';
    $('d-title').textContent = data.task.title;
    $('d-sub').textContent = v
      ? '第 ' + v.number + ' 版 · ' + when(v.saved_at) + ' 存的' + (dirty() ? ' · 有改动还没存成新版本' : '')
      : (data.task.missing[0] || '这篇还没有正文。');

    const picker = data.versions.length > 1 ? h('select', { class: 'field field-pick', id: 'pick-version', 'aria-label': '看哪一版',
      onchange: (e) => { if (leaveOk()) { resetDraft(); location.hash = link(data.task.id, e.target.value).split('#')[1]; } else e.target.value = v.id; } },
      data.versions.map((x) => h('option', { value: x.id, selected: x.id === v.id }, '第 ' + x.number + ' 版 · ' + when(x.saved_at)))) : null;
    const copyButton = v ? h('button', { type: 'button', class: 'btn btn-sec', id: 'copy-all',
      onclick: () => T.copy(fullText(data), copyButton, '全文已复制，标题在第一行。') }, '复制全文') : null;
    setActions([
      picker,
      v && v.has_previous ? h('button', { type: 'button', class: 'btn btn-sec' + (draft.diff ? ' is-pressed' : ''), id: 'toggle-diff', 'aria-pressed': draft.diff ? 'true' : 'false',
        onclick: () => { draft.diff = !draft.diff; T.render(); } }, draft.diff ? '收起对比' : '和上一版比') : null,
      copyButton,
      v && dirty() ? h('button', { type: 'button', class: 'btn btn-pri pop', id: 'save-version', disabled: app.busy, onclick: () => save(data) }, '存成第 ' + (data.versions.length + 1) + ' 版') : null]);

    paintTitles(data);
    const body = [];
    if (!v) {
      body.push(h('p', { class: 'empty' }, '这篇还没有正文。'));
      data.task.missing.forEach((m) => body.push(h('p', { class: 'quiet', text: m })));
    } else {
      if (!v.is_latest) body.push(h('p', { class: 'wait' }, '你在看第 ' + v.number + ' 版，只能看。要改，请切回最新的第 ' + data.versions.length + ' 版。'));
      if (draft.diff) body.push(h('p', { class: 'quiet' }, v.changed_count ? '和上一版比，有 ' + v.changed_count + ' 段不一样，旧的写法标在上面。' : '和上一版比，正文没有变化。'));
      body.push(...v.paragraphs.map((p) => paragraph(p, data)));
    }
    $('b-body').replaceChildren(...body);
    paintCheck(data);
    paintUsed(data);
    paintNotes(data);
  }

  /* ---------- 离开前提醒还没存的改动 ---------- */
  const leaveOk = () => !dirty() || window.confirm('你改过的段落还没存成新版本，离开就没了。确定离开？');
  window.addEventListener('beforeunload', (event) => { if (dirty()) { event.preventDefault(); event.returnValue = ''; } });
  window.addEventListener('hashchange', () => { resetDraft(); T.page.data = null; T.load(true); });

  T.page.view = 'none';
  T.page.path = () => {
    const r = route();
    if (!r.task) return '/api/drafts';
    return '/api/draft?task=' + encodeURIComponent(r.task) + (r.version ? '&version=' + encodeURIComponent(r.version) : '');
  };
  T.page.idle = () => !dirty() && !draft.editing && !draft.asking;
  T.page.paint = (data) => {
    if (data.items) paintList(data); else paintOne(data);
    T.foot(data);
  };

  T.start();
})();
