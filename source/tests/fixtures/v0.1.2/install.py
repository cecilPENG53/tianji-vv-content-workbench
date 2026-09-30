"""便携安装器：安装到本人 Codex 技能目录，并初始化独立工作区。Python 3.10+。"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

NAME = "vv-content-workbench"
SOURCE = Path(__file__).resolve().parent / "codex" / NAME / "skills" / NAME

def install(profile, workspace):
    profile = Path(profile).expanduser().resolve()
    workspace = Path(workspace).expanduser().resolve()
    target = profile / ".agents" / "skills" / NAME
    manifest = json.loads((SOURCE / "package-manifest.json").read_text(encoding="utf-8"))
    if manifest["name"] != NAME:
        raise ValueError("安装包名称不匹配")
    if workspace == target or workspace.is_relative_to(target):
        raise ValueError("个人工作区不能放在技能安装目录")
    for item in manifest["files"]:
        path = (SOURCE / item["path"]).resolve()
        if not path.is_relative_to(SOURCE.resolve()):
            raise ValueError("非法安装包路径")
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("文件校验失败：" + item["path"])
        if target.exists():
            old = (target / item["path"]).resolve()
            if not old.is_relative_to(target.resolve()) or not old.is_file() or hashlib.sha256(old.read_bytes()).hexdigest() != item["sha256"]:
                raise ValueError("已有不同版本或本地修改，停止覆盖。个人资料保留不动。")
    # 先初始化个人目录：已有记录由工具保护，失败时不修改现有技能。
    result = subprocess.run([sys.executable, "-X", "utf8", str(SOURCE / "scripts/workbench.py"), "init", "--workspace", str(workspace)],
                            capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise ValueError(result.stdout or result.stderr)
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(SOURCE, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return dict(installed=True, skill_path=str(target), workspace=str(workspace),
                initialization=json.loads(result.stdout), next="在 Codex 打开该工作区，新任务调用 $vv-content-workbench")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile-root", default=str(Path.home()))
    p.add_argument("--workspace")
    a = p.parse_args()
    location = a.workspace or str(Path(a.profile_root) / "Documents" / "VV-Content-Workbench")
    try:
        print(json.dumps(install(a.profile_root, location), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as e:
        print(json.dumps(dict(installed=False, error=str(e)), ensure_ascii=False))
        sys.exit(1)

if __name__ == "__main__":
    main()
