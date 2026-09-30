"""本地单用户版本存储底层；随工作台分发，无网络与模型调用。"""
import argparse
import copy
import json
import os
import re
from pathlib import Path


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def validate(state):
    if state.get("schema_version") != "0.1":
        raise ValueError("不支持的资料格式")
    if not isinstance(state.get("learner_id"), str) or not state["learner_id"]:
        raise ValueError("缺少学员编号")
    if type(state.get("revision")) is not int or state["revision"] < 0:
        raise ValueError("版本号必须是非负整数")
    if type(state.get("synthetic")) is not bool:
        raise ValueError("必须标明是否为虚构演练资料")
    for collection in ("facts", "preferences", "references", "tasks"):
        rows = state.get(collection)
        if not isinstance(rows, list):
            raise ValueError(f"{collection} 必须为列表")
        ids = [x.get("id") for x in rows]
        if any(not isinstance(x, str) or not x for x in ids) or len(set(ids)) != len(ids):
            raise ValueError(f"{collection} 编号缺失或重复")
    for fact in state["facts"]:
        if fact.get("status") not in {"confirmed", "self_reported", "pending", "superseded"}:
            raise ValueError("个人事实状态不正确")
        if not fact.get("source"):
            raise ValueError("个人事实缺少来源")
    preferences = {x["id"]: x for x in state["preferences"]}
    for pref in preferences.values():
        if pref.get("status") not in {"active", "pending", "superseded", "disabled"}:
            raise ValueError("偏好状态不正确")
        if not all(pref.get(k) for k in ("platform", "purpose", "rule", "source", "date")):
            raise ValueError("偏好缺少范围、规则、日期或依据")
        if pref["status"] == "active" and pref.get("kind") != "explicit":
            raise ValueError("未经本人确认的推断不能成为有效偏好")
        if pref.get("replaces"):
            old = preferences.get(pref["replaces"])
            if not old or old["status"] != "superseded":
                raise ValueError("替代旧偏好时必须保留旧记录并停用其默认状态")
    for task in state["tasks"]:
        if not all(task.get(k) for k in ("content_id", "platform", "purpose", "versions")):
            raise ValueError("任务缺少内容编号、范围或稿件版本")
        versions = [x["id"] for x in task["versions"]]
        if len(set(versions)) != len(versions):
            raise ValueError("稿件版本编号重复")
        for k in ("selected_version", "published_version"):
            if task.get(k) is not None and task[k] not in versions:
                raise ValueError("采用或发布版本不存在")
    return state


def latest(folder):
    files = [p for p in Path(folder).glob("rev_*.json") if re.fullmatch(r"rev_\d{6}\.json", p.name)]
    if not files:
        return None
    return validate(read_json(max(files)))


def commit(folder, incoming, expected_revision):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    # 独占锁只防止本地并发写入；不用于身份认证。
    lock = folder / ".write.lock"
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    temp = folder / ".pending.json"
    try:
        current = latest(folder)
        actual = current["revision"] if current else -1
        if actual != expected_revision:
            raise ValueError(f"旧版本不能覆盖新资料：预期 {expected_revision}，实际 {actual}")
        state = copy.deepcopy(incoming)
        if current and (state["learner_id"], state["synthetic"]) != (current["learner_id"], current["synthetic"]):
            raise ValueError("不能混入其他学员或切换虚构资料标记")
        state["revision"] = actual + 1
        validate(state)
        destination = folder / f"rev_{state['revision']:06d}.json"
        if destination.exists():
            raise ValueError("目标版本已经存在")
        temp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temp, destination)
        reread = read_json(destination)
        if reread != state:
            raise OSError("保存后的回读不一致")
        return reread
    finally:
        os.close(fd)
        lock.unlink(missing_ok=True)


def context(state, platform, purpose, task_id=None):
    validate(state)
    prefs = [p for p in state["preferences"] if p["status"] == "active"
             and p["platform"] in (platform, "*") and p["purpose"] in (purpose, "*")]
    refs = {p.get("reference_id") for p in prefs}
    task = next((t for t in state["tasks"] if t["id"] == task_id), None)
    if task_id and task is None:
        raise ValueError("请求继续的任务不存在")
    if task and (task["platform"], task["purpose"]) != (platform, purpose):
        raise ValueError("原任务范围不同；跨平台请建立关联的新任务")
    return {
        "learner_id": state["learner_id"], "revision": state["revision"], "synthetic": state["synthetic"],
        "confirmed_facts": [f for f in state["facts"] if f["status"] == "confirmed"],
        "unconfirmed_facts": [f for f in state["facts"] if f["status"] in ("self_reported", "pending")],
        "active_preferences": prefs,
        "relevant_references": [
            {**r, "liked_features": [p["rule"] for p in prefs if p.get("reference_id") == r["id"]],
             "usage_note": "只应用本次列出的有效特点；原记录的其他喜好不自动继续沿用"}
            for r in state["references"] if r["id"] in refs
        ],
        "task": task,
    }


def read_method(package, method_id):
    package = Path(package).resolve()
    index = read_json(package / "方法索引.json")
    method = next((m for m in index["methods"] if m["id"] == method_id), None)
    if not method:
        raise ValueError("方法编号不存在")
    path = (package / method["file"]).resolve()
    if not path.is_relative_to(package):
        raise ValueError("方法路径越出资料包")
    body = path.read_text(encoding="utf-8-sig")
    sections = re.split(r"(?=^## )", body, flags=re.MULTILINE)
    section = next((s for s in sections if s.splitlines()[0] == "## " + method["heading"]), None)
    if not section:
        raise ValueError("原文没有索引中的章节，不能引用")
    return {**method, "body": section.strip()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    get = sub.add_parser("context")
    get.add_argument("store")
    get.add_argument("--platform", required=True)
    get.add_argument("--purpose", required=True)
    get.add_argument("--task")
    save = sub.add_parser("commit")
    save.add_argument("store")
    save.add_argument("input")
    save.add_argument("--expected", type=int, required=True)
    method = sub.add_parser("method")
    method.add_argument("package")
    method.add_argument("id")
    args = parser.parse_args()
    if args.action == "context":
        state = latest(args.store)
        if state is None:
            parser.error("没有已保存的资料")
        result = context(state, args.platform, args.purpose, args.task)
    elif args.action == "commit":
        state = commit(args.store, read_json(args.input), args.expected)
        result = {"saved_and_reread": True, "revision": state["revision"], "learner_id": state["learner_id"]}
    else:
        result = read_method(args.package, args.id)
    print(json.dumps(result, ensure_ascii=False, indent=2))
