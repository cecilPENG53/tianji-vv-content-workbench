"""开发用：用本机的 Chrome 或 Edge 把“创作”页真点一遍，逐块存截图（桌面和手机两种宽度）。

浏览器那一层用 shoot.py 的。两种跑法：
    --set demo  对着带 --demo 启动的工作台：示例流程、48 个开头、Vlog 四步都点一遍
    --set real  对着不带 --demo 的工作台：引擎还没有的部分如实显示“等引擎更新”，发起一件事真的存进留言箱
用法：
    python -B -X utf8 tianji-workbench/tools/shoot_create.py --url http://127.0.0.1:8771/ --out reports/某目录 --set demo
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from shoot import CHECKS, SETTLED, VIEWPORTS, Browser, button  # noqa: E402

TEXT = '(document.querySelector(%s) || {}).textContent'
HOME = ['sec-flows', 'sec-intent', 'sec-routes', 'sec-all', 'sec-start', 'sec-base']
FLOW_READY = 'document.querySelector("#c-flow-title") && document.querySelector("#page-foot").children.length > 0'


def text(b: Browser, selector: str):
    return b.js(TEXT % json.dumps(selector))


def both(b: Browser, url: str, out: Path, name: str, result: dict, parts: list) -> None:
    """桌面和手机各开一次：检查排版，存整页和分块截图。"""
    for view in VIEWPORTS:
        b.viewport(view)
        b.open(url)
        result[name + '_' + view] = b.js(CHECKS)
        b.shot(out / ('%s-%s-0-full.png' % (name, view)), full=True)
        for number, part in enumerate(parts, 1):
            b.shot(out / ('%s-%s-%d-%s.png' % (name, view, number, part.replace('sec-', ''))), '#' + part)
    b.viewport('desktop')


def settle(b: Browser) -> str:
    b.wait(SETTLED, 25)
    return b.js('document.querySelector(".toast-text").textContent')


def station(b: Browser, n: int) -> None:
    b.click('[...document.querySelectorAll(".c-rail .c-st")][%d]' % (n - 1))
    b.wait('document.querySelector("#h-station") && document.querySelector("#h-station").textContent.startsWith("第 %d ")' % n)
    time.sleep(0.4)


def run_home(b: Browser, url: str, out: Path, result: dict, demo: bool) -> None:
    both(b, url + 'create', out, 'create-home', result, HOME)
    b.open(url + 'create')
    result['modules'] = b.js('document.querySelectorAll(".c-mod").length')
    result['nav'] = b.js('[...document.querySelectorAll(".nav-link")].map((a) => a.textContent.trim() + (a.classList.contains("is-current") ? "*" : ""))')
    result['flows_card'] = b.js('document.querySelector("#sec-flows .wait, #sec-flows .demo-flag, #sec-flows .empty, #sec-flows .c-flow-title").textContent')

    # 一句话找本事
    b.click('[...document.querySelectorAll(".c-intent")].find((x) => x.textContent.includes("开头不抓人"))')
    result['intent_answer'] = text(b, '#c-answer')
    result['intent_lights'] = b.js('[...document.querySelectorAll(".c-mod.is-hot, .c-mod.is-on")].map((x) => x.querySelector(".c-mod-name").textContent)')
    b.shot(out / 'create-home-click-1-intent.png')
    b.shot(out / 'create-home-click-2-intent-lights-module.png', '#sec-all')

    # 换节奏，看停点怎么变
    result['chips_step'] = b.js('[...document.querySelectorAll("#route-ip .c-st-chip")].map((x) => x.textContent)')
    b.click('document.querySelector("#rhythm-once")')
    result['chips_once'] = b.js('[...document.querySelectorAll("#route-ip .c-st-chip")].map((x) => x.textContent)')
    result['rhythm_note'] = text(b, '#c-rhythm-note')
    b.click('[...document.querySelectorAll("#route-ip .c-st")][4]')
    result['station_detail_once'] = b.js('[...document.querySelectorAll("#route-ip .c-detail span")].map((x) => x.textContent)')
    b.shot(out / 'create-home-click-3-rhythm-once.png', '#sec-routes')
    b.click('document.querySelector("#rhythm-step")')
    result['station_detail_step'] = b.js('[...document.querySelectorAll("#route-ip .c-detail span")].map((x) => x.textContent)')
    b.shot(out / 'create-home-click-4-rhythm-step-station-5.png', '#route-ip')

    # 点一样本事，补一句，存进留言箱（这一步真的写进这个合成工作区的留言箱）
    b.click('document.querySelector("#mod-prop")')
    result['start_title'] = text(b, '#h-start')
    b.type('document.querySelector("#c-note")', '我一个人在店里拍，尽量用现成的东西')
    result['sentence'] = text(b, '#c-sentence')
    b.shot(out / 'create-home-click-5-start-panel.png', '#sec-start')
    before = b.js('document.querySelectorAll("#sec-start .note").length')
    b.click(button('#sec-start', '存进留言箱'))
    b.shot(out / 'create-home-click-6-save-pending-undo.png')
    result['save_toast'] = settle(b)
    result['notes_before_after'] = [before, b.js('document.querySelectorAll("#sec-start .note").length')]
    result['note_saved'] = b.js('[...document.querySelectorAll("#sec-start .note-text")].map((x) => x.textContent)')
    b.shot(out / 'create-home-click-7-saved.png', '#sec-start')
    b.hover('document.querySelector("#mod-vlog")')
    b.shot(out / 'create-home-hover-tile.png')


def run_demo(b: Browser, url: str, out: Path) -> dict:
    result = {}
    run_home(b, url, out, result, True)
    ip = url + 'create#flow=FLOW-demo-ip'

    # ---- 主线进行中 + 48 个开头 ----
    both(b, ip, out, 'create-flow-ip', result, ['sec-station', 'sec-notes'])
    b.open(ip)
    b.wait(FLOW_READY)
    result['flow_title'] = text(b, '#c-flow-title')
    result['flow_chips'] = b.js('[...document.querySelectorAll(".c-rail .c-st-chip")].map((x) => x.textContent)')
    result['openings'] = b.js('[document.querySelectorAll(".c-method").length, document.querySelectorAll(".c-cand").length]')
    result['kept_start'] = text(b, '#c-kept-n')
    b.click('document.querySelector("#method-3")')
    result['method_3'] = text(b, '#c-stage-title')
    b.click('document.querySelector(".c-cand .btn")')
    result['kept_after_keep'] = text(b, '#c-kept-n')
    b.shot(out / 'create-openings-click-1-method-3-kept.png', '#sec-station')
    b.click('document.querySelector("#c-next")')
    result['method_next'] = text(b, '#c-stage-title')
    b.click('document.querySelector("#c-redo")')
    result['redo_toast'] = settle(b)
    result['redo_note'] = b.js('[...document.querySelectorAll("#sec-notes .note-text")].map((x) => x.textContent)')
    b.shot(out / 'create-openings-click-2-ask-redo-note.png', '#sec-notes')
    use = '[...document.querySelectorAll("#c-tray .c-kept")][0].querySelector(".btn-pri")'
    b.click(use)
    b.shot(out / 'create-openings-click-3-pick-pending-undo.png')
    b.click('document.querySelector("#undo")')
    result['pick_undo_toast'] = b.js('document.querySelector(".toast-text").textContent')
    result['chosen_after_undo'] = b.js('!!document.querySelector(".c-chosen")')
    b.click(use)
    result['pick_toast'] = settle(b)
    b.wait('document.querySelector(".c-chosen")')
    result['chosen'] = b.js('document.querySelector(".c-chosen b").textContent')
    result['flow_chips_after_pick'] = b.js('[...document.querySelectorAll(".c-rail .c-st-chip")].map((x) => x.textContent)')
    b.shot(out / 'create-openings-click-4-picked.png', '#sec-station')
    station(b, 5)
    result['topics'] = b.js('[document.querySelectorAll(".c-opt").length, (document.querySelector(".c-opt.is-on .c-opt-title") || {}).textContent]')
    b.shot(out / 'create-flow-ip-station-5-topics.png', '#sec-station')
    station(b, 1)
    result['station_1'] = b.js('[...document.querySelectorAll(".c-item-k")].map((x) => x.textContent)')
    b.shot(out / 'create-flow-ip-station-1-items.png', '#sec-station')
    b.viewport('mobile')
    b.open(ip)
    b.wait(FLOW_READY)
    b.shot(out / 'create-openings-mobile-after-pick.png', '#sec-station')
    b.viewport('desktop')

    # ---- 引流获客：三选一 ----
    mk = url + 'create#flow=FLOW-demo-mk'
    b.open(mk)
    b.wait(FLOW_READY)
    b.shot(out / 'create-flow-mk-desktop-0-full.png', full=True)
    b.click('[...document.querySelectorAll(".c-opt")].find((x) => x.textContent.includes("主推荐"))')
    result['mk_toast'] = settle(b)
    b.wait('document.querySelector(".c-chosen")')
    result['mk_chosen'] = b.js('document.querySelector(".c-chosen b").textContent')
    b.shot(out / 'create-flow-mk-click-picked.png', '#sec-station')

    # ---- Vlog 四步 ----
    vl = url + 'create#flow=FLOW-demo-vlog'
    both(b, vl, out, 'create-vlog', result, ['sec-station'])
    b.open(vl)
    b.wait(FLOW_READY)
    result['vlog_sets'] = b.js('[...document.querySelectorAll(".c-set-name")].map((x) => x.textContent)')
    b.click('[...document.querySelectorAll(".c-set")][1].querySelector(".btn-sec")')
    result['vlog_open_2'] = b.js('[...document.querySelectorAll("#sec-station .c-block-title")].map((x) => x.textContent)')
    result['vlog_rows'] = b.js('document.querySelectorAll("#sec-station .c-tr:not(.is-head)").length')
    b.shot(out / 'create-vlog-click-1-open-set-2.png', '#sec-station')
    b.click('[...document.querySelectorAll(".c-set")][1].querySelector(".btn-pri")')
    result['vlog_pick_toast'] = settle(b)
    b.wait('document.querySelector(".c-chosen")')
    result['vlog_chosen'] = b.js('document.querySelector(".c-chosen b").textContent')
    b.shot(out / 'create-vlog-click-2-picked.png', '#sec-station')
    station(b, 3)
    result['vlog_tables'] = b.js('[document.querySelectorAll("#sec-station .c-table").length, document.querySelectorAll("#sec-station .c-link").length]')
    b.type('document.querySelector("#c-ask")', '第 2 场的第二个镜头改成主观视角')
    b.click('document.querySelector("#c-ask-save")')
    result['vlog_ask_toast'] = settle(b)
    result['vlog_notes'] = b.js('[...document.querySelectorAll("#sec-notes .note-text")].map((x) => x.textContent)')
    b.shot(out / 'create-vlog-station-3-storyboard-music.png', '#sec-station')
    b.shot(out / 'create-vlog-station-3-note.png', '#sec-notes')
    station(b, 4)
    b.click('[...document.querySelectorAll(".c-opt")][1]')
    result['vlog_ratio_toast'] = settle(b)
    b.wait('document.querySelector(".c-chosen")')
    result['vlog_ratio'] = b.js('document.querySelector(".c-chosen b").textContent')
    b.shot(out / 'create-vlog-station-4-ratio.png', '#sec-station')
    b.viewport('mobile')
    b.open(vl + '&station=3')
    b.wait(FLOW_READY)
    result['vlog_mobile_station_3'] = b.js(CHECKS)
    b.shot(out / 'create-vlog-mobile-station-3.png', '#sec-station')
    b.viewport('desktop')

    # 回首页：做到一半的三条，状态跟着变了
    b.open(url + 'create')
    result['flows_after'] = b.js('[...document.querySelectorAll("#sec-flows .c-flow")].map((x) => x.querySelector(".c-flow-title").textContent + "｜" + [...x.querySelectorAll(".chip")].map((c) => c.textContent).join("｜"))')
    b.shot(out / 'create-home-flows-after.png', '#sec-flows')
    return result


def run_real(b: Browser, url: str, out: Path) -> dict:
    """真引擎：方法目录、流程进度、候选都是真的。工作区里要先有流程和一组候选（见验证说明里的准备步骤）。会真的写这个工作区。"""
    result = {}
    run_home(b, url, out, result, False)
    b.open(url + 'create')
    result['catalog_flag'] = b.js('[...document.querySelectorAll(".crumbs .pill")].map((x) => x.textContent)')
    result['flows'] = b.js('[...document.querySelectorAll("#sec-flows .c-flow")].map((x) => x.querySelector(".c-flow-title").textContent + "｜" + [...x.querySelectorAll(".chip")].map((c) => c.textContent).join("｜"))')
    b.shot(out / 'create-home-flows-real.png', '#sec-flows')
    b.click('[...document.querySelectorAll("#sec-flows .c-flow")].find((x) => x.textContent.includes("第一次涨价")).querySelector("a")')
    b.wait(FLOW_READY)
    time.sleep(0.6)
    result['flow_title'] = text(b, '#c-flow-title')
    result['flow_status'] = text(b, '#c-flow-status')
    result['flow_view'] = text(b, '#h-station')
    result['flow_chips'] = b.js('[...document.querySelectorAll(".c-rail .c-st-chip")].map((x) => x.textContent)')
    result['openings'] = b.js('[document.querySelectorAll(".c-method").length, document.querySelectorAll(".c-cand").length]')
    for view in VIEWPORTS:
        b.viewport(view)
        b.open(b.js('location.href'))
        b.wait(FLOW_READY)
        result['flow_' + view] = b.js(CHECKS)
        b.shot(out / ('create-flow-real-%s-0-full.png' % view), full=True)
    b.viewport('desktop')
    b.open(b.js('location.href'))
    b.wait(FLOW_READY)
    # 48 个真候选：换到第 8 法，留下一个（经引擎记下），在留下的里面定一个（经引擎写入）
    b.click('document.querySelector("#method-8")')
    b.click('document.querySelector(".c-cand .btn")')
    b.wait('document.querySelector("#c-kept-n").textContent.startsWith("1 ")')
    result['kept'] = text(b, '#c-kept-n')
    b.shot(out / 'create-flow-real-openings-kept.png', '#sec-station')
    b.click('[...document.querySelectorAll("#c-tray .c-kept")][0].querySelector(".btn-pri")')
    b.shot(out / 'create-flow-real-openings-pick-pending-undo.png')
    result['pick_toast'] = settle(b)
    b.wait('document.querySelector(".c-chosen")')
    result['chosen'] = b.js('document.querySelector(".c-chosen b").textContent')
    result['flow_status_after_pick'] = text(b, '#c-flow-status')
    b.shot(out / 'create-flow-real-openings-picked.png', '#sec-station')
    station(b, 2)
    result['station_2_items'] = b.js('[...document.querySelectorAll("#sec-station .c-item-k")].map((x) => x.textContent)')
    station(b, 1)
    result['station_1_warn'] = b.js('[...document.querySelectorAll("#sec-station .chip-warn")].map((x) => x.textContent)')
    b.shot(out / 'create-flow-real-station-1.png', '#sec-station')
    b.type('document.querySelector("#c-ask")', '第 1 站把原话再补全一点')
    b.click('document.querySelector("#c-ask-save")')
    result['ask_toast'] = settle(b)
    result['ask_notes'] = b.js('[...document.querySelectorAll("#sec-notes .note-text")].map((x) => x.textContent)')
    b.shot(out / 'create-flow-real-ask-note.png', '#sec-notes')
    station(b, 4)
    result['station_4'] = text(b, '#sec-station .c-dashed')
    b.open(url + 'create')
    b.click('[...document.querySelectorAll("#sec-flows .c-flow")].find((x) => x.textContent.includes("闭店日")).querySelector("a")')
    b.wait(FLOW_READY)
    time.sleep(0.6)
    result['vlog_empty'] = text(b, '#sec-station .c-dashed')
    b.shot(out / 'create-flow-real-vlog-empty.png', '#sec-station')
    # 不存在的流程：页面如实说读不出来，给一个回首页的链接（浏览器会记一条 404，是预期内的）
    b.call('Page.navigate', url=url + 'create#flow=FLOW-none')
    b.wait('!document.querySelector("#load-error").hidden')
    result['flow_error'] = text(b, '#load-error')
    result['flow_back_link'] = b.js('!!document.querySelector("#c-view a[href=\\"/create\\"]")')
    b.shot(out / 'create-flow-not-found.png')
    result['expected_console'] = [e for e in b.errors if '404' in e]
    b.errors[:] = [e for e in b.errors if '404' not in e]
    return result


def run_pages(b: Browser, url: str, out: Path) -> dict:
    """六页各打开一次：桌面和手机，检查排版、导航，存整页截图。"""
    result = {}
    for path, name in (('', 'home'), ('create', 'create'), ('drafts', 'drafts'), ('saves', 'saves'), ('profile', 'profile'), ('platforms', 'platforms')):
        for view in VIEWPORTS:
            b.viewport(view)
            b.open(url + path)
            checks = b.js(CHECKS)
            checks['nav'] = b.js('[...document.querySelectorAll(".nav-link")].map((a) => a.textContent.trim() + (a.classList.contains("is-current") ? "*" : ""))')
            checks['nav_reaches_bottom'] = b.js('''(() => { if (innerWidth < 960) return null;
              const y = document.documentElement.scrollHeight - 4; scrollTo(0, y);
              const el = document.elementFromPoint(100, innerHeight - 4); const bg = getComputedStyle(el).backgroundColor + getComputedStyle(document.querySelector(".shell")).backgroundImage;
              scrollTo(0, 0); return document.documentElement.scrollHeight > innerHeight ? bg : "页面不够长"; })()''')
            result['%s_%s' % (name, view)] = checks
            b.shot(out / ('page-%s-%s.png' % (name, view)), full=True)
    b.viewport('desktop')
    return result


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--url', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--set', choices=['demo', 'real', 'pages'], default='demo')
    p.add_argument('--browser')
    a = p.parse_args()
    out = Path(a.out)
    b = Browser(a.browser)
    try:
        report = dict(set=a.set, result=dict(demo=run_demo, real=run_real, pages=run_pages)[a.set](b, a.url, out), page_errors=b.errors)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        (out / ('create-%s-checks.json' % a.set)).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    finally:
        b.close()
    return 1 if b.errors else 0


if __name__ == '__main__':
    sys.exit(main())
