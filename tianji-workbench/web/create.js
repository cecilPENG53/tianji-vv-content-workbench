/* 天机工作台 · 创作页。公共部分在 common.js。
   一个页面两种样子：/create 是首页（深色），/create#flow=<编号> 是一条流程（浅色）。
   网页自己不写稿：要天机动笔的事，要么存进留言箱，要么给一句可以复制的话。 */
(() => {
  'use strict';

  const T = window.Tianji;
  const { $, h, when, app, schedule } = T;
  const MAX_KEPT = 6;
  const CN = ['一', '二', '三', '四', '五', '六'];
  const ui = {
    intent: '', ability: '', rhythm: 'step', sel: {}, note: '',   // 首页
    method: {}, seen: {}, kept: {}, open: {}, ask: '', checked: {}, // 流程页
  };

  const route = () => {
    const q = new URLSearchParams(location.hash.slice(1));
    return { flow: q.get('flow') || '', station: q.get('station') || '' };
  };
  const flowLink = (id, station) => '/create#flow=' + encodeURIComponent(id) + (station ? '&station=' + station : '');
  const can = (data, name) => ['ready', 'demo'].includes(data.create[name].state);
  const pad = (n) => String(n).padStart(2, '0');
  const pill = (text, cls) => h('span', { class: 'pill ' + (cls || '') }, text);
  const copyButton = (text, label, cls) => {
    const button = h('button', { type: 'button', class: 'btn btn-sm ' + (cls || 'btn-night'),
      onclick: () => T.copy(text, button, '已复制：“' + text + '”。贴到对话里就行。') }, label || '复制这句话');
    return button;
  };

  function top(data, eyebrow, extra) {
    $('c-eyebrow').textContent = eyebrow;
    T.crumbs(data, [extra, data.create.flows.state === 'demo' ? pill('示例模式：创作流程是虚构的', 'pill-demo') : null]);
    T.foot(data);
  }

  /* ================= 首页 ================= */
  function sentenceFor(m) {
    const base = ui.rhythm === 'once' && m.prompt_once ? m.prompt_once : m.prompt;
    const note = ui.note.trim();
    return note ? base + '。补充：' + note : base;
  }

  function pickAbility(id) {
    ui.ability = id;
    ui.note = '';
    T.render();
  }

  function flowsCard(data) {
    const body = [T.waitNote(data.create.flows)];
    if (data.flows) {
      if (!data.flows.length) body.push(h('p', { class: 'empty' }, '还没有进行中的流程。在下面点一样本事开始，天机做起来以后，进度会出现在这里。'));
      for (const f of data.flows) {
        body.push(h('div', { class: 'row c-flow', id: 'flow-' + f.id },
          h('div', { class: 'c-flow-text' },
            h('span', { class: 'c-flow-title', text: f.title }),
            h('div', { class: 'row-meta' },
              h('span', { class: 'chip chip-kind' }, f.module_name),
              h('span', { class: 'chip' }, '走到第 ' + f.current + ' ' + f.unit + '，共 ' + f.total + ' ' + f.unit),
              f.has_rhythm ? h('span', { class: 'chip' }, f.rhythm_label) : null,
              h('span', { class: 'chip ' + (f.waiting ? 'chip-warn' : 'chip-ok') }, f.waiting ? '等你拿主意' : '该天机接着做了'),
              f.updated_at ? h('span', { class: 'chip' }, when(f.updated_at)) : null)),
          h('div', { class: 'btn-row' }, h('a', { class: 'btn btn-pri btn-sm', href: flowLink(f.id) }, f.waiting ? '去拿主意' : '打开看看'))));
      }
    }
    return h('section', { class: 'card', id: 'sec-flows', 'aria-labelledby': 'h-flows' },
      h('div', { class: 'card-head' }, h('h2', { id: 'h-flows' }, '做到一半的'),
        h('span', { class: 'count count-lav' }, data.flows ? data.flows.length : ''),
        h('span', { class: 'card-hint' }, '天机在对话里做到哪一站、哪里等你选，都在这里。')),
      h('div', { class: 'card-body' }, body.filter(Boolean)));
  }

  function intentsSection(data, byId) {
    const current = data.intents.find((i) => i.id === ui.intent);
    return h('section', { class: 'c-sec', id: 'sec-intent', 'aria-labelledby': 'h-intent' },
      h('div', { class: 'c-sec-head' }, h('h2', { id: 'h-intent' }, '先说你现在的情况'),
        h('span', { class: 'quiet' }, '点一句最像你的，下面对应的本事会亮起来。')),
      h('div', { class: 'c-intents' }, data.intents.map((i) => h('button', { type: 'button', class: 'c-intent' + (ui.intent === i.id ? ' is-on' : ''),
        'aria-pressed': ui.intent === i.id ? 'true' : 'false',
        onclick: () => { ui.intent = ui.intent === i.id ? '' : i.id; if (ui.intent) { ui.ability = i.to[0]; ui.note = ''; } T.render(); } }, i.text))),
      current ? h('div', { class: 'c-answer pop', role: 'status', id: 'c-answer' },
        h('span', { class: 'c-answer-k' }, '该点：'), h('b', { text: current.to.map((id) => byId[id].name).join('、') }),
        h('span', { text: current.why }),
        h('button', { type: 'button', class: 'btn btn-night btn-sm', onclick: () => T.goTo('sec-start') }, '去下面开始')) : null);
  }

  function stationButton(s, extra) {
    return h('button', { type: 'button', class: 'c-st ' + (extra.cls || '') + (extra.on ? ' is-on' : ''), 'aria-pressed': extra.on ? 'true' : 'false', onclick: extra.pick },
      h('span', { class: 'c-st-top' }, h('span', { class: 'c-st-n' }, s.n), h('span', { class: 'c-st-state' }, extra.state)),
      h('span', { class: 'c-st-name', text: s.name }),
      h('span', { class: 'c-st-chip t-' + extra.chip.tone }, extra.chip.text));
  }

  function routeCard(data, m) {
    const once = ui.rhythm === 'once' && m.has_rhythm;
    const running = (data.flows || []).find((f) => f.module === m.id);
    const sel = Math.min(ui.sel[m.id] || (running ? running.current : 1), m.stations.length) || 1;
    const s = m.stations[sel - 1];
    const last = sel === m.stations.length;
    return h('div', { class: 'c-route' + (ui.ability === m.id ? ' is-on' : ''), id: 'route-' + m.id },
      h('div', { class: 'c-row-between' },
        h('div', { class: 'c-route-text' },
          h('div', { class: 'row-meta' }, h('h3', {}, m.name),
            running ? h('span', { class: 'chip chip-kind' }, '进行中 · 走到第 ' + running.current + ' ' + m.unit) : null),
          h('span', { text: m.use })),
        h('div', { class: 'btn-row' },
          running ? h('a', { class: 'btn btn-pri btn-sm', href: flowLink(running.id) }, '接着做这一条') : null,
          h('button', { type: 'button', class: 'btn btn-night btn-sm', onclick: () => { pickAbility(m.id); T.goTo('sec-start'); } }, running ? '另开一条新的' : '开始这一条'))),
      h('div', { class: 'c-rail', role: 'group', 'aria-label': m.name + '的路线' }, m.stations.map((st) => {
        const done = running && st.n < running.current;
        const now = running && st.n === running.current;
        return stationButton(st, { on: st.n === sel, cls: done ? 's-done' : now ? 's-current' : '',
          state: done ? '做完了' : now ? '现在在这' : '第 ' + st.n + ' ' + m.unit,
          chip: once ? st.chip_once : st.chip, pick: () => { ui.sel[m.id] = st.n; T.render(); } });
      })),
      h('div', { class: 'c-detail' },
        h('div', {}, h('span', { class: 'c-detail-k' }, '第 ' + sel + ' ' + m.unit + ' · ' + s.name + ' · 这一' + m.unit + '交给你'),
          h('span', { text: once && last ? '直接拿到完整终稿。48 个开头天机在里面全做了、挑好了，默认不摆出来给你看。' : s.gives })),
        h('div', {}, h('span', { class: 'c-detail-k' + (!once && s.stop !== 'none' ? ' is-you' : '') }, '你要做的'),
          h('span', { text: once ? (last ? '什么都不用做，读终稿就行。' : '不用停。这一步天机自己拿主意，不来问你。') : s.you }))));
  }

  function routesSection(data, byId) {
    return h('section', { class: 'c-sec', id: 'sec-routes', 'aria-labelledby': 'h-routes' },
      h('div', { class: 'c-row-between' },
        h('div', { class: 'c-sec-head' }, h('h2', { id: 'h-routes' }, '主线：一条视频从头做到终稿'),
          h('span', { class: 'quiet' }, '每个方块是一站，点开看这一站交什么。橙色标记的站要你拿主意。')),
        h('div', { class: 'c-seg', role: 'group', 'aria-label': '创作节奏' }, ['step', 'once'].map((r) => h('button', { type: 'button',
          class: ui.rhythm === r ? 'is-on' : '', 'aria-pressed': ui.rhythm === r ? 'true' : 'false', id: 'rhythm-' + r,
          onclick: () => { ui.rhythm = r; T.render(); } }, data.rhythms[r].label)))),
      h('p', { class: 'c-rhythm-note', role: 'status', id: 'c-rhythm-note', text: data.rhythms[ui.rhythm].note }),
      data.routes.map((id) => routeCard(data, byId[id])));
  }

  function modulesSection(data, byId) {
    const hot = (data.intents.find((i) => i.id === ui.intent) || { to: [] }).to;
    return h('section', { class: 'c-sec', id: 'sec-all', 'aria-labelledby': 'h-all' },
      h('div', { class: 'c-sec-head' }, h('h2', { id: 'h-all' }, data.modules.length + ' 样本事'),
        h('span', { class: 'quiet' }, '点一块，下面出现“怎么开始”。每块写着会拿到什么。')),
      data.groups.map((g) => h('div', { class: 'c-group g-' + g.id },
        h('div', { class: 'c-sec-head' }, h('span', { class: 'c-group-title' }, g.title), h('span', { class: 'quiet' }, g.hint)),
        h('div', { class: 'c-mods' }, g.modules.map((id) => {
          const m = byId[id];
          const on = ui.ability === id;
          return h('button', { type: 'button', class: 'c-mod' + (on ? ' is-on' : '') + (hot.includes(id) ? ' is-hot' : ''), id: 'mod-' + id,
            'aria-pressed': on ? 'true' : 'false', onclick: () => pickAbility(id) },
            h('span', { class: 'c-mod-top' }, h('span', { class: 'c-mod-name', text: m.name }),
              hot.includes(id) ? h('span', { class: 'c-mod-hot pop' }, '点这个') : null),
            h('span', { class: 'c-mod-use', text: m.use }),
            h('span', { class: 'c-mod-shape', text: m.shape }));
        })))));
  }

  function saveSentence(text) {
    ui.note = '';
    schedule({ kind: 'note', id: 'new', draft: text, path: '/api/inbox/add', body: { text }, label: '这句话准备存进留言箱' });
  }

  function startSection(data, byId) {
    const m = byId[ui.ability];
    const once = ui.rhythm === 'once' && m.has_rhythm;
    const sentence = sentenceFor(m);
    const right = [
      h('div', { class: 'edit' }, h('label', { for: 'c-note' }, '想补一句要求吗（可以不写）'),
        h('input', { id: 'c-note', class: 'field', type: 'text', maxlength: '300', value: ui.note, placeholder: m.placeholder,
          oninput: (e) => { ui.note = e.target.value; $('c-sentence').textContent = sentenceFor(m); } })),
      h('div', { class: 'c-sentence' }, h('span', { class: 'quiet' }, '这句话会交给天机：'), h('span', { class: 'c-sentence-words', id: 'c-sentence', text: sentence })),
      h('div', { class: 'btn-row' },
        data.inbox ? h('button', { type: 'button', class: 'btn btn-pri', id: 'c-save', disabled: app.busy, onclick: () => saveSentence(sentenceFor(m)) }, '存进留言箱') : null,
        (() => { const b = h('button', { type: 'button', class: 'btn btn-night', id: 'c-copy', onclick: () => T.copy(sentenceFor(m), b, '已复制，贴到对话里就行。') }, '复制这句话给天机'); return b; })()),
      T.waitNote(data.features.inbox),
    ];
    if (data.inbox) right.push(T.noteList(data.inbox.items, '留言箱是空的。'), T.sayBox());
    return h('section', { class: 'card c-start', id: 'sec-start', 'aria-labelledby': 'h-start' },
      h('div', { class: 'c-start-col' },
        h('span', { class: 'c-start-kicker' }, '怎么开始'), h('h2', { id: 'h-start', text: m.name }),
        h('dl', { class: 'c-facts' },
          h('dt', {}, '你给'), h('dd', { text: m.gives }),
          h('dt', {}, '你拿到'), h('dd', { text: m.gets }),
          h('dt', { class: 'is-stop' }, '等你的地方'), h('dd', { id: 'c-stops', text: once && m.stops_once ? m.stops_once : m.stops }),
          h('dt', {}, '它会看'), h('dd', { text: m.reads }),
          m.uses && m.uses.length ? [h('dt', {}, '天机里用的'), h('dd', { id: 'c-uses', text: m.uses.join('、') })] : null),
        m.has_rhythm ? h('p', { class: 'quiet' }, '现在选的节奏是“' + data.rhythms[ui.rhythm].label + '”，在上面的主线那里可以换。') : null),
      h('div', { class: 'c-start-col' }, right.flat().filter(Boolean)));
  }

  function baseSection(data) {
    return h('section', { class: 'c-sec', id: 'sec-base', 'aria-labelledby': 'h-base' },
      h('div', { class: 'c-sec-head' }, h('h2', { id: 'h-base' }, '共用的底座'),
        h('span', { class: 'quiet' }, '上面的本事都踩在这三样上。没有也能开工，有了更准。')),
      h('div', { class: 'c-base' }, data.base.map((b) => h('div', { class: 'c-base-card t-' + b.tone },
        h('span', { class: 'c-base-title', text: b.title }), h('span', { text: b.text })))),
      h('p', { class: 'quiet' }, h('a', { href: '/profile' }, '定位和你记下的偏好，在“你的档案”里看'), '。'));
  }

  function paintHome(data) {
    document.body.classList.add('night');
    const byId = Object.fromEntries(data.modules.map((m) => [m.id, m]));
    if (!byId[ui.ability]) ui.ability = (data.routes[0] || data.modules[0].id);
    top(data, '创作');
    $('c-view').replaceChildren(
      h('header', { class: 'hero' }, h('div', { class: 'hero-text' },
        h('h1', {}, '今天想做', h('span', { class: 'accent' }, '哪一件'), '？'),
        h('p', { class: 'lede' }, '这里摆着天机会的 ' + data.modules.length + ' 样创作本事。网页自己不写稿：你在这里点好要做什么，存进留言箱，或者复制一句话，回到对话里天机就照着做。'))),
      flowsCard(data), intentsSection(data, byId), routesSection(data, byId), modulesSection(data, byId), startSection(data, byId),
      baseSection(data), h('p', { class: 'c-credit' }, '创作方法：' + data.credit + ' · 这一页不联网、不带模型，要动脑的事都交给对话里的天机。'));
  }

  /* ================= 流程页 ================= */
  const allItems = (g) => g.sections.flatMap((s) => s.items.map((item, k) => ({ item, s, k: k + 1 })));
  const pendingPick = (g) => (app.pending && app.pending.kind === 'pick' && app.pending.id === g.id ? app.pending : null);

  function itemLabel(g, id) {
    const extra = g.extras.find((e) => e.id === id);
    if (extra) return extra.label;
    const found = allItems(g).find((x) => x.item.id === id);
    if (!found) return '';
    if (found.item.label) return found.item.label;
    const first = g.columns[0] ? found.item.fields[g.columns[0].key] : '';
    if (g.kind === 'openings') return '第 ' + found.s.n + ' 法「' + found.s.name + '」的第 ' + found.k + ' 案';
    if (g.kind === 'topics') return '第 ' + found.s.n + ' 法「' + found.s.name + '」的' + first;
    if (found.item.name && first && g.kind === 'choice' && first.trim() !== found.item.name.trim()) return found.item.name + '——' + (first.length <= 40 ? first : first.slice(0, 39) + '…');
    return found.item.name || first || '选定的那个';
  }

  const labels = (g, ids) => ids.map((id) => itemLabel(g, id)).filter(Boolean).join('、');
  const manyWords = (g, ids) => (ids.length > 1 ? '就要这 ' + ids.length + ' 项：' : '就它了：') + labels(g, ids);

  // 可以多选的组：勾好以后一次选定
  function pickMany(g, ids) {
    if (ids.length === 1) { pick(g, ids[0]); return; }
    schedule({ kind: 'pick', id: g.id, items: ids, delegate: false, path: '/api/create/select',
      body: { group: g.id, items: ids }, label: '“' + manyWords(g, ids) + '”' });
  }

  function pick(g, itemId, delegate) {
    schedule({ kind: 'pick', id: g.id, item: itemId, delegate: !!delegate, path: '/api/create/select',
      body: delegate ? { group: g.id, delegate: true } : { group: g.id, item: itemId },
      label: delegate ? '“这一组交给天机挑”' : '“就它了：' + itemLabel(g, itemId) + '”' });
  }

  function leaveNote(text, target) {
    const clean = text.trim();
    if (!clean) { T.toast('先写一句再存。', { life: 2500 }); return; }
    ui.ask = '';
    schedule({ kind: 'note', id: 'new', draft: clean, path: '/api/create/ask', body: { text: clean, target }, label: '留言准备存进留言箱',
      onUndo: () => { ui.ask = clean; } });
  }

  // 一组候选的状态：能不能点、选了哪个。
  function groupState(g, data) {
    const pend = pendingPick(g);
    const chosen = g.declined ? 'declined' : g.delegated ? 'delegate' : g.selected;
    const many = pend ? (pend.items || (pend.item ? [pend.item] : [])) : (g.selected_items && g.selected_items.length ? g.selected_items : (g.selected ? [g.selected] : []));
    return { pend, chosen, picked: pend ? (pend.delegate ? 'delegate' : (pend.items ? pend.items[0] : pend.item)) : chosen, many,
      canPick: can(data, 'select') && !chosen && !pend && !app.busy && !g.replaced_by };
  }

  function chosenBox(g, st, flow) {
    if (!st.chosen) return null;
    const say = '接着做《' + flow.title + '》';
    return h('div', { class: 'c-chosen pop', role: 'status' },
      h('span', {}, '你选的'), h('b', { text: st.chosen === 'declined' ? '这一组都不要' : st.chosen === 'delegate' ? '交给天机挑' : labels(g, st.many) }),
      h('span', {}, g.status === 'merged' ? mergedWords(g, st) : '往下要天机动笔。回到对话里说这句话，它就从这里接着做：'),
      h('div', { class: 'c-ask-row' }, h('b', { text: say }), copyButton(say, '复制这句话', 'btn-sec')));
  }

  function mergedWords(g, st) {
    const merged = g.merged_items || [];
    if (st.many.length > 1 && merged.length && merged.length < st.many.length) return '天机把其中 ' + merged.length + ' 项合进稿子了：' + labels(g, merged) + '。到“稿件”里看。';
    return '天机已经把' + (st.many.length > 1 ? '这几项' : '它') + '合进稿子了，到“稿件”里看。';
  }

  // 两套方法各出一半时，每个候选标明用的哪套
  const setChip = (g, item) => (item.set_name && g.method_sets.length ? h('span', { class: 'chip chip-set' + (g.method_sets[0].id === item.method_set ? '' : ' is-b'), text: item.set_name }) : null);
  function splitNote(g) {
    if (!g.method_sets.length) return null;
    const items = allItems(g).map((x) => x.item);
    const counts = g.method_sets.map((m) => m.name + ' ' + items.filter((i) => i.method_set === m.id).length + ' 个');
    return h('div', { class: 'row-meta', id: 'c-split' }, g.split_evenly.length ? h('span', { class: 'chip chip-kind' }, '两套各半') : null,
      h('span', { class: 'quiet' }, '这一组用了' + (g.method_sets.length > 1 ? '两套方法：' : '：') + counts.join('，') + '。每个候选上标着用的哪套。'));
  }

  function optionButton(st, id, parts) {
    const on = st.picked === id;
    return h('button', { type: 'button', class: 'c-opt' + (on ? ' is-on' : '') + (parts.extra ? ' is-extra' : ''), id: 'opt-' + id,
      'aria-pressed': on ? 'true' : 'false', disabled: !st.canPick, onclick: parts.pick },
      h('span', { class: 'c-opt-top' }, parts.n ? h('span', { class: 'c-opt-n' }, parts.n) : null, h('span', { text: parts.tag }),
        h('span', { class: 'c-opt-mark' }, on ? (st.pend ? '✓ 马上选定' : '✓ 选了') : (st.canPick ? '选这个' : ''))),
      parts.set || null,
      parts.title ? h('span', { class: 'c-opt-title', text: parts.title }) : null,
      parts.note ? h('span', { class: 'c-opt-note', text: parts.note }) : null);
  }

  function extraButtons(g, st) {
    const out = g.extras.map((e) => optionButton(st, e.id, { extra: true, tag: '不换', title: e.label, note: e.note, pick: () => pick(g, e.id) }));
    if (g.allow_delegate) out.push(optionButton(st, 'delegate', { extra: true, tag: '交给它', title: '你决定', note: '让天机替我定，只管这一次', pick: () => pick(g, null, true) }));
    return out.length ? h('div', { class: 'c-opts' }, out) : null;
  }

  // 十九法选题、几选一：整组摆开，点一个。
  function listGroup(g, st) {
    const [a, b] = [g.columns[0], g.columns[1]];
    const out = [extraButtons(g, st)];
    let category = null;
    let grid = null;
    for (const s of g.sections) {
      if (grid === null || s.category !== category) {
        category = s.category;
        grid = h('div', { class: 'c-opts' });
        if (category) out.push(h('div', { class: 'c-cat' }, category));
        out.push(grid);
      }
      for (const item of s.items) {
        grid.append(optionButton(st, item.id, { n: g.kind === 'topics' ? s.n : '', tag: g.kind === 'topics' ? s.name : item.name, set: setChip(g, item),
          title: a ? item.fields[a.key] : '', note: b ? item.fields[b.key] : '', pick: () => pick(g, item.id) }));
      }
    }
    return out.filter(Boolean);
  }

  // 三套方案：并排三张卡，点开看 15 场，选一整套。
  function setsGroup(g, st) {
    const sets = allItems(g).map((x) => x.item);
    const openId = sets.some((s) => s.id === ui.open[g.id]) ? ui.open[g.id] : (st.picked && st.picked !== 'delegate' ? st.picked : sets[0].id);
    const open = sets.find((s) => s.id === openId);
    return [
      h('div', { class: 'c-sets' }, sets.map((s, i) => {
        const on = st.picked === s.id;
        return h('div', { class: 'c-set' + (on ? ' is-on' : '') + (openId === s.id ? ' is-open' : ''), id: 'set-' + s.id },
          h('div', { class: 'c-set-top' }, h('span', { class: 'c-set-n' }, CN[i] || i + 1), h('span', { class: 'c-set-name', text: s.name })),
          s.lead.map((l) => h('div', { class: 'c-block' }, h('span', { class: 'c-item-k', text: l.label }), h('span', { text: l.text }))),
          h('div', { class: 'btn-row' },
            h('button', { type: 'button', class: 'btn btn-sm ' + (openId === s.id ? 'btn-dark' : 'btn-sec'), 'aria-pressed': openId === s.id ? 'true' : 'false',
              onclick: () => { ui.open[g.id] = s.id; T.render(); } }, openId === s.id ? '下面正在看这套' : '看这套的 ' + s.rows.length + ' 场'),
            st.canPick || on ? h('button', { type: 'button', class: 'btn btn-sm ' + (on ? 'btn-dark' : 'btn-pri'), disabled: !st.canPick,
              onclick: () => pick(g, s.id) }, on ? (st.pend ? '✓ 马上选定' : '✓ 选了这套') : '选这一套') : null));
      })),
      open.rows.length ? tableBlock({ title: '第' + (CN[sets.indexOf(open)] || '') + '套《' + open.name + '》的 ' + open.rows.length + ' 个场景',
        columns: g.row_columns.length ? g.row_columns : ['场景', '内容', '感受'], rows: open.rows, numbered: true }) : null,
    ].filter(Boolean);
  }

  // 开头、道具、情境这类“每法几个”的：一次只看一法，顺眼的留下，在留下的里面定。
  function keptIds(g, data) {
    if (can(data, 'keep')) return allItems(g).filter((x) => x.item.kept).map((x) => x.item.id);
    return [...(ui.kept[g.id] || [])];
  }

  function toggleKeep(g, data, item, keep) {
    const kept = keptIds(g, data);
    if (keep && kept.length >= MAX_KEPT) { T.toast('最多留 ' + MAX_KEPT + ' 个。先在下面拿掉一个，再留新的。', { life: 4000, bad: true }); return; }
    if (!can(data, 'keep')) {
      const set = ui.kept[g.id] || (ui.kept[g.id] = new Set());
      if (keep) set.add(item.id); else set.delete(item.id);
      T.render();
      return;
    }
    item.kept = keep;   // 先在页面上标好，再去记；没记成就改回来
    T.render();
    T.api('/api/create/keep', { group: g.id, item: item.id, keep }).catch((error) => {
      item.kept = !keep;
      T.render();
      T.toast('没记成：' + error.message, { bad: true, close: true });
    });
  }

  function pickerGroup(g, st, data, flow, askable) {
    const [a, b] = [g.columns[0], g.columns[1]];
    const kept = keptIds(g, data);
    const firstKept = g.sections.findIndex((s) => s.items.some((i) => kept.includes(i.id)));
    const at = Math.min(ui.method[g.id] === undefined ? Math.max(firstKept, 0) : ui.method[g.id], g.sections.length - 1);
    const seen = ui.seen[g.id] || (ui.seen[g.id] = new Set());
    seen.add(at);
    const s = g.sections[at];
    const go = (i) => { ui.method[g.id] = (i + g.sections.length) % g.sections.length; T.render(); };
    const one = g.sections.length === 1;   // 只有一组（比如两套方法各出几个混在一起）：不摆左边的目录和翻页
    const word = one ? '组' : g.kind === 'openings' ? '法' : '类';
    const rows = s.items.map((item) => {
      const isKept = kept.includes(item.id);
      const isPicked = st.picked === item.id;
      const tag = g.method_sets.length > 1 || (item.name && item.name !== s.name) ? h('span', { class: 'c-cand-tag' }, setChip(g, item), item.name ? h('span', { text: item.name }) : null) : null;
      return h('div', { class: 'c-cand' + (isPicked ? ' is-picked' : isKept ? ' is-kept' : ''), id: 'cand-' + item.id },
        h('p', { class: 'c-cand-a' }, tag, h('span', { text: a ? item.fields[a.key] : '' })),
        h('p', { class: 'c-cand-b', text: b ? item.fields[b.key] : '' }),
        h('div', { class: 'c-cand-act' }, isPicked ? h('span', { class: 'chip chip-ok' }, st.pend ? '✓ 马上选定' : '✓ 选了这个')
          : (st.chosen || g.replaced_by) ? null
          : h('button', { type: 'button', class: 'btn btn-sm ' + (isKept ? 'btn-dark' : 'btn-sec'), 'aria-pressed': isKept ? 'true' : 'false',
            onclick: () => toggleKeep(g, data, item, !isKept) }, isKept ? '✓ 已留下' : '留下')));
    });
    const tray = allItems(g).filter((x) => kept.includes(x.item.id)).map((x) => {
      const on = st.picked === x.item.id;
      return h('div', { class: 'c-kept pop' + (on ? ' is-picked' : ''), id: 'kept-' + x.item.id },
        h('span', { class: 'chip chip-kind' }, g.method_sets.length > 1 ? itemLabel(g, x.item.id) : '第 ' + x.s.n + ' ' + word + ' ' + x.s.name + ' · 第 ' + x.k + ' 案'),
        g.method_sets.length > 1 ? null : setChip(g, x.item),
        h('p', { class: 'c-kept-text', text: a ? x.item.fields[a.key] : '' }),
        b ? h('p', { class: 'quiet', text: b.label + '：' + x.item.fields[b.key] }) : null,
        h('div', { class: 'btn-row' },
          st.canPick || on ? h('button', { type: 'button', class: 'btn btn-sm ' + (on ? 'btn-dark' : 'btn-pri'), disabled: !st.canPick,
            onclick: () => pick(g, x.item.id) }, on ? (st.pend ? '✓ 马上选定' : '✓ 就它了') : '就用这个') : null,
          on || st.chosen || st.pend || g.replaced_by ? null : h('button', { type: 'button', class: 'btn btn-sec btn-sm', onclick: () => toggleKeep(g, data, x.item, false) }, '拿掉')));
    });
    return [
      h('div', { class: 'row-meta' },
        one ? null : h('span', { class: 'chip', id: 'c-seen' }, seen.size + ' / ' + g.sections.length + ' ' + word + '看过'),
        h('span', { class: 'chip chip-kind', id: 'c-kept-n' }, kept.length + ' / ' + MAX_KEPT + ' 个留下'),
        h('span', { class: 'quiet' }, (one ? '' : '一次只看一' + word + '，') + '顺眼的先留下，最后在留下的几个里定。这里不打分、不排名。')),
      h('div', { class: 'c-picker' },
        one ? null : h('div', { class: 'c-methods', role: 'group', 'aria-label': '全部' + g.sections.length + word }, g.sections.map((m, i) => {
          const n = m.items.filter((x) => kept.includes(x.id)).length;
          return h('button', { type: 'button', class: 'c-method' + (i === at ? ' is-on' : '') + (seen.has(i) ? ' is-seen' : ''), id: 'method-' + m.n,
            'aria-pressed': i === at ? 'true' : 'false', onclick: () => go(i) },
            h('span', { class: 'c-method-n' }, pad(m.n)), h('span', { class: 'c-method-name', text: m.name }),
            n ? h('span', { class: 'c-method-kept pop', 'aria-label': '留下 ' + n + ' 个' }, n) : null);
        })),
        h('div', { class: 'c-stage' },
          h('div', { class: 'c-stage-head' },
            h('div', { class: 'c-stage-name' }, h('span', { class: 'c-stage-n' }, pad(s.n)),
              h('div', {}, h('div', { class: 'c-stage-title', id: 'c-stage-title', text: s.name }),
                h('span', { class: 'quiet' }, (one ? '' : '第 ' + (at + 1) + ' / ' + g.sections.length + ' ' + word + ' · ') + '这一' + word + '的 ' + s.items.length + ' 个'))),
            one ? null : h('div', { class: 'btn-row' },
              h('button', { type: 'button', class: 'btn btn-sec btn-sm', id: 'c-prev', onclick: () => go(at - 1) }, '上一' + word),
              h('button', { type: 'button', class: 'btn btn-pri btn-sm', id: 'c-next', onclick: () => go(at + 1) }, '下一' + word))),
          h('div', { class: 'c-cand-head', 'aria-hidden': 'true' }, h('span', { text: a ? a.label : '' }), h('span', { text: b ? b.label : '' }), h('span', {})),
          rows,
          askable && !st.chosen ? h('div', { class: 'c-ask-row quiet' }, '这一' + word + '都不顺眼？',
            h('button', { type: 'button', class: 'btn btn-sec btn-sm', id: 'c-redo',
              onclick: () => leaveNote('第 ' + s.n + ' ' + word + '「' + s.name + '」再出 ' + s.items.length + ' 个', g.id) }, '这一' + word + '再出 ' + s.items.length + ' 个')) : null)),
      h('div', { class: 'c-block', id: 'c-tray' },
        h('div', { class: 'c-row-between' },
          h('div', { class: 'c-sec-head' }, h('span', { class: 'c-block-title' }, '留下来比一比'), h('span', { class: 'quiet' }, '并排看，定一个。')),
          g.allow_delegate && st.canPick ? h('button', { type: 'button', class: 'btn btn-sec btn-sm', id: 'c-delegate', onclick: () => pick(g, null, true) },
            kept.length ? '拿不定？让天机替我挑' : '不想挑？让天机替我挑') : null),
        tray.length ? h('div', { class: 'c-tray' }, tray)
          : h('p', { class: 'c-dashed' }, '还没留下。看到顺眼的，点右边的“留下”，它就会出现在这里。'),
        can(data, 'keep') ? null : h('p', { class: 'quiet', text: data.create.keep.note }),
        st.picked === 'delegate' ? h('p', { class: 'chip chip-ok' }, st.pend ? '✓ 马上交给天机挑' : '✓ 已交给天机挑') : null),
    ];
  }

  // 内容升华和别的可以多选的组：按原文位置一处一处列，勾好再一次选定。不能多选的组点一个就是选定。
  function placesGroup(g, st) {
    const multi = g.multiple;
    const checked = ui.checked[g.id] || (ui.checked[g.id] = []);
    const shown = st.chosen || st.pend ? st.many : checked;
    const full = multi && g.max_select && checked.length >= g.max_select;
    const toggle = (id) => {
      const at = checked.indexOf(id);
      if (at >= 0) checked.splice(at, 1);
      else if (full) { T.toast('这一组最多选 ' + g.max_select + ' 项。先去掉一项再勾。', { life: 3500, bad: true }); return; }
      else checked.push(id);
      T.render();
    };
    const merged = g.merged_items || [];
    const places = g.sections.map((s) => h('div', { class: 'c-place', id: 'place-' + s.n },
      h('div', { class: 'c-place-head' }, h('span', { class: 'c-opt-n' }, s.n), h('span', { class: 'c-block-title', text: s.name || '第 ' + s.n + ' 处' })),
      s.lead.map((l) => h('div', { class: 'c-anchor' }, h('span', { class: 'c-item-k', text: l.label || '原文' }), h('span', { class: 'c-anchor-text', text: '“' + l.text + '”' }))),
      h('div', { class: 'c-opts' }, s.items.map((item) => {
        const on = shown.includes(item.id);
        const done = st.chosen || st.pend;
        const mark = merged.includes(item.id) ? '✓ 已合进稿子' : on && done ? (st.pend ? '✓ 马上选定' : '✓ 选了') : multi ? (on ? '✓ 勾上了' : (st.canPick && !full ? '勾上' : '')) : (st.canPick ? '选这个' : '');
        return h('button', { type: 'button', class: 'c-opt c-check' + (on ? ' is-on' : ''), id: 'opt-' + item.id, role: multi ? 'checkbox' : null,
          'aria-checked': multi ? (on ? 'true' : 'false') : null, 'aria-pressed': multi ? null : (on ? 'true' : 'false'),
          disabled: !st.canPick || (multi && full && !on), onclick: () => (multi ? toggle(item.id) : pick(g, item.id)) },
          h('span', { class: 'c-opt-top' }, multi ? h('span', { class: 'c-box', 'aria-hidden': 'true' }, on ? '✓' : '') : null,
            h('span', { text: item.name || '补充' }), h('span', { class: 'c-opt-mark' }, mark)),
          setChip(g, item),
          h('span', { class: 'c-opt-title', text: g.columns[0] ? item.fields[g.columns[0].key] : '' }),
          g.columns[1] && item.fields[g.columns[1].key] ? h('span', { class: 'c-opt-note', text: item.fields[g.columns[1].key] }) : null);
      }))));
    const out = [h('div', { class: 'row-meta' },
      h('span', { class: 'chip chip-kind', id: 'c-check-n' }, multi ? (st.chosen ? '选了 ' + st.many.length + ' 项' : '勾了 ' + checked.length + (g.max_select ? ' / 最多 ' + g.max_select : '') + ' 项') : '选一个'),
      h('span', { class: 'quiet' }, multi ? '按原文顺序列出可以补的地方。想用哪几条就勾哪几条，只勾一条也行，勾好点下面的按钮。' : '按原文顺序列出可以补的地方，点一个就是选定。'))];
    out.push(...places);
    const alone = Object.assign({}, st, { canPick: st.canPick && !checked.length });
    const extras = g.extras.map((e) => optionButton(alone, e.id,
      { extra: true, tag: '单独选', title: e.label, note: e.note || (checked.length ? '这个只能单独选；要选它，先把上面的勾去掉' : ''), pick: () => pick(g, e.id) }));
    if (g.allow_delegate) extras.push(optionButton(alone, 'delegate', { extra: true, tag: '交给它', title: '你决定', note: '让天机替我定，只管这一次', pick: () => pick(g, null, true) }));
    if (extras.length) out.push(h('div', { class: 'c-opts' }, extras));
    if (multi && st.canPick) {
      const words = checked.length ? manyWords(g, checked) : '';
      out.push(h('div', { class: 'c-confirm', id: 'c-confirm' },
        h('button', { type: 'button', class: 'btn btn-pri', id: 'c-confirm-btn', disabled: !checked.length, onclick: () => pickMany(g, [...checked]) },
          checked.length ? '就要这 ' + checked.length + ' 项' : '先勾上想要的'),
        words ? h('span', { class: 'quiet' }, '点下去，记成你说的：', h('b', { id: 'c-confirm-words', text: '“' + words + '”' })) : null));
    }
    return out;
  }

  function groupBlock(block, data, flow, askable) {
    if (block.wait) return h('p', { class: 'wait', text: block.wait });
    if (block.error) return h('p', { class: 'wait', text: '这一组候选没读出来：' + block.error });
    const g = block.group;
    if (!g) return h('p', { class: 'c-dashed' }, '这一站有一组候选，点上面这一站的方块就能看。');
    const st = groupState(g, data);
    const body = g.kind === 'vlog_sets' ? setsGroup(g, st)
      : (g.multiple || g.kind === 'uplift') ? placesGroup(g, st)
      : (g.kind === 'topics' || g.kind === 'choice') ? listGroup(g, st) : pickerGroup(g, st, data, flow, askable);
    return h('div', { class: 'c-block', id: 'group-' + g.id },
      h('div', { class: 'c-sec-head' }, h('span', { class: 'c-block-title', text: g.title })),
      g.replaced_by ? h('p', { class: 'wait' }, '这一组已经被新的一组候选替代了，这里只留着看。') : null,
      g.kept_error ? h('p', { class: 'wait', text: g.kept_error }) : null,
      chosenBox(g, st, flow), can(data, 'select') ? null : T.waitNote(data.create.select), splitNote(g), body,
      g.note ? h('p', { class: 'quiet', text: g.note }) : null);
  }

  function tableBlock(block) {
    const widths = block.columns.map((_, i) => (block.rows.every((r) => r[i].length <= 4) ? '64px' : 'minmax(0, ' + (i === 0 && !block.numbered ? 1.4 : 1) + 'fr)'));
    if (block.numbered) widths[0] = '190px';
    const row = (cells, head, n) => {
      const el = h('div', { class: 'c-tr' + (head ? ' is-head' : ''), role: 'row' }, cells.map((c, i) => h('span', { role: head ? 'columnheader' : 'cell',
        text: (block.numbered && !head && i === 0 ? pad(n) + '  ' : '') + c })));
      el.style.setProperty('--cols', widths.join(' '));
      return el;
    };
    return h('div', { class: 'c-block' },
      block.title ? h('span', { class: 'c-block-title', text: block.title }) : null,
      h('div', { class: 'c-scroll' }, h('div', { class: 'c-table', role: 'table', 'aria-label': block.title || '表格' },
        row(block.columns, true), block.rows.map((r, i) => row(r, false, i + 1)))),
      block.note ? h('p', { class: 'quiet', text: block.note }) : null);
  }

  function blockNode(block, data, flow, askable) {
    if (block.type === 'items') {
      return h('div', { class: 'c-block' }, block.items.map((i) => h('div', { class: 'c-item' },
        i.label ? h('span', { class: 'c-item-k', text: i.label }) : null, h('span', { class: 'c-item-v', text: i.text }),
        i.warn ? h('span', { class: 'chip chip-warn', text: i.warn }) : null)));
    }
    if (block.type === 'table') return tableBlock(block);
    if (block.type === 'links') {
      return h('div', { class: 'c-block' }, block.title ? h('span', { class: 'c-block-title', text: block.title }) : null,
        h('div', { class: 'c-links' }, block.items.map((l, i) => h('div', { class: 'c-link' }, h('span', { class: 'c-link-n' }, pad(i + 1)),
          h('span', { class: 'c-link-text' }, l.url ? h('a', { href: l.url, target: '_blank', rel: 'noopener noreferrer', text: l.title }) : h('b', { text: l.title }),
            h('span', { class: 'quiet', text: [l.by, l.note].filter(Boolean).join(' · ') }))))),
        block.note ? h('p', { class: 'quiet', text: block.note }) : null);
    }
    return groupBlock(block, data, flow, askable);
  }

  function stationChip(s, flow) {
    const group = s.blocks.map((b) => b.group).find(Boolean);
    if (s.state === 'done') return { text: group && (group.selected || group.delegated) ? '选过了' : '做完了', tone: 'done' };
    if (s.state === 'current') return s.waiting ? { text: '等你拿主意', tone: 'pick' } : { text: '该天机接着做了', tone: 'wait' };
    if (flow.rhythm === 'once' && flow.has_rhythm) return { text: s.n === flow.total ? '只交完整终稿' : '不停', tone: 'view' };
    return { text: s.stop === 'pick' ? '到时等你选' : '还没到', tone: 'view' };
  }

  function stationPanel(data, s) {
    const chip = stationChip(s, data);
    const askable = data.notes !== null;
    const firstGroup = s.blocks.find((b) => b.type === 'group');
    const target = firstGroup ? firstGroup.group_id : data.id;
    const body = [];
    if (s.gives || s.you) {
      body.push(h('div', { class: 'c-hint' },
        s.gives ? h('div', {}, h('span', { class: 'c-hint-k' }, '这一' + data.unit + '交给你'), h('span', { text: s.gives })) : null,
        s.you ? h('div', {}, h('span', { class: 'c-hint-k' }, '你要做的'), h('span', { text: s.you })) : null));
    }
    if (!s.blocks.length) {
      body.push(h('p', { class: 'c-dashed' }, s.state === 'pending' ? '还没到这一' + data.unit + '。'
        : s.state === 'current' ? '天机还没把这一' + data.unit + '的成果存进来。回到对话里说“接着做《' + data.title + '》”。' : '这一' + data.unit + '没有留下可以看的成果。'));
    } else if (s.state === 'pending') {
      body.push(h('p', { class: 'demo-flag' }, '还没到这一' + data.unit + '，这里先把它到时候的样子放出来给你看。'));
    }
    body.push(s.blocks.map((b) => blockNode(b, data, data, askable)));
    if (askable) {
      body.push(h('div', { class: 'edit', id: 'c-ask-box' },
        h('label', { for: 'c-ask' }, '这一' + data.unit + '想让天机改什么、补什么，写一句'),
        h('input', { id: 'c-ask', class: 'field', type: 'text', maxlength: '500', value: ui.ask, placeholder: '比如：第 2 场的第二个镜头改成主观视角',
          oninput: (e) => { ui.ask = e.target.value; } }),
        h('div', { class: 'btn-row' }, h('button', { type: 'button', class: 'btn btn-sec btn-sm', id: 'c-ask-save', disabled: app.busy,
          onclick: () => leaveNote(ui.ask, target) }, '放进留言箱'))));
    }
    return h('section', { class: 'card', id: 'sec-station', 'aria-labelledby': 'h-station' },
      h('div', { class: 'card-head' }, h('h2', { id: 'h-station', text: '第 ' + s.n + ' ' + data.unit + ' · ' + s.name }),
        h('span', { class: 'chip ' + (chip.tone === 'pick' ? 'chip-warn' : chip.tone === 'done' ? 'chip-ok' : 'chip-kind') }, chip.text)),
      h('div', { class: 'card-body' }, body.flat(Infinity).filter(Boolean)));
  }

  function paintFlow(data) {
    document.body.classList.remove('night');
    top(data, '创作 · ' + data.module_name, h('a', { class: 'pill pill-link', href: '/create', id: 'c-back' }, '← 回创作首页'));
    const s = data.stations.find((x) => x.n === data.view);
    const say = '接着做《' + data.title + '》';
    const notes = data.notes === null ? [T.waitNote(data.features.inbox)] : [T.noteList(data.notes.items, '这条还没有留言。'), T.sayBox()];
    const ended = data.state !== 'active';
    const status = ended ? { text: data.state === 'done' ? '已经做完' : '放弃了', cls: 'chip-off' }
      : data.waiting ? { text: '等你拿主意', cls: 'chip-warn' } : { text: '该天机接着做了', cls: 'chip-ok' };
    $('c-view').replaceChildren(
      h('header', { class: 'c-flow-head' },
        h('div', { class: 'row-meta' }, h('span', { class: 'chip chip-kind' }, data.module_name),
          data.has_rhythm ? h('span', { class: 'chip' }, data.rhythm_label) : null,
          h('span', { class: 'chip ' + status.cls, id: 'c-flow-status' }, status.text),
          data.task_id ? h('a', { class: 'chip chip-kind', href: '/drafts#task=' + encodeURIComponent(data.task_id) }, '这条的稿子在“稿件”里') : null),
        h('h1', { id: 'c-flow-title', text: data.title }),
        h('p', { class: 'lede' }, (data.state === 'done' ? '这条已经做完，共 ' + data.total + ' ' + data.unit
          : (ended ? '这条停在第 ' : '走到第 ') + data.current + ' ' + data.unit + '，共 ' + data.total + ' ' + data.unit) + '。点下面的方块，随时回看每一' + data.unit + '交了什么。'),
        data.draft_note ? h('p', { class: 'quiet', text: data.draft_note }) : null),
      h('div', { class: 'c-rail', role: 'group', 'aria-label': '路线' }, data.stations.map((st) => stationButton(st, {
        on: st.n === data.view, cls: 's-' + st.state, state: { done: '做完了', current: '现在在这', pending: '还没到' }[st.state], chip: stationChip(st, data),
        pick: () => { location.hash = flowLink(data.id, st.n).split('#')[1]; } }))),
      h('div', { class: 'draft-layout' },
        h('div', { class: 'draft-main' }, s ? stationPanel(data, s) : h('p', { class: 'empty' }, '这条流程还没有任何一站。')),
        h('aside', { class: 'draft-side' },
          data.has_rhythm ? h('section', { class: 'card', 'aria-labelledby': 'h-rhythm' },
            h('div', { class: 'card-head' }, h('h2', { id: 'h-rhythm' }, '这条的节奏'), h('span', { class: 'chip chip-kind' }, data.rhythm_label)),
            h('div', { class: 'card-body' }, h('p', { class: 'quiet', text: data.rhythm_note }),
              data.notes !== null ? h('div', { class: 'btn-row' }, h('button', { type: 'button', class: 'btn btn-sec btn-sm', id: 'c-switch',
                onclick: () => leaveNote(data.rhythm === 'once' ? '后面改成一步步来，每一站给我看' : '后面改成一口气做到完整终稿，不用再问我', data.id) },
                data.rhythm === 'once' ? '留言：改成一步步来' : '留言：改成一口气做完')) : null)) : null,
          h('section', { class: 'card card-night', id: 'sec-notes', 'aria-labelledby': 'h-notes' },
            h('div', { class: 'card-head' }, h('h2', { id: 'h-notes' }, '这条的留言'),
              h('span', { class: 'count count-orange' }, data.notes ? data.notes.items.length : '')),
            h('div', { class: 'card-body' }, notes.flat().filter(Boolean),
              h('div', { class: 'say' }, h('span', { class: 'quiet' }, '想让天机从这里往下做，回到对话里说：'),
                h('div', { class: 'say-line' }, h('span', { class: 'say-words', text: say }), copyButton(say, '复制这句话', 'btn-pri'))))),
          h('p', { class: 'c-credit' }, '创作方法：' + data.credit))));
  }

  /* ================= 接起来 ================= */
  T.page.view = 'none';
  T.page.path = () => {
    const r = route();
    return r.flow ? '/api/create/flow?id=' + encodeURIComponent(r.flow) + (r.station ? '&station=' + encodeURIComponent(r.station) : '') : '/api/create';
  };
  T.page.paint = (data) => (data.stations ? paintFlow(data) : paintHome(data));
  T.page.idle = () => !ui.note && !ui.ask;

  function missing() {
    // 流程读不出来（比如引擎还没有这部分）：不留着上一页的内容装样子。
    T.page.data = null;
    document.body.classList.remove('night');
    $('c-view').replaceChildren(h('p', { class: 'empty' }, h('a', { href: '/create' }, '回创作首页')));
  }

  let last = route().flow;
  window.addEventListener('hashchange', async () => {
    if (app.pending) await T.flush();
    const now = route().flow;
    if (now !== last) { last = now; ui.ask = ''; window.scrollTo(0, 0); }
    const ok = await T.load(true);
    if (!ok && now) missing();
  });

  T.start().then((ok) => { if (!ok && route().flow) missing(); });
})();
