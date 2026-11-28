"""天机拦截桩：原包这个存档脚本（positioning_context.py）在天机里不用。

原包让它把定位、风格或创作成果另存成本地文件。天机里个人档案只有一份，统一由天机本体的
workbench.py 读写（context、flow、candidates、workflow 等命令），并且每一条都要本人授权。
这个文件故意只做一件事：运行就停下，提示改用天机的命令。原文件的哈希记在开发仓库的原包锁定文件里。
"""
import json
import sys

print(json.dumps(dict(ok=False, exit_code=4, error='天机不用原包的存档脚本 positioning_context.py：个人档案统一用天机本体的 workbench.py 读写（context、flow、candidates、workflow 等命令），不要另写 positioning/、style-memory/、创作成果/ 这些文件。没有天机工作区时只在对话里交付，不写文件。'), ensure_ascii=False))
sys.exit(4)
