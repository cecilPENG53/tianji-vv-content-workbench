"""VV 工作台本地助手。只使用 Python 标准库，不联网或调用模型。"""
import argparse
import copy
import hashlib
import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from record_store import commit as store_commit, context as record_context, latest, read_json, validate

SKILL = Path(__file__).resolve().parents[1]
VERSION = "0.1.2"


def write_json(path, value, exclusive=False):
    with Path(path).open("x" if exclusive else "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")


def child(root, relative):
    root = Path(root).resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError("文件路径超出所选目录")
    return path


def workspace_root(path):
    root = Path(path).expanduser().resolve()
    if root == SKILL or root.is_relative_to(SKILL):
        raise ValueError("个人资料必须放在技能安装目录之外")
    return root


def workspace(path):
    root = workspace_root(path)
    marker = child(root, ".vv-workbench.json")
    config = read_json(marker)
    if config.get("kind") != "vv-content-workbench":
        raise ValueError("该目录不是已初始化的 VV 工作台")
    state = latest(child(root, "records"))
    if state is None or state["learner_id"] != config["learner_id"]:
        raise ValueError("工作区标记与记录不一致")
    return root, config, state


def initialize(path, learner_id=None, imported=None):
    root = workspace_root(path)
    root.mkdir(parents=True, exist_ok=True)
    marker = child(root, ".vv-workbench.json")
    if marker.exists():
        if imported is not None:
            raise ValueError("导入只适用于空工作台，已有记录保持不变")
        _, config, state = workspace(root)
        if learner_id and learner_id != state["learner_id"]:
            raise ValueError("该工作台属于另一个学员编号")
        return {"initialized": False, "existing_preserved": True, "workspace": str(root),
                "learner_id": state["learner_id"], "revision": state["revision"]}
    for folder in ("records", "outputs", "inbox", "knowledge-local", "receipts"):
        target = child(root, folder)
        if folder == "records" and target.exists() and any(target.iterdir()):
            raise ValueError("记录目录已有内容但缺少工作区标记，停止初始化以保护已有资料")
        target.mkdir(exist_ok=True)
    state = copy.deepcopy(imported) if imported is not None else read_json(SKILL / "assets/blank-record.json")
    state["learner_id"] = learner_id or (state["learner_id"] if imported is not None else "learner-" + uuid.uuid4().hex[:12])
    validate_full(state, check_sources=imported is None)
    original_revision = state["revision"]
    saved = store_commit(child(root, "records"), state, -1)
    config = dict(kind="vv-content-workbench", format_version="0.1", package_version=VERSION,
                  learner_id=saved["learner_id"], knowledge_access={"mode": "local_snapshot", "checked_at": None,
                    "library_id": "VV-FEISHU", "onboarding_status": "not_checked", "onboarding_required": True,
                    "next_action": "按 references/connection-onboarding.md 主动帮助学员连接并验证主知识库"})
    if imported is not None:
        config["imported_from_revision"] = original_revision
    write_json(marker, config, exclusive=True)
    agents = child(root, "AGENTS.md")
    if not agents.exists():
        agents.write_text((SKILL / "assets/workspace-AGENTS.md").read_text(encoding="utf-8"), encoding="utf-8")
    return {"initialized": True, "workspace": str(root), "learner_id": saved["learner_id"], "revision": 0,
            "saved_and_reread": True, "knowledge_mode": "local_snapshot"}


def methods():
    return read_json(SKILL / "knowledge/index.json")["methods"]


def read_method(mid):
    row = next((m for m in methods() if m["id"] == mid), None)
    if row is None:
        raise ValueError("方法编号不存在")
    path = child(SKILL, row["file"])
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise ValueError("方法正文与索引版本不符，需要重新建立索引后再引用")
    sections = re.split(r"(?=^## )", data.decode("utf-8-sig"), flags=re.MULTILINE)
    body = next((s for s in sections if s.splitlines()[0] == "## " + row["heading"]), None)
    if body is None:
        raise ValueError("索引中的原文章节不存在")
    return {**row, "body": body.strip()}


def search(task, platform, query, limit):
    routes = read_json(SKILL / "knowledge/routes.json")
    if task not in routes:
        raise ValueError("未知任务代码，见 SKILL.md 的任务表")
    terms = re.findall(r"[a-zA-Z0-9]+|[\u4e00-\u9fff]{2,}", query.lower())
    cjk = re.findall(r"[\u4e00-\u9fff]+", query)
    terms += [part[i:i + 2] for part in cjk for i in range(len(part) - 1)]
    ranked = []
    for row in methods():
        if row["document_id"] not in routes[task]["documents"]:
            continue
        # 显式标为其他平台的文档不作为本平台默认；通用方法始终保留。
        if platform and row["platform"] not in ("*", platform):
            continue
        searchable = (row["heading"] + " " + " ".join(row["keywords"])).lower()
        score = (8 if task in row["tasks"] else 0) + sum(1 for t in set(terms) if t in searchable)
        if row["platform"] == platform:
            score += 3
        ranked.append((score, row))
    ranked.sort(key=lambda x: (-x[0], x[1]["id"]))
    remote = read_json(SKILL / "knowledge/remote-library.json")
    remote_plan = dict(library_id=remote["id"], name=remote["name"], url=remote["url"],
        connection_status="not_checked_by_this_command", catalog_status=remote["catalog_status"],
        collections=[c for c in remote["collections"] if task in c["tasks"]],
        known_documents=[d for d in remote["known_documents"] if task in d["tasks"]],
        next_step="由宿主获准的飞书连接器或浏览器读取相关正文；本结果只是查找计划，不能作为已读取来源。")
    return {"task": task, "platform": platform, "mode": "local_task_keyword_search",
            "remote_lookup_plan": remote_plan,
            "note": "候选排序不是适用性或效果证明；使用前读取正文", "workflow": routes[task]["workflow"],
            "candidates": [{**r, "match_score": s} for s, r in ranked[:limit]]}


def validate_full(state, previous=None, check_sources=True):
    validate(state)
    interview = state.get("interview", {})
    count = interview.get("asked_count", 0)
    if type(count) is not int or not 0 <= count <= 30:
        raise ValueError("首次采访累计题量须在0至30以内")
    fact_ids = {f["id"] for f in state["facts"]}
    preference_ids = {p["id"] for p in state["preferences"]}
    reference_ids = {r["id"] for r in state["references"]}
    historic = {(t["id"], v["id"]) for t in (previous or {}).get("tasks", []) for v in t["versions"]}
    for pref in state["preferences"]:
        if pref.get("reference_id") and pref["reference_id"] not in reference_ids:
            raise ValueError("偏好引用了不存在的参考作品")
    for task in state["tasks"]:
        if not set(task.get("fact_ids", [])).issubset(fact_ids):
            raise ValueError("任务引用了不存在的个人事实")
        for version in task["versions"]:
            if not set(version.get("preference_ids", [])).issubset(preference_ids):
                raise ValueError("稿件引用了不存在的偏好")
            titles = version.get("title_candidates", [])
            ids = [t["id"] for t in titles]
            if len(ids) != len(set(ids)):
                raise ValueError("候选标题编号重复")
            if version.get("selected_title_id") and version["selected_title_id"] not in ids:
                raise ValueError("采用的标题不存在")
            for source in version.get("source_methods", []):
                if not check_sources or (task["id"], version["id"]) in historic:
                    continue
                if source.get("url"):
                    if not source["url"].startswith("https://") or not source.get("used_for"):
                        raise ValueError("外部方法来源缺少HTTPS链接或本次用法")
                else:
                    actual = read_method(source["id"])
                    for key in ("file", "heading", "version"):
                        if source.get(key) != actual[key]:
                            raise ValueError("稿件中的方法出处与当前原文不一致")
    return state


def preserve_history(old, new):
    for key in ("facts", "preferences", "references", "tasks"):
        if not {x["id"] for x in old[key]}.issubset({x["id"] for x in new[key]}):
            raise ValueError("候选记录遗漏旧数据；请基于完整最新版本合并")
    previous_tasks = {t["id"]: t for t in old["tasks"]}
    for task in new["tasks"]:
        previous = previous_tasks.get(task["id"])
        if not previous:
            continue
        if any(task.get(k) != previous.get(k) for k in ("content_id", "platform", "purpose")):
            raise ValueError("任务身份或范围变化请创建关联的新任务")
        versions = {v["id"]: v for v in task["versions"]}
        for earlier in previous["versions"]:
            current = versions.get(earlier["id"])
            if current is None:
                raise ValueError("候选记录遗漏旧稿件")
            for field in ("text", "title_candidates", "source_methods", "preference_ids", "task_override"):
                if current.get(field) != earlier.get(field):
                    raise ValueError("修改内容请追加稿件版本，旧稿件不可覆盖")


def save(path, incoming, expected):
    root, _, old = workspace(path)
    validate_full(incoming, previous=old)
    preserve_history(old, incoming)
    state = copy.deepcopy(incoming)
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    saved = store_commit(child(root, "records"), state, expected)
    return {"saved_and_reread": True, "learner_id": saved["learner_id"], "revision": saved["revision"],
            "file": str(child(root, f"records/rev_{saved['revision']:06d}.json"))}


def doctor(path):
    root, config, state = workspace(path)
    failures = []
    for m in methods():
        try:
            read_method(m["id"])
        except (ValueError, OSError) as exc:
            failures.append({"id": m["id"], "error": str(exc)})
    result = dict(package_version=VERSION, workspace=str(root), learner_id=state["learner_id"], revision=state["revision"],
                  method_count=len(methods()), method_failures=failures, remote_access_tested=False,
                  remote_onboarding_required=config.get("knowledge_access", {}).get("onboarding_status") != "connected",
                  remote_onboarding_instruction="references/connection-onboarding.md；本命令只做本地检查，不能代替连接引导",
                  knowledge_mode=config.get("knowledge_access", {}).get("mode", "local_snapshot"))
    receipt = child(root, "receipts/doctor-" + uuid.uuid4().hex[:12] + ".json")
    write_json(receipt, result, exclusive=True)
    if read_json(receipt) != result:
        raise OSError("回执回读失败")
    return {**result, "write_readback": True, "receipt": str(receipt), "ok": not failures}


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("init", "status", "context", "commit", "doctor", "import-state"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--workspace", required=True)
        if name == "init":
            cmd.add_argument("--learner-id")
        if name in ("commit", "import-state"):
            cmd.add_argument("--input", required=True)
        if name == "commit":
            cmd.add_argument("--expected", required=True, type=int)
        if name == "context":
            cmd.add_argument("--platform", required=True)
            cmd.add_argument("--purpose", required=True)
            cmd.add_argument("--task")
    cmd = sub.add_parser("search")
    cmd.add_argument("--task", required=True)
    cmd.add_argument("--platform", default="")
    cmd.add_argument("--query", default="")
    cmd.add_argument("--limit", type=int, default=5)
    cmd = sub.add_parser("read-method")
    cmd.add_argument("id")
    args = parser.parse_args()
    if args.action == "init":
        result = initialize(args.workspace, args.learner_id)
    elif args.action == "import-state":
        result = initialize(args.workspace, imported=read_json(args.input))
    elif args.action == "search":
        if not 1 <= args.limit <= 30:
            raise ValueError("limit 必须为1至30")
        result = search(args.task, args.platform, args.query, args.limit)
    elif args.action == "read-method":
        result = read_method(args.id)
    elif args.action == "doctor":
        result = doctor(args.workspace)
    elif args.action == "commit":
        result = save(args.workspace, read_json(args.input), args.expected)
    elif args.action == "context":
        _, _, state = workspace(args.workspace)
        result = record_context(state, args.platform, args.purpose, args.task)
    else:
        root, config, state = workspace(args.workspace)
        result = {"workspace": str(root), "config": config, "state": state}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        cli()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        sys.exit(1)
