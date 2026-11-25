# R-027 第一批命令行走查（合成工作区）

执行时间 2026-11-25T07:31:43.508380+00:00 至 2026-11-25T07:32:05.148734+00:00；引擎代码为仓库 `source/` 工作区当前内容（基于提交 `ce19551`，含本批未提交或刚提交的改动；未打包、未安装）；Python 3.12.14，Windows-11-10.0.26300-SP0。

本文件由走查脚本 `scratch/r027-batch1-walkthrough/walk.py` 生成：每一步都是真实执行的 `workbench.py` 命令，命令行参数和输出原样记录，没有手工改写。工作区是 `init --synthetic` 新建的合成数据，留在 `scratch/r027-batch1-walkthrough/ws`（不进 git），没有读写真实的个人工作区。写入命令的 `--expected-revision` 取的是执行前 `status` 读到的 revision（那次 `status` 不记录）。

人物、材料、候选和稿子都是走查自拟的占位文字，不是任何方法的正文，也没有搬原材料的示例。走查环境没有联网核验能力：Vlog 的参考音乐没有列曲目，按方法如实写明未核验。

命令里的变量：
```bash
PY="C:\Users\Cecil Peng\AppData\Roaming\uv\python\cpython-3.12.14-windows-x86_64-none\python.exe"
WB="C:\Users\Cecil Peng\Documents\ChatGPT\天机\source\codex\vv-content-workbench\skills\vv-content-workbench\scripts\workbench.py"
W="C:\Users\Cecil Peng\Documents\ChatGPT\天机\scratch\r027-batch1-walkthrough\ws"   # 本次 init --synthetic 新建的合成工作区
IN="C:\Users\Cecil Peng\Documents\ChatGPT\天机\scratch\r027-batch1-walkthrough\inputs"   # 各步的输入 JSON
```

## 一、合成工作区

### 1. 新建合成工作区

```bash
"$PY" -B -X utf8 "$WB" init --synthetic --workspace "$W"
```

退出码 0，stdout：
```json
{
  "initialized": true,
  "learner_id": "learner-9c443d09c0ae4695",
  "revision": 0,
  "saved_and_reread": true,
  "instructions_written": [
    "AGENTS.md",
    "CLAUDE.md"
  ]
}
```

## 二、道具设计

### 2.1 context 取方法卡

带 `--task-type prop_design`，方法卡来自 M07，第一张是总览。

```bash
"$PY" -B -X utf8 "$WB" context --platform douyin --purpose trust --task-type prop_design --workspace "$W"
```

退出码 0，stdout：
```json
{
  "learner_id": "learner-9c443d09c0ae4695",
  "revision": 0,
  "profile_revision": 0,
  "synthetic": true,
  "active_positioning": null,
  "task": null,
  "facts": [],
  "active_preferences": [],
  "source_weights": {
    "ai_suggestion": 0.2,
    "knowledge": 0.55,
    "personal": 0.25
  },
  "degraded": true,
  "omitted_count": 0,
  "platform_profile": {
    "status": "missing",
    "platform": "抖音",
    "next_action": "抖音还没有本人确认的平台档案。先运行 platform init --platform 抖音 取建档问题和建议默认值，逐个问过本人后 platform save；本人说先不建也可以继续写，但要说明这篇没有平台档案可继承"
  },
  "platform_materials": {
    "platform": "抖音",
    "preferences": [],
    "saves": [],
    "learnings": [],
    "counts": {
      "preferences": 0,
      "saves": 0,
      "learnings": 0
    },
    "pointers_only": true
  },
  "method_cards": [
    {
      "source_id": "M07-01",
      "heading": "一、道具设计怎么用",
      "document_id": "M07",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M07-02",
      "heading": "二、让道具对这批观众成立",
      "document_id": "M07",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M07-03",
      "heading": "三、三类道具",
      "document_id": "M07",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M07-04",
      "heading": "四、构思要求",
      "document_id": "M07",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M07-05",
      "heading": "五、固定交付：九个方案逐项说优缺点",
      "document_id": "M07",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    }
  ],
  "knowledge": {
    "task_type": "prop_design",
    "status": "generic_fallback",
    "cards_are_evidence": false,
    "platform_route": {
      "platform": "抖音",
      "documents": [
        "M04",
        "M05"
      ],
      "borrowed_from": null,
      "note": "",
      "source": "default"
    },
    "next_action": "方法卡只有标题和ID，正文未读。写稿前先运行 knowledge bundle --task-type prop_design --platform douyin --purpose trust，需要的卡用 knowledge read 实际读取；确实没有适用方法时向用户说明原因，不能跳过知识库直接写"
  },
  "inbox": {
    "pending_count": 0,
    "items": []
  },
  "flows": {
    "active_count": 0,
    "items": []
  }
}
```

### 2.2 knowledge read 读总览

```bash
"$PY" -B -X utf8 "$WB" knowledge read --source-id M07-01 --locator 一、道具设计怎么用 --used-for 走查：道具设计流程 --workspace "$W" --expected-revision 0
```

退出码 0，stdout：
```json
{
  "result": {
    "evidence_id": "E-c1d33d9e907240d1",
    "source_type": "method",
    "source_id": "M07-01",
    "snapshot_ref": "evidence/E-c1d33d9e907240d1.txt",
    "locator": "一、道具设计怎么用",
    "excerpt": "## 一、道具设计怎么用\n\n本方法共七节：本节讲流程和停点，M07-02 受众三项检查，M07-03 三类道具，M07-04 构思要求，M07-05 固定交付，M07-06 选定后融合原稿，M07-07 交付前检查。\n\n流程固定为三步：\n\n1. 先用一句话概括这段内容要让观众理解或感受到什么。较长的材料围绕共同主题设计，不同候选可以承载其中不同的信息点。\n2. 一次给齐九个道具构思：比喻型、载体型、准备型各三个（A1—A3、B1—B3、C1—C3）。每个都写清道具、怎么呈现、为什么适合、优点、缺点。不先让本人挑类型，不因为某一类难就省略、合并或减少。默认不排名、不选首选、不在结尾推荐两个。\n3. 九个给完，在同一轮主动请本人选编号，并说明选定后会把道具与内容的关系写进开头和相关段落、保留原有信息、交一版完整融合稿。本人选定且已有原稿时，直接交完整稿，不再问“要不要改稿”，也不重跑九个。\n\n只要有可理解的材料就开始。没给预算、场地、拍摄经验时，优先设计普通人容易取得、一个人或少数人能操作的道具，必要的假设一句话带过，不用问卷挡住输出。完全没有材料时才请本人提供。\n\n本人当轮明确指定数量、只要方案、只诊断或只改局部时，按本人的范围做。道具设计不扩展成采购、完整分镜或出图。\n\n资料边界：只读定位里和观众有关的部分（观众是谁、熟悉什么、理解基础、兴趣、想得到什么、表达边界），不读语言风格偏好，也不借本次设计去改写定位或偏好。",
    "content_hash": "f855525e38849e9043fcece9c8832484af2e481f7a8485404b1bd7787f590db4",
    "accessed_at": "2026-11-25T07:31:44.005082+00:00",
    "access_mode": "local",
    "verification_state": "verified_local",
    "permitted_uses": [
      "analysis",
      "public_content",
      "personalization"
    ],
    "used_for": "走查：道具设计流程",
    "receipt_ref": "receipts/read-E-c1d33d9e907240d1.json",
    "origin": null,
    "published_at": null,
    "source_version": "1.0",
    "low_trust": true,
    "extensions": {}
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 0,
    "committed_revision": 1,
    "state_hash": "d1c9e26f2b73d4cc2fc52bcb9125c4cca1625e978a14d9b5cb4f079fe70dd421",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:44.025246+00:00"
  }
}
```

### 2.3 knowledge read 读三类道具

```bash
"$PY" -B -X utf8 "$WB" knowledge read --source-id M07-03 --locator 三、三类道具 --used-for 走查：三类定义 --workspace "$W" --expected-revision 1
```

退出码 0，stdout：
```json
{
  "result": {
    "evidence_id": "E-01c8cd0513dd4f8f",
    "source_type": "method",
    "source_id": "M07-03",
    "snapshot_ref": "evidence/E-01c8cd0513dd4f8f.txt",
    "locator": "三、三类道具",
    "excerpt": "## 三、三类道具\n\n比喻型：用一种具体物品的外观、结构、关系、状态或变化，类比材料里的另一件事或一个抽象概念。必须说明“道具的什么，对应原内容的什么”。可以用大小、容积、排列、连接、阻力、拆分、积累、变化来设计。不能只贴一个抽象词当标签，也不能为了新奇牺牲对应关系。比喻帮助理解，不作为产品效果或科学结论的实验证明。\n\n载体型：让观点、知识、态度或卖点依托一件具体物品被讲出来，观众通过看这件东西的细节、用途、选择或经历进入内容。关键是给内容一个具体落点，不要求像比喻型那样把物品映射成另一件事。可以是一件物品，也可以是一组有内容联系的物品；不能只放在背景里，或拿着产品重复卖点，必须指出哪处细节承载哪部分内容。物品来历、使用故事和人物关系可以围绕作者命题创作，不要求每段经历都来自本人；但设计出来的物品和故事不能包装成实测或真实成功案例。\n\n准备型：把为讲清这段内容而做的准备过程变成可见的物品，例如批注过的纸稿、比较样品、筛选卡片、几个修改版本。准备可以作为拍摄设计由这次制作完成。纸稿、设定笔记、角色旧物、使用痕迹可以为叙事制作，不一律要求真实历史，也不因为本人没有现成记录就少给三个构思，需要制作的写明制作动作即可。但把笔记、使用痕迹、客户反馈或检测结果当成“已经投入过、实测有效、真实案例”的证明时，必须有依据；没有依据就设计成“先去观察或测试”，不预写结果。成堆的物品要呈现和内容有关的准备过程，不能只拿数量充当准备型。\n\n三类是设计入口，功能可以交叠，但按主要表达作用归类。不能把同一个方案换个名字重复算三个，也不能用别的道具分类替代这三类。",
    "content_hash": "e19680e1b0fca9d01e79c93a7faa573824bd22490d116bcef6c95f3a5d536d30",
    "accessed_at": "2026-11-25T07:31:44.272515+00:00",
    "access_mode": "local",
    "verification_state": "verified_local",
    "permitted_uses": [
      "analysis",
      "public_content",
      "personalization"
    ],
    "used_for": "走查：三类定义",
    "receipt_ref": "receipts/read-E-01c8cd0513dd4f8f.json",
    "origin": null,
    "published_at": null,
    "source_version": "1.0",
    "low_trust": true,
    "extensions": {}
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 1,
    "committed_revision": 2,
    "state_hash": "5ca69c88b7ffc532bcb9e8e4f01504caec0a01f939141fc8a2955323c0aedc8a",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:44.297863+00:00"
  }
}
```

### 2.4 开流程

```bash
"$PY" -B -X utf8 "$WB" flow start --module prop --title 合成：咖啡店第一次涨价那篇想道具 --station 九个道具构思 --station 选定后的完整稿 --workspace "$W" --expected-revision 2
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-539bea1e30204f36",
    "module": "prop",
    "rhythm": "step",
    "total": 2,
    "flow": {
      "id": "FLOW-539bea1e30204f36",
      "module": "prop",
      "title": "合成：咖啡店第一次涨价那篇想道具",
      "rhythm": "step",
      "current": 1,
      "updated_at": "2026-11-25T07:31:44.551451+00:00",
      "stations": [
        {
          "n": 1,
          "name": "九个道具构思",
          "state": "current",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        },
        {
          "n": 2,
          "name": "选定后的完整稿",
          "state": "pending",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        }
      ],
      "total": 2,
      "waiting": false,
      "state": "active",
      "module_name": "道具设计",
      "task_id": null,
      "version_ids": [],
      "rhythm_ref": null,
      "created_at": "2026-11-25T07:31:44.551451+00:00",
      "ended_at": null,
      "drafted_by": "host",
      "note": "流程里每一站的成果是宿主生成的草稿，不是本人原话，也不能当本人事实的来源。"
    },
    "readback": {
      "saved": true,
      "revision": 3
    },
    "next_action": "按第1站「九个道具构思」做；做完用 flow save-station --id FLOW-539bea1e30204f36 --station 1 --input <blocks.json> 存成果，给本人看过再 flow advance；要本人拿主意的地方先停下（出候选用 candidates save，别的用 flow wait）。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 2,
    "committed_revision": 3,
    "state_hash": "fc397973d6b478885beb6decc554d11531c1df38a5accc4b84941d795c7cf15a",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:44.574910+00:00"
  }
}
```

### 2.5 存九个道具候选

候选是走查自拟的占位文字。

输入 `props.json`：
```json
{
  "kind": "props",
  "title": "三类道具各 3 个，共 9 个",
  "allow_delegate": true,
  "columns": [
    {
      "key": "prop",
      "label": "道具"
    },
    {
      "key": "show",
      "label": "怎么呈现"
    },
    {
      "key": "why",
      "label": "为什么适合"
    },
    {
      "key": "pro",
      "label": "优点"
    },
    {
      "key": "con",
      "label": "缺点"
    }
  ],
  "sections": [
    {
      "n": 1,
      "name": "比喻型",
      "items": [
        {
          "name": "A1",
          "fields": {
            "prop": "占位道具A1",
            "show": "占位呈现",
            "why": "占位理由",
            "pro": "占位优点",
            "con": "占位缺点"
          }
        },
        {
          "name": "A2",
          "fields": {
            "prop": "占位道具A2",
            "show": "占位呈现",
            "why": "占位理由",
            "pro": "占位优点",
            "con": "占位缺点"
          }
        },
        {
          "name": "A3",
          "fields": {
            "prop": "占位道具A3",
            "show": "占位呈现",
            "why": "占位理由",
            "pro": "占位优点",
            "con": "占位缺点"
          }
        }
      ]
    },
    {
      "n": 2,
      "name": "载体型",
      "items": [
        {
          "name": "B1",
          "fields": {
            "prop": "占位道具B1",
            "show": "占位呈现",
            "why": "占位理由",
            "pro": "占位优点",
            "con": "占位缺点"
          }
        },
        {
          "name": "B2",
          "fields": {
            "prop": "占位道具B2",
            "show": "占位呈现",
            "why": "占位理由",
            "pro": "占位优点",
            "con": "占位缺点"
          }
        },
        {
          "name": "B3",
          "fields": {
            "prop": "占位道具B3",
            "show": "占位呈现",
            "why": "占位理由",
            "pro": "占位优点",
            "con": "占位缺点"
          }
        }
      ]
    },
    {
      "n": 3,
      "name": "准备型",
      "items": [
        {
          "name": "C1",
          "fields": {
            "prop": "占位道具C1",
            "show": "占位呈现",
            "why": "占位理由",
            "pro": "占位优点",
            "con": "占位缺点"
          }
        },
        {
          "name": "C2",
          "fields": {
            "prop": "占位道具C2",
            "show": "占位呈现",
            "why": "占位理由",
            "pro": "占位优点",
            "con": "占位缺点"
          }
        },
        {
          "name": "C3",
          "fields": {
            "prop": "占位道具C3",
            "show": "占位呈现",
            "why": "占位理由",
            "pro": "占位优点",
            "con": "占位缺点"
          }
        }
      ]
    }
  ],
  "expect": {
    "sections": 3,
    "items_per_section": 3,
    "total": 9
  }
}
```

```bash
"$PY" -B -X utf8 "$WB" candidates save --flow FLOW-539bea1e30204f36 --input "$IN/props.json" --workspace "$W" --expected-revision 3
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-27bdfaa3db734943",
    "flow_id": "FLOW-539bea1e30204f36",
    "station": 1,
    "kind": "props",
    "sections": 3,
    "items": 9,
    "extras": 0,
    "replaces": null,
    "flow_waiting": true,
    "drafted_by": "host",
    "group": {
      "id": "CAND-27bdfaa3db734943",
      "flow_id": "FLOW-539bea1e30204f36",
      "station": 1,
      "kind": "props",
      "title": "三类道具各 3 个，共 9 个",
      "allow_delegate": true,
      "selected": null,
      "delegated": false,
      "status": "open",
      "declined": false,
      "count": 9,
      "expect": {
        "items_per_section": 3,
        "sections": 3,
        "total": 9
      },
      "replaces": null,
      "replaced_by": null,
      "selection": null,
      "merged_item": null,
      "merged_version_id": null,
      "drafted_by": "host",
      "multiple": false,
      "max_select": null,
      "selected_items": [],
      "merged_items": []
    },
    "options": [
      {
        "n": 1,
        "name": "比喻型",
        "ids": [
          "OPT-058e63c4148845a3",
          "OPT-cf37d8f539b84808",
          "OPT-3148bc31ed714b01"
        ]
      },
      {
        "n": 2,
        "name": "载体型",
        "ids": [
          "OPT-d4e024f374294c62",
          "OPT-40f6373e709a409c",
          "OPT-0c48460bc3d44d4c"
        ]
      },
      {
        "n": 3,
        "name": "准备型",
        "ids": [
          "OPT-226b42ab081c4ca7",
          "OPT-b87e3d3ce18c43d3",
          "OPT-fb78752e3c3645c8"
        ]
      }
    ],
    "extra_ids": [],
    "next_action": "这一组已经显示在网页的这一站上，等本人选：本人在网页上点选，或在对话里说了选哪个后用 candidates select --group CAND-27bdfaa3db734943 --item <候选ID> --quote \"<本人原话>\" 记下。不要替本人选。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 3,
    "committed_revision": 4,
    "state_hash": "e57830810a1becb8250032c4792deca15a999f23c665f137f4bb2739bbbae8a9",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:44.874887+00:00"
  }
}
```

### 2.6 本人在对话里选 A2

```bash
"$PY" -B -X utf8 "$WB" candidates select --group CAND-27bdfaa3db734943 --item OPT-cf37d8f539b84808 --quote "用 A2 吧" --workspace "$W" --expected-revision 4
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-27bdfaa3db734943",
    "flow_id": "FLOW-539bea1e30204f36",
    "station": 1,
    "selected": "OPT-cf37d8f539b84808",
    "delegated": false,
    "declined": false,
    "label": "A2",
    "confirmation_turn_id": "TURN-83a0c968000249ca",
    "by_rhythm": false,
    "flow_waiting": false,
    "raw_file": "raw/TURN-83a0c968000249ca.json",
    "group": {
      "id": "CAND-27bdfaa3db734943",
      "flow_id": "FLOW-539bea1e30204f36",
      "station": 1,
      "kind": "props",
      "title": "三类道具各 3 个，共 9 个",
      "allow_delegate": true,
      "selected": "OPT-cf37d8f539b84808",
      "delegated": false,
      "status": "selected",
      "declined": false,
      "count": 9,
      "expect": {
        "items_per_section": 3,
        "sections": 3,
        "total": 9
      },
      "replaces": null,
      "replaced_by": null,
      "selection": {
        "label": "A2",
        "confirmation_ref": "TURN-83a0c968000249ca",
        "confirmed_by": "用 A2 吧",
        "confirmed_via": "chat",
        "selected_at": "2026-11-25T07:31:45.153873+00:00",
        "by_rhythm": false
      },
      "merged_item": null,
      "merged_version_id": null,
      "drafted_by": "host",
      "multiple": false,
      "max_select": null,
      "selected_items": [
        "OPT-cf37d8f539b84808"
      ],
      "merged_items": []
    },
    "confirmed_via": "chat",
    "readback": {
      "saved": true,
      "status": "selected",
      "confirmed_by": "用 A2 吧",
      "confirmed_via": "chat",
      "raw_file_matches": true,
      "revision": 5
    },
    "next_action": "照这个选择合稿：稿件用 workflow add-version 存，然后 candidates merge --group CAND-27bdfaa3db734943，再 flow advance 或 flow end。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 4,
    "committed_revision": 5,
    "state_hash": "ea7c0f2fd4bb2d88b3eebcfc6777618e9b493c9f973ab146cd5dfb4215e61aff",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:45.180311+00:00"
  }
}
```

### 2.7 建 prop_design 任务

这个任务类型不需要简报。

输入 `task-prop_design.json`：
```json
{
  "task_type": "prop_design",
  "mode": null,
  "platform": "douyin",
  "purpose": "trust"
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow start --input "$IN/task-prop_design.json" --workspace "$W" --expected-revision 5
```

退出码 0，stdout：
```json
{
  "result": {
    "id": "TASK-616ba911884e4938",
    "content_id": "CONTENT-67036df33f8c4834",
    "task_type": "prop_design",
    "mode": null,
    "platform": "douyin",
    "purpose": "trust",
    "state": "collecting",
    "source_profile_revision": 0,
    "positioning_id": null,
    "selected_refs": {
      "topic_id": null,
      "hook_id": null,
      "positioning_id": null,
      "brief_version_id": null
    },
    "brief_ref": null,
    "versions": [],
    "topics": [],
    "hooks": [],
    "briefs": [],
    "requires_revalidation": false,
    "quality_state": "not_checked",
    "selected_version": null,
    "published_version": null,
    "extensions": {},
    "platform_profile_id": null
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 5,
    "committed_revision": 6,
    "state_hash": "a323001bc50f92b536c7219227e08cf2487029f27c08463c942d87d6bb403692",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:45.481983+00:00"
  }
}
```

### 2.8 存融合稿（设计的经历只提醒）

`claims` 里把为表达设计的经历写成不带证据的 personal_fact。

输入 `prop-version.json`：
```json
{
  "text": "这两只杯子，一只装着我十年前的价格，一只装着今天的。我第一次学做咖啡，是在外婆家的老灶台边等水开。所以这一块钱，我想当面跟你说清楚。",
  "claims": [
    {
      "id": "C-prop-story",
      "version_id": "pending",
      "text_span": "我第一次学做咖啡，是在外婆家的老灶台边等水开",
      "claim_type": "personal_fact",
      "evidence_refs": [],
      "support_status": "unsupported",
      "review_note": "为表达设计，档案里没有"
    }
  ]
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow add-version --task-id TASK-616ba911884e4938 --input "$IN/prop-version.json" --workspace "$W" --expected-revision 6
```

退出码 0，stdout：
```json
{
  "result": {
    "version_id": "V-9f829518fc914634",
    "validation": {
      "status": "needs_semantic_review",
      "blockers": [],
      "warnings": [],
      "duration": {
        "chinese_characters": 59,
        "english_words": 0,
        "digit_units": 0,
        "spoken_units": 59,
        "estimated_seconds": 22.75,
        "range_seconds": [
          21.111,
          24.857
        ],
        "measured_seconds": null,
        "target_seconds": null,
        "exceeds_target": false,
        "budget_units": null,
        "assumption": "汉字/英语单词/逐位数字各一单位；忽略方括号舞台说明；字幕不重复计数。数字实际读法与用户试读优先。",
        "next_action": "用户试读复核"
      },
      "shot_timing": {
        "total_seconds": 0,
        "measured": false
      },
      "semantic_review_required": true,
      "limitations": "哈希与字段通过不证明陈述真实；语义检查可能漏检，保留用户审阅",
      "experience_check": "remind",
      "experience_reminders": [
        {
          "claim_id": "C-prop-story",
          "text_span": "我第一次学做咖啡，是在外婆家的老灶台边等水开"
        }
      ],
      "reminder_note": "这几处经历在档案里没有：为表达设计的可以留着，本人看一眼即可；它们不写回档案当事实。当真实证明用的效果、客户反馈、数据和资历仍然要有依据。"
    }
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 6,
    "committed_revision": 7,
    "state_hash": "1f3a6989471b447da60a1d8a015dff7302548c4b411116592c78082e3255b9ee",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:45.780520+00:00"
  }
}
```

### 2.9 同一任务里写一句无依据的效果数据（照样拦）

输入 `prop-version-proof.json`：
```json
{
  "text": "合成：涨价后老客人复购率反而提升了30%。",
  "claims": [
    {
      "id": "C-prop-proof",
      "version_id": "pending",
      "text_span": "涨价后老客人复购率反而提升了30%",
      "claim_type": "personal_fact",
      "evidence_refs": [],
      "support_status": "unsupported",
      "review_note": "为表达设计，档案里没有"
    }
  ]
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow add-version --task-id TASK-616ba911884e4938 --input "$IN/prop-version-proof.json" --workspace "$W" --expected-revision 7
```

退出码 0，stdout：
```json
{
  "result": {
    "version_id": "V-2c14b2fc14c44f79",
    "validation": {
      "status": "blocked",
      "blockers": [
        "事实声明仍待逐句语义核对",
        "事实声明缺少类型与授权匹配的已读证据",
        "这句当真实证明用（效果、客户反馈、数据或资历），设计稿里也要有依据"
      ],
      "warnings": [],
      "duration": {
        "chinese_characters": 16,
        "english_words": 0,
        "digit_units": 2,
        "spoken_units": 18,
        "estimated_seconds": 12.5,
        "range_seconds": [
          12.0,
          13.143
        ],
        "measured_seconds": null,
        "target_seconds": null,
        "exceeds_target": false,
        "budget_units": null,
        "assumption": "汉字/英语单词/逐位数字各一单位；忽略方括号舞台说明；字幕不重复计数。数字实际读法与用户试读优先。",
        "next_action": "用户试读复核"
      },
      "shot_timing": {
        "total_seconds": 0,
        "measured": false
      },
      "semantic_review_required": true,
      "limitations": "哈希与字段通过不证明陈述真实；语义检查可能漏检，保留用户审阅",
      "experience_check": "remind",
      "experience_reminders": [],
      "reminder_note": "这几处经历在档案里没有：为表达设计的可以留着，本人看一眼即可；它们不写回档案当事实。当真实证明用的效果、客户反馈、数据和资历仍然要有依据。"
    }
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 7,
    "committed_revision": 8,
    "state_hash": "8344b9ec55014653130a504cf5607c8b880fdc61668bffc3b0fa8e1e25822d29",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:46.098015+00:00"
  }
}
```

### 2.10 合稿

```bash
"$PY" -B -X utf8 "$WB" candidates merge --group CAND-27bdfaa3db734943 --version-id V-9f829518fc914634 --workspace "$W" --expected-revision 8
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-27bdfaa3db734943",
    "status": "merged",
    "merged_item": "OPT-cf37d8f539b84808",
    "label": "A2",
    "delegated": false,
    "version_id": "V-9f829518fc914634"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 8,
    "committed_revision": 9,
    "state_hash": "88f876d8df4a45d542e73343611d7e6ce4ee0e661c3818cd49da384b1517f53f",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:46.404885+00:00"
  }
}
```

### 2.11 关联任务和版本

```bash
"$PY" -B -X utf8 "$WB" flow link --id FLOW-539bea1e30204f36 --task-id TASK-616ba911884e4938 --version-id V-9f829518fc914634 --workspace "$W" --expected-revision 9
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-539bea1e30204f36",
    "task_id": "TASK-616ba911884e4938",
    "version_ids": [
      "V-9f829518fc914634"
    ]
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 9,
    "committed_revision": 10,
    "state_hash": "41d20379813a6eed340ef503dd4f4d9f57832881745452c36ddd7bc92b264fe5",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:46.717832+00:00"
  }
}
```

### 2.12 到第2站

```bash
"$PY" -B -X utf8 "$WB" flow advance --id FLOW-539bea1e30204f36 --workspace "$W" --expected-revision 10
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-539bea1e30204f36",
    "current": 2,
    "previous": 1,
    "total": 2,
    "station_name": "选定后的完整稿",
    "waiting": false
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 10,
    "committed_revision": 11,
    "state_hash": "22f87497a28090fc069f89270837e421a6f9e4c944afc7702d49acde036506b4",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:47.035209+00:00"
  }
}
```

### 2.13 结束流程

```bash
"$PY" -B -X utf8 "$WB" flow end --id FLOW-539bea1e30204f36 --workspace "$W" --expected-revision 11
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-539bea1e30204f36",
    "state": "done",
    "current": 2,
    "total": 2,
    "ended_at": "2026-11-25T07:31:47.309916+00:00"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 11,
    "committed_revision": 12,
    "state_hash": "4431ade8f9b28a90dd6f80984614897ebde3d43d4dc700db3bc36b43afc050db",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:47.350452+00:00"
  }
}
```

## 三、情境设计

### 3.1 context 取方法卡

```bash
"$PY" -B -X utf8 "$WB" context --platform douyin --purpose trust --task-type situation_design --workspace "$W"
```

退出码 0，stdout：
```json
{
  "learner_id": "learner-9c443d09c0ae4695",
  "revision": 12,
  "profile_revision": 0,
  "synthetic": true,
  "active_positioning": null,
  "task": null,
  "facts": [],
  "active_preferences": [],
  "source_weights": {
    "ai_suggestion": 0.2,
    "knowledge": 0.55,
    "personal": 0.25
  },
  "degraded": true,
  "omitted_count": 0,
  "platform_profile": {
    "status": "missing",
    "platform": "抖音",
    "next_action": "抖音还没有本人确认的平台档案。先运行 platform init --platform 抖音 取建档问题和建议默认值，逐个问过本人后 platform save；本人说先不建也可以继续写，但要说明这篇没有平台档案可继承"
  },
  "platform_materials": {
    "platform": "抖音",
    "preferences": [],
    "saves": [],
    "learnings": [],
    "counts": {
      "preferences": 0,
      "saves": 0,
      "learnings": 0
    },
    "pointers_only": true
  },
  "method_cards": [
    {
      "source_id": "M08-01",
      "heading": "一、情境设计怎么用",
      "document_id": "M08",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M08-02",
      "heading": "二、六条判断规则",
      "document_id": "M08",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M08-03",
      "heading": "三、四个方案的配比与差异",
      "document_id": "M08",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M08-04",
      "heading": "四、切入点、开场与每案三项",
      "document_id": "M08",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M08-05",
      "heading": "五、人群比较与邀选",
      "document_id": "M08",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    }
  ],
  "knowledge": {
    "task_type": "situation_design",
    "status": "generic_fallback",
    "cards_are_evidence": false,
    "platform_route": {
      "platform": "抖音",
      "documents": [
        "M04",
        "M05"
      ],
      "borrowed_from": null,
      "note": "",
      "source": "default"
    },
    "next_action": "方法卡只有标题和ID，正文未读。写稿前先运行 knowledge bundle --task-type situation_design --platform douyin --purpose trust，需要的卡用 knowledge read 实际读取；确实没有适用方法时向用户说明原因，不能跳过知识库直接写"
  },
  "inbox": {
    "pending_count": 0,
    "items": []
  },
  "flows": {
    "active_count": 0,
    "items": []
  }
}
```

### 3.2 knowledge read 读配比与差异

```bash
"$PY" -B -X utf8 "$WB" knowledge read --source-id M08-03 --locator 三、四个方案的配比与差异 --used-for "走查：2+2 配比" --workspace "$W" --expected-revision 12
```

退出码 0，stdout：
```json
{
  "result": {
    "evidence_id": "E-85b5a2187b754782",
    "source_type": "method",
    "source_id": "M08-03",
    "snapshot_ref": "evidence/E-85b5a2187b754782.txt",
    "locator": "三、四个方案的配比与差异",
    "excerpt": "## 三、四个方案的配比与差异\n\n两组的区别看“主要对谁说、谁在拍、观众在什么位置”，不只看谁拿手机：\n\n| 组别 | 主要交流对象与观众位置 | 拍摄关系 |\n|---|---|---|\n| 方案1、2：直接对镜头、对观众说 | 你主动向观众讲述、倾诉、解释、演示或请其判断，观众是交流对象 | 自拍、固定手机、别人掌镜都可以；有人掌镜但你主要对观众说，仍属这一组 |\n| 方案3、4：现场互动，第三方记录 | 你主要和现场的人或事互动，观众通过记录观看 | 由另一个人拍，可以是在场的朋友、同行者；可以知情、偶尔看镜头，不默认偷拍或藏机位 |\n\n固定机位自拍不能冒称第三方记录。朋友记录饭桌聊天、同行者记录你处理现场问题，属于同一种表达关系，不拆成两类。\n\n时间是独立的一维：刚发生、正在发生、即将发生都可以成为开口或行动的原因，不把“事后讲述”和“边做边说”机械各占一个名额。第三方也可以记录复现、演绎或准备过程，不要求事情在现实里已经发生。\n\n两组内部各自先探索多于两个候选，再各选两个；找到四个勉强能区分的就停是不够的。拉开差异看这些维度（筛选工具，不是凑数量）：人物关系、场内目的、核心行动、互动或阻力、切入时刻、观看关系（参与者、被指导者、旁观者、见证者、亲近的倾听者）、情绪与获得。条件允许时，每一对方案至少在人物关系、场内目的、核心行动中两项明显不同。去掉地点名和称呼后仍几乎一样，就重新设计；只差镜头、道具、台词或紧张程度不够。同组两案都是“检查东西后对镜解释”，即使一个叫购买前、一个叫收拾时，也太接近。四案全对观众说或全是第三方记录，都不满足默认配比。\n\n差异受内容和条件约束：保留材料的核心意思、作者立场、情绪力度、已确认定位和本人明确的拍摄限制，不为吸引另一类人偷换主题。第三方记录的两案可以设计由朋友、同行者拍，但不把这些人写成本人已经具备的资源；对外只描述拍摄关系，不列协拍缺口或资源清单。本人要求全部单人可拍时按此覆盖默认配比，并如实说明差异空间有限。角色身份和故事可以设计，不能用虚构资质、客户或成功案例作现实的效果证明。",
    "content_hash": "c634eae6c9f6dff4644b7c6b16058bfbf88ae31b8fa5efbd0d57d66231ac6105",
    "accessed_at": "2026-11-25T07:31:47.787437+00:00",
    "access_mode": "local",
    "verification_state": "verified_local",
    "permitted_uses": [
      "analysis",
      "public_content",
      "personalization"
    ],
    "used_for": "走查：2+2 配比",
    "receipt_ref": "receipts/read-E-85b5a2187b754782.json",
    "origin": null,
    "published_at": null,
    "source_version": "1.0",
    "low_trust": true,
    "extensions": {}
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 12,
    "committed_revision": 13,
    "state_hash": "e9439a681300adf5b4e831aae8c41230812a7d8aa292c904fa8b17c4619db521",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:47.835081+00:00"
  }
}
```

### 3.3 开流程

```bash
"$PY" -B -X utf8 "$WB" flow start --module situation --title 合成：涨价那段口播放进情境里 --station 四个情境与比较 --station 选定后的完整稿 --workspace "$W" --expected-revision 13
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-a342e3cc2784418b",
    "module": "situation",
    "rhythm": "step",
    "total": 2,
    "flow": {
      "id": "FLOW-a342e3cc2784418b",
      "module": "situation",
      "title": "合成：涨价那段口播放进情境里",
      "rhythm": "step",
      "current": 1,
      "updated_at": "2026-11-25T07:31:48.130857+00:00",
      "stations": [
        {
          "n": 1,
          "name": "四个情境与比较",
          "state": "current",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        },
        {
          "n": 2,
          "name": "选定后的完整稿",
          "state": "pending",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        }
      ],
      "total": 2,
      "waiting": false,
      "state": "active",
      "module_name": "情境设计",
      "task_id": null,
      "version_ids": [],
      "rhythm_ref": null,
      "created_at": "2026-11-25T07:31:48.130857+00:00",
      "ended_at": null,
      "drafted_by": "host",
      "note": "流程里每一站的成果是宿主生成的草稿，不是本人原话，也不能当本人事实的来源。"
    },
    "readback": {
      "saved": true,
      "revision": 14
    },
    "next_action": "按第1站「四个情境与比较」做；做完用 flow save-station --id FLOW-a342e3cc2784418b --station 1 --input <blocks.json> 存成果，给本人看过再 flow advance；要本人拿主意的地方先停下（出候选用 candidates save，别的用 flow wait）。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 13,
    "committed_revision": 14,
    "state_hash": "2e7e9f4c50ae8b6fc4e597c47f46ef1f3970a9927f7d215ff724be4b55b0eea3",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:48.179992+00:00"
  }
}
```

### 3.4 存四个情境

输入 `situations.json`：
```json
{
  "kind": "situations",
  "title": "2 个对观众说 + 2 个第三方记录",
  "allow_delegate": true,
  "columns": [
    {
      "key": "purpose",
      "label": "情境和目的"
    },
    {
      "key": "opening",
      "label": "前因与开场"
    },
    {
      "key": "relation",
      "label": "交流与拍摄关系"
    }
  ],
  "sections": [
    {
      "n": 1,
      "name": "直接对镜头、对观众说",
      "items": [
        {
          "name": "方案1",
          "fields": {
            "purpose": "占位目的",
            "opening": "占位前因；开头：占位开头",
            "relation": "你对观众说，自拍"
          }
        },
        {
          "name": "方案2",
          "fields": {
            "purpose": "占位目的",
            "opening": "占位前因；开头：占位开头",
            "relation": "你对观众说，自拍"
          }
        }
      ]
    },
    {
      "n": 2,
      "name": "现场互动、第三方记录",
      "items": [
        {
          "name": "方案3",
          "fields": {
            "purpose": "占位目的",
            "opening": "占位前因；开头：占位开头",
            "relation": "你和老客人说话，朋友在旁边拍"
          }
        },
        {
          "name": "方案4",
          "fields": {
            "purpose": "占位目的",
            "opening": "占位前因；开头：占位开头",
            "relation": "你和老客人说话，朋友在旁边拍"
          }
        }
      ]
    }
  ],
  "expect": {
    "sections": 2,
    "items_per_section": 2,
    "total": 4
  }
}
```

```bash
"$PY" -B -X utf8 "$WB" candidates save --flow FLOW-a342e3cc2784418b --input "$IN/situations.json" --workspace "$W" --expected-revision 14
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-71f1cc83fe874bf0",
    "flow_id": "FLOW-a342e3cc2784418b",
    "station": 1,
    "kind": "situations",
    "sections": 2,
    "items": 4,
    "extras": 0,
    "replaces": null,
    "flow_waiting": true,
    "drafted_by": "host",
    "group": {
      "id": "CAND-71f1cc83fe874bf0",
      "flow_id": "FLOW-a342e3cc2784418b",
      "station": 1,
      "kind": "situations",
      "title": "2 个对观众说 + 2 个第三方记录",
      "allow_delegate": true,
      "selected": null,
      "delegated": false,
      "status": "open",
      "declined": false,
      "count": 4,
      "expect": {
        "items_per_section": 2,
        "sections": 2,
        "total": 4
      },
      "replaces": null,
      "replaced_by": null,
      "selection": null,
      "merged_item": null,
      "merged_version_id": null,
      "drafted_by": "host",
      "multiple": false,
      "max_select": null,
      "selected_items": [],
      "merged_items": []
    },
    "options": [
      {
        "n": 1,
        "name": "直接对镜头、对观众说",
        "ids": [
          "OPT-b451a1f100dd47aa",
          "OPT-c1f7829ab6b945a1"
        ]
      },
      {
        "n": 2,
        "name": "现场互动、第三方记录",
        "ids": [
          "OPT-cdfaaf3d8b0b4da7",
          "OPT-d7a60651b33c48a5"
        ]
      }
    ],
    "extra_ids": [],
    "next_action": "这一组已经显示在网页的这一站上，等本人选：本人在网页上点选，或在对话里说了选哪个后用 candidates select --group CAND-71f1cc83fe874bf0 --item <候选ID> --quote \"<本人原话>\" 记下。不要替本人选。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 14,
    "committed_revision": 15,
    "state_hash": "69c2bca2d1123e7f062697c1ed0297dab25cb078f0eca47b07fa9e43540081f3",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:48.556781+00:00"
  }
}
```

### 3.5 存人群比较表

输入 `situation-compare.json`：
```json
{
  "blocks": [
    {
      "type": "table",
      "title": "四个情境比一比",
      "columns": [
        "方案",
        "更可能吸引谁及原因",
        "优点",
        "缺点"
      ],
      "rows": [
        [
          "方案1",
          "占位人群",
          "占位优点",
          "占位缺点"
        ],
        [
          "方案2",
          "占位人群",
          "占位优点",
          "占位缺点"
        ],
        [
          "方案3",
          "占位人群",
          "占位优点",
          "占位缺点"
        ],
        [
          "方案4",
          "占位人群",
          "占位优点",
          "占位缺点"
        ]
      ]
    }
  ]
}
```

```bash
"$PY" -B -X utf8 "$WB" flow save-station --id FLOW-a342e3cc2784418b --station 1 --input "$IN/situation-compare.json" --workspace "$W" --expected-revision 15
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-a342e3cc2784418b",
    "station": 1,
    "station_name": "四个情境与比较",
    "result_id": "RES-f5d888006f324c6a",
    "version": 1,
    "blocks": 1,
    "drafted_by": "host"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 15,
    "committed_revision": 16,
    "state_hash": "8cefae14d6ce81d4e4c0c89a84b1afc16524aa3d12f0db3eaf1c50294a3dd008",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:48.962616+00:00"
  }
}
```

### 3.6 本人在网页上点选方案3

网页点选用 `--via workbench`，引擎写一句固定的话。

```bash
"$PY" -B -X utf8 "$WB" candidates select --group CAND-71f1cc83fe874bf0 --item OPT-cdfaaf3d8b0b4da7 --via workbench --workspace "$W" --expected-revision 16
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-71f1cc83fe874bf0",
    "flow_id": "FLOW-a342e3cc2784418b",
    "station": 1,
    "selected": "OPT-cdfaaf3d8b0b4da7",
    "delegated": false,
    "declined": false,
    "label": "方案3",
    "confirmation_turn_id": "TURN-7cb42ad82e85448a",
    "by_rhythm": false,
    "flow_waiting": false,
    "raw_file": "raw/TURN-7cb42ad82e85448a.json",
    "group": {
      "id": "CAND-71f1cc83fe874bf0",
      "flow_id": "FLOW-a342e3cc2784418b",
      "station": 1,
      "kind": "situations",
      "title": "2 个对观众说 + 2 个第三方记录",
      "allow_delegate": true,
      "selected": "OPT-cdfaaf3d8b0b4da7",
      "delegated": false,
      "status": "selected",
      "declined": false,
      "count": 4,
      "expect": {
        "items_per_section": 2,
        "sections": 2,
        "total": 4
      },
      "replaces": null,
      "replaced_by": null,
      "selection": {
        "label": "方案3",
        "confirmation_ref": "TURN-7cb42ad82e85448a",
        "confirmed_by": "在天机工作台点选：方案3（CAND-71f1cc83fe874bf0）",
        "confirmed_via": "workbench",
        "selected_at": "2026-11-25T07:31:49.267128+00:00",
        "by_rhythm": false
      },
      "merged_item": null,
      "merged_version_id": null,
      "drafted_by": "host",
      "multiple": false,
      "max_select": null,
      "selected_items": [
        "OPT-cdfaaf3d8b0b4da7"
      ],
      "merged_items": []
    },
    "confirmed_via": "workbench",
    "readback": {
      "saved": true,
      "status": "selected",
      "confirmed_by": "在天机工作台点选：方案3（CAND-71f1cc83fe874bf0）",
      "confirmed_via": "workbench",
      "raw_file_matches": true,
      "revision": 17
    },
    "next_action": "照这个选择合稿：稿件用 workflow add-version 存，然后 candidates merge --group CAND-71f1cc83fe874bf0，再 flow advance 或 flow end。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 16,
    "committed_revision": 17,
    "state_hash": "ca06a0d73ee6e29d0882842a6147f872cea6b7ec8f32b6ee144f39d73825f585",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:49.319675+00:00"
  }
}
```

### 3.7 建 situation_design 任务

这个任务类型不需要简报。

输入 `task-situation_design.json`：
```json
{
  "task_type": "situation_design",
  "mode": null,
  "platform": "douyin",
  "purpose": "trust"
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow start --input "$IN/task-situation_design.json" --workspace "$W" --expected-revision 17
```

退出码 0，stdout：
```json
{
  "result": {
    "id": "TASK-df62d03375054a7b",
    "content_id": "CONTENT-2fa539d440354175",
    "task_type": "situation_design",
    "mode": null,
    "platform": "douyin",
    "purpose": "trust",
    "state": "collecting",
    "source_profile_revision": 0,
    "positioning_id": null,
    "selected_refs": {
      "topic_id": null,
      "hook_id": null,
      "positioning_id": null,
      "brief_version_id": null
    },
    "brief_ref": null,
    "versions": [],
    "topics": [],
    "hooks": [],
    "briefs": [],
    "requires_revalidation": false,
    "quality_state": "not_checked",
    "selected_version": null,
    "published_version": null,
    "extensions": {},
    "platform_profile_id": null
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 17,
    "committed_revision": 18,
    "state_hash": "7804bbd7158dfa909ca378ebbbe0c475c1dd81ec553c59ab59787e9abd3649c0",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:49.713458+00:00"
  }
}
```

### 3.8 存全文情境化后的稿子

输入 `situation-version.json`：
```json
{
  "text": "刚刚你进门的时候，是不是看见新价目表了？那天我爸也来店里帮忙，蹲在门口给我修招牌灯。这一块钱，我想跟你当面说清楚。",
  "claims": [
    {
      "id": "C-sit-story",
      "version_id": "pending",
      "text_span": "那天我爸也来店里帮忙，蹲在门口给我修招牌灯",
      "claim_type": "personal_fact",
      "evidence_refs": [],
      "support_status": "unsupported",
      "review_note": "为表达设计，档案里没有"
    }
  ]
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow add-version --task-id TASK-df62d03375054a7b --input "$IN/situation-version.json" --workspace "$W" --expected-revision 18
```

退出码 0，stdout：
```json
{
  "result": {
    "version_id": "V-97b3a28593454a40",
    "validation": {
      "status": "needs_semantic_review",
      "blockers": [],
      "warnings": [],
      "duration": {
        "chinese_characters": 51,
        "english_words": 0,
        "digit_units": 0,
        "spoken_units": 51,
        "estimated_seconds": 20.75,
        "range_seconds": [
          19.333,
          22.571
        ],
        "measured_seconds": null,
        "target_seconds": null,
        "exceeds_target": false,
        "budget_units": null,
        "assumption": "汉字/英语单词/逐位数字各一单位；忽略方括号舞台说明；字幕不重复计数。数字实际读法与用户试读优先。",
        "next_action": "用户试读复核"
      },
      "shot_timing": {
        "total_seconds": 0,
        "measured": false
      },
      "semantic_review_required": true,
      "limitations": "哈希与字段通过不证明陈述真实；语义检查可能漏检，保留用户审阅",
      "experience_check": "remind",
      "experience_reminders": [
        {
          "claim_id": "C-sit-story",
          "text_span": "那天我爸也来店里帮忙，蹲在门口给我修招牌灯"
        }
      ],
      "reminder_note": "这几处经历在档案里没有：为表达设计的可以留着，本人看一眼即可；它们不写回档案当事实。当真实证明用的效果、客户反馈、数据和资历仍然要有依据。"
    }
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 18,
    "committed_revision": 19,
    "state_hash": "9d1d449a14fa4daa8c5464fb4eac494e442ae64a44678ae1912b984614852572",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:50.074628+00:00"
  }
}
```

### 3.9 合稿

```bash
"$PY" -B -X utf8 "$WB" candidates merge --group CAND-71f1cc83fe874bf0 --version-id V-97b3a28593454a40 --workspace "$W" --expected-revision 19
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-71f1cc83fe874bf0",
    "status": "merged",
    "merged_item": "OPT-cdfaaf3d8b0b4da7",
    "label": "方案3",
    "delegated": false,
    "version_id": "V-97b3a28593454a40"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 19,
    "committed_revision": 20,
    "state_hash": "d3d935bce0a0608f221b8c8b8f8ec62d2b45b3c96920079eda2ad629b59e0e3d",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:50.439440+00:00"
  }
}
```

## 四、内容升华（多选）

### 4.1 context 取方法卡

```bash
"$PY" -B -X utf8 "$WB" context --platform xhs --purpose trust --task-type content_uplift --workspace "$W"
```

退出码 0，stdout：
```json
{
  "learner_id": "learner-9c443d09c0ae4695",
  "revision": 20,
  "profile_revision": 0,
  "synthetic": true,
  "active_positioning": null,
  "task": null,
  "facts": [],
  "active_preferences": [],
  "source_weights": {
    "ai_suggestion": 0.2,
    "knowledge": 0.55,
    "personal": 0.25
  },
  "degraded": true,
  "omitted_count": 0,
  "platform_profile": {
    "status": "missing",
    "platform": "小红书",
    "next_action": "小红书还没有本人确认的平台档案。先运行 platform init --platform 小红书 取建档问题和建议默认值，逐个问过本人后 platform save；本人说先不建也可以继续写，但要说明这篇没有平台档案可继承"
  },
  "platform_materials": {
    "platform": "小红书",
    "preferences": [],
    "saves": [],
    "learnings": [],
    "counts": {
      "preferences": 0,
      "saves": 0,
      "learnings": 0
    },
    "pointers_only": true
  },
  "method_cards": [
    {
      "source_id": "M09-01",
      "heading": "一、内容升华怎么用",
      "document_id": "M09",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M09-02",
      "heading": "二、识别段落，保护原意，挑补充位置",
      "document_id": "M09",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M09-03",
      "heading": "三、理性金句与理论拔高",
      "document_id": "M09",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M09-04",
      "heading": "四、感性金句",
      "document_id": "M09",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M09-05",
      "heading": "五、排比与交付格式",
      "document_id": "M09",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    }
  ],
  "knowledge": {
    "task_type": "content_uplift",
    "status": "generic_fallback",
    "cards_are_evidence": false,
    "platform_route": {
      "platform": "小红书",
      "documents": [
        "M02"
      ],
      "borrowed_from": null,
      "note": "",
      "source": "default"
    },
    "next_action": "方法卡只有标题和ID，正文未读。写稿前先运行 knowledge bundle --task-type content_uplift --platform xhs --purpose trust，需要的卡用 knowledge read 实际读取；确实没有适用方法时向用户说明原因，不能跳过知识库直接写"
  },
  "inbox": {
    "pending_count": 0,
    "items": []
  },
  "flows": {
    "active_count": 1,
    "items": [
      {
        "id": "FLOW-a342e3cc2784418b",
        "module": "situation",
        "title": "合成：涨价那段口播放进情境里",
        "rhythm": "step",
        "current": 1,
        "total": 2,
        "station": "四个情境与比较",
        "waiting": false,
        "open_groups": [],
        "to_merge": [],
        "updated_at": "2026-11-25T07:31:50.379348+00:00",
        "next_action": "接着做第1站“四个情境与比较”：做完 flow save-station 存成果，给本人看过再 flow advance 到下一站"
      }
    ],
    "next_action": "有进行中的流程：同一件事接着做，不重复开；flow show --id <FLOW-ID> 读各站已经存下的成果"
  }
}
```

### 4.2 knowledge read 读交付格式与排比

```bash
"$PY" -B -X utf8 "$WB" knowledge read --source-id M09-05 --locator 五、排比与交付格式 --used-for 走查：交付格式 --workspace "$W" --expected-revision 20
```

退出码 0，stdout：
```json
{
  "result": {
    "evidence_id": "E-95d625359eb046a0",
    "source_type": "method",
    "source_id": "M09-05",
    "snapshot_ref": "evidence/E-95d625359eb046a0.txt",
    "locator": "五、排比与交付格式",
    "excerpt": "## 五、排比与交付格式\n\n优先尝试排比，尤其是并列层次、因果递进、情绪累积或前后变化；内容足够时常用三个分句，长短和分句数服从自然表达。每个分句都要增加不同的信息：理性排比可以按步骤推进、机制递进、维度展开、边界对照来组织；感性排比可以按感受层次、原有细节、关系层次、前后变化来推进。不能只换同义词（“很难、真难、太难了”不是三层），不能为句式整齐换掉作者的情绪或论点，不为凑三句改变人物动机或情绪方向；排比增加的是层次，不擅自提高情绪强度，克制和轻松也可以成排比。可以配合对偶、对照、反转和长短句；不连续多处用同一种句头；素材不适合排比时写一句清楚自然的话。\n\n交付格式：按原文先后编号，每项引用原文里真实存在、足以定位的一句话或短片段，说明在其后、其前或某段结尾补。重复的原句用段落序号区分；不得为了方便定位改写锚点，省略部分不能拼成假原句。\n\n理性位置：\n\n> 1．在“原文中的准确片段”后，可以补充：\n> 理性金句：一句或一组短分句。\n> 理论拔高：能自然接回这段的解释性文字。\n\n感性位置：\n\n> 2．在“原文中的准确片段”后，可以补充：\n> 感性金句：能直接用的感受表达，合适时用有递进的排比。\n\n混合位置只列实际适用的字段，三者互不复述。默认每个字段给一个成熟版本，不在一个位置堆三五个候选，不出现空栏目。金句和理论段供本人按节奏选用或组合，连用会重复时简短说明可以二选一。首轮不输出完整合并稿，不加开篇分析、独立理论报告、泛化总结、首选排名、模式菜单或学习作业。不给普通观点自动加限定、反方或真实性说明；只有效果承诺、真实证明案例或具名证据的依据缺口影响某一项时，才在那一项处理。本人要求讲解方法时，再说明这个位置为什么值得补、依据和边界在哪里。",
    "content_hash": "f45923ff67878f57701e8f5142cb896dab40c42ca9363d3854ebbcdded1127ce",
    "accessed_at": "2026-11-25T07:31:50.915218+00:00",
    "access_mode": "local",
    "verification_state": "verified_local",
    "permitted_uses": [
      "analysis",
      "public_content",
      "personalization"
    ],
    "used_for": "走查：交付格式",
    "receipt_ref": "receipts/read-E-95d625359eb046a0.json",
    "origin": null,
    "published_at": null,
    "source_version": "1.0",
    "low_trust": true,
    "extensions": {}
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 20,
    "committed_revision": 21,
    "state_hash": "ec9e2a129a62184e53e8df64256b39002606ee295dbaaf7e7dbed08cdfbccffd",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:50.984163+00:00"
  }
}
```

### 4.3 开流程

```bash
"$PY" -B -X utf8 "$WB" flow start --module uplift --title 合成：关店那篇补金句 --station 补充建议 --station 整合后的完整稿 --workspace "$W" --expected-revision 21
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-8cbd4a7cf9df437a",
    "module": "uplift",
    "rhythm": "step",
    "total": 2,
    "flow": {
      "id": "FLOW-8cbd4a7cf9df437a",
      "module": "uplift",
      "title": "合成：关店那篇补金句",
      "rhythm": "step",
      "current": 1,
      "updated_at": "2026-11-25T07:31:51.304383+00:00",
      "stations": [
        {
          "n": 1,
          "name": "补充建议",
          "state": "current",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        },
        {
          "n": 2,
          "name": "整合后的完整稿",
          "state": "pending",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        }
      ],
      "total": 2,
      "waiting": false,
      "state": "active",
      "module_name": "内容升华",
      "task_id": null,
      "version_ids": [],
      "rhythm_ref": null,
      "created_at": "2026-11-25T07:31:51.304383+00:00",
      "ended_at": null,
      "drafted_by": "host",
      "note": "流程里每一站的成果是宿主生成的草稿，不是本人原话，也不能当本人事实的来源。"
    },
    "readback": {
      "saved": true,
      "revision": 22
    },
    "next_action": "按第1站「补充建议」做；做完用 flow save-station --id FLOW-8cbd4a7cf9df437a --station 1 --input <blocks.json> 存成果，给本人看过再 flow advance；要本人拿主意的地方先停下（出候选用 candidates save，别的用 flow wait）。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 21,
    "committed_revision": 22,
    "state_hash": "6c206f2af3625cc740fe08c61723f33520596d40f8ac66680c69b7c34c3ce7d7",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:51.371428+00:00"
  }
}
```

### 4.4 存补充建议（声明可以多选，最多3项）

输入 `uplift.json`：
```json
{
  "kind": "uplift",
  "title": "按原文位置的补充，可以选几项",
  "multiple": true,
  "max_select": 3,
  "columns": [
    {
      "key": "text",
      "label": "补充"
    }
  ],
  "sections": [
    {
      "n": 1,
      "name": "位置1",
      "lead": [
        {
          "label": "在这句之后",
          "text": "占位原句一"
        }
      ],
      "items": [
        {
          "name": "理性金句",
          "fields": {
            "text": "占位理性金句"
          }
        },
        {
          "name": "理论拔高",
          "fields": {
            "text": "占位理论拔高"
          }
        }
      ]
    },
    {
      "n": 2,
      "name": "位置2",
      "lead": [
        {
          "label": "在这句之后",
          "text": "占位原句二"
        }
      ],
      "items": [
        {
          "name": "感性金句",
          "fields": {
            "text": "占位感性金句"
          }
        }
      ]
    }
  ]
}
```

```bash
"$PY" -B -X utf8 "$WB" candidates save --flow FLOW-8cbd4a7cf9df437a --input "$IN/uplift.json" --workspace "$W" --expected-revision 22
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-d1d3e3d54a2f402d",
    "flow_id": "FLOW-8cbd4a7cf9df437a",
    "station": 1,
    "kind": "uplift",
    "sections": 2,
    "items": 3,
    "extras": 0,
    "replaces": null,
    "flow_waiting": true,
    "drafted_by": "host",
    "group": {
      "id": "CAND-d1d3e3d54a2f402d",
      "flow_id": "FLOW-8cbd4a7cf9df437a",
      "station": 1,
      "kind": "uplift",
      "title": "按原文位置的补充，可以选几项",
      "allow_delegate": false,
      "selected": null,
      "delegated": false,
      "status": "open",
      "declined": false,
      "count": 3,
      "expect": null,
      "replaces": null,
      "replaced_by": null,
      "selection": null,
      "merged_item": null,
      "merged_version_id": null,
      "drafted_by": "host",
      "multiple": true,
      "max_select": 3,
      "selected_items": [],
      "merged_items": []
    },
    "options": [
      {
        "n": 1,
        "name": "位置1",
        "ids": [
          "OPT-05002f554e6d4ea9",
          "OPT-485a2fec13104e16"
        ]
      },
      {
        "n": 2,
        "name": "位置2",
        "ids": [
          "OPT-82e8d42d86fd4207"
        ]
      }
    ],
    "extra_ids": [],
    "next_action": "这一组已经显示在网页的这一站上，等本人选：本人在网页上点选，或在对话里说了选哪个后用 candidates select --group CAND-d1d3e3d54a2f402d --item <候选ID> [--item <候选ID> ...]（这一组可以一次选几个） --quote \"<本人原话>\" 记下。不要替本人选。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 22,
    "committed_revision": 23,
    "state_hash": "efc1805d20ec41e867c8db9b279b60c083e25a6fa4c064eede611205b63ac3ee",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:51.799913+00:00"
  }
}
```

### 4.5 本人一次选两项

`--item` 写两次。

```bash
"$PY" -B -X utf8 "$WB" candidates select --group CAND-d1d3e3d54a2f402d --item OPT-05002f554e6d4ea9 --item OPT-82e8d42d86fd4207 --quote 第1只要理性金句，第2要，口语一点 --workspace "$W" --expected-revision 23
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-d1d3e3d54a2f402d",
    "flow_id": "FLOW-8cbd4a7cf9df437a",
    "station": 1,
    "selected": "OPT-05002f554e6d4ea9",
    "delegated": false,
    "declined": false,
    "label": "理性金句、感性金句",
    "confirmation_turn_id": "TURN-72a70d8aa4474c28",
    "by_rhythm": false,
    "flow_waiting": false,
    "selected_items": [
      "OPT-05002f554e6d4ea9",
      "OPT-82e8d42d86fd4207"
    ],
    "raw_file": "raw/TURN-72a70d8aa4474c28.json",
    "group": {
      "id": "CAND-d1d3e3d54a2f402d",
      "flow_id": "FLOW-8cbd4a7cf9df437a",
      "station": 1,
      "kind": "uplift",
      "title": "按原文位置的补充，可以选几项",
      "allow_delegate": false,
      "selected": "OPT-05002f554e6d4ea9",
      "delegated": false,
      "status": "selected",
      "declined": false,
      "count": 3,
      "expect": null,
      "replaces": null,
      "replaced_by": null,
      "selection": {
        "label": "理性金句、感性金句",
        "confirmation_ref": "TURN-72a70d8aa4474c28",
        "confirmed_by": "第1只要理性金句，第2要，口语一点",
        "confirmed_via": "chat",
        "selected_at": "2026-11-25T07:31:52.165089+00:00",
        "by_rhythm": false
      },
      "merged_item": null,
      "merged_version_id": null,
      "drafted_by": "host",
      "multiple": true,
      "max_select": 3,
      "selected_items": [
        "OPT-05002f554e6d4ea9",
        "OPT-82e8d42d86fd4207"
      ],
      "merged_items": []
    },
    "confirmed_via": "chat",
    "readback": {
      "saved": true,
      "status": "selected",
      "confirmed_by": "第1只要理性金句，第2要，口语一点",
      "confirmed_via": "chat",
      "raw_file_matches": true,
      "revision": 24
    },
    "next_action": "照这个选择合稿：稿件用 workflow add-version 存，然后 candidates merge --group CAND-d1d3e3d54a2f402d（本人选了几个：默认全部合进去；只合其中一部分时用 --item 逐个写明，只能是本人选的），再 flow advance 或 flow end。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 23,
    "committed_revision": 24,
    "state_hash": "9f62e234f759150f05f29e4ac40e0b8f8ee9275bf4bf6bcc30bada28a679e433",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:52.236662+00:00"
  }
}
```

### 4.6 读回选了哪些

```bash
"$PY" -B -X utf8 "$WB" candidates show --id CAND-d1d3e3d54a2f402d --workspace "$W"
```

退出码 0，stdout：
```json
{
  "group": {
    "id": "CAND-d1d3e3d54a2f402d",
    "flow_id": "FLOW-8cbd4a7cf9df437a",
    "station": 1,
    "kind": "uplift",
    "title": "按原文位置的补充，可以选几项",
    "columns": [
      {
        "key": "text",
        "label": "补充"
      }
    ],
    "sections": [
      {
        "n": 1,
        "name": "位置1",
        "category": null,
        "lead": [
          {
            "label": "在这句之后",
            "text": "占位原句一"
          }
        ],
        "items": [
          {
            "id": "OPT-05002f554e6d4ea9",
            "fields": {
              "text": "占位理性金句"
            },
            "kept": false,
            "rows": [],
            "name": "理性金句",
            "lead": [],
            "method_set": null
          },
          {
            "id": "OPT-485a2fec13104e16",
            "fields": {
              "text": "占位理论拔高"
            },
            "kept": false,
            "rows": [],
            "name": "理论拔高",
            "lead": [],
            "method_set": null
          }
        ]
      },
      {
        "n": 2,
        "name": "位置2",
        "category": null,
        "lead": [
          {
            "label": "在这句之后",
            "text": "占位原句二"
          }
        ],
        "items": [
          {
            "id": "OPT-82e8d42d86fd4207",
            "fields": {
              "text": "占位感性金句"
            },
            "kept": false,
            "rows": [],
            "name": "感性金句",
            "lead": [],
            "method_set": null
          }
        ]
      }
    ],
    "extras": [],
    "allow_delegate": false,
    "selected": "OPT-05002f554e6d4ea9",
    "delegated": false,
    "status": "selected",
    "declined": false,
    "row_columns": [],
    "count": 3,
    "kept_count": 0,
    "expect": null,
    "replaces": null,
    "replaced_by": null,
    "selection": {
      "label": "理性金句、感性金句",
      "confirmation_ref": "TURN-72a70d8aa4474c28",
      "confirmed_by": "第1只要理性金句，第2要，口语一点",
      "confirmed_via": "chat",
      "selected_at": "2026-11-25T07:31:52.165089+00:00",
      "by_rhythm": false
    },
    "merged_item": null,
    "merged_version_id": null,
    "created_at": "2026-11-25T07:31:51.689082+00:00",
    "drafted_by": "host",
    "note": "候选是宿主生成的草稿，不是本人原话，也不能当本人事实的来源；选定的那个合进稿件后，稿件照常过质量门禁和本人审阅。",
    "multiple": true,
    "max_select": 3,
    "selected_items": [
      "OPT-05002f554e6d4ea9",
      "OPT-82e8d42d86fd4207"
    ],
    "merged_items": [],
    "method_sets": []
  }
}
```

### 4.7 建 content_uplift 任务

这个任务类型不需要简报。

输入 `task-content_uplift.json`：
```json
{
  "task_type": "content_uplift",
  "mode": null,
  "platform": "xhs",
  "purpose": "trust"
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow start --input "$IN/task-content_uplift.json" --workspace "$W" --expected-revision 24
```

退出码 0，stdout：
```json
{
  "result": {
    "id": "TASK-0b158a2bbc7449b1",
    "content_id": "CONTENT-f7d9016a60cb4ab2",
    "task_type": "content_uplift",
    "mode": null,
    "platform": "xhs",
    "purpose": "trust",
    "state": "collecting",
    "source_profile_revision": 0,
    "positioning_id": null,
    "selected_refs": {
      "topic_id": null,
      "hook_id": null,
      "positioning_id": null,
      "brief_version_id": null
    },
    "brief_ref": null,
    "versions": [],
    "topics": [],
    "hooks": [],
    "briefs": [],
    "requires_revalidation": false,
    "quality_state": "not_checked",
    "selected_version": null,
    "published_version": null,
    "extensions": {},
    "platform_profile_id": null
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 24,
    "committed_revision": 25,
    "state_hash": "584f86ba6e2e1ac6bba1a9dc1a7566814b66a3aa6fafdd0f89cd4aa8e8136f74",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:52.848055+00:00"
  }
}
```

### 4.8 存整合后的完整稿

输入 `uplift-version.json`：
```json
{
  "text": "合成：关店前最后一杯，我做给了自己。给客人做了一整天，最后这杯的温度，终于留给了自己。",
  "claims": []
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow add-version --task-id TASK-0b158a2bbc7449b1 --input "$IN/uplift-version.json" --workspace "$W" --expected-revision 25
```

退出码 0，stdout：
```json
{
  "result": {
    "version_id": "V-87f5762536aa45c4",
    "validation": {
      "status": "needs_semantic_review",
      "blockers": [],
      "warnings": [
        "尚无逐句声明清单；需要宿主检查事实覆盖，不能由空清单推定无事实",
        "没有声明清单，天机列不出稿子里哪几处经历档案里没有；为表达设计的经历请按 personal_fact、不带证据写进 claims"
      ],
      "duration": {
        "chinese_characters": 37,
        "english_words": 0,
        "digit_units": 0,
        "spoken_units": 37,
        "estimated_seconds": 17.25,
        "range_seconds": [
          16.222,
          18.571
        ],
        "measured_seconds": null,
        "target_seconds": null,
        "exceeds_target": false,
        "budget_units": null,
        "assumption": "汉字/英语单词/逐位数字各一单位；忽略方括号舞台说明；字幕不重复计数。数字实际读法与用户试读优先。",
        "next_action": "用户试读复核"
      },
      "shot_timing": {
        "total_seconds": 0,
        "measured": false
      },
      "semantic_review_required": true,
      "limitations": "哈希与字段通过不证明陈述真实；语义检查可能漏检，保留用户审阅",
      "experience_check": "remind",
      "experience_reminders": [],
      "reminder_note": "这几处经历在档案里没有：为表达设计的可以留着，本人看一眼即可；它们不写回档案当事实。当真实证明用的效果、客户反馈、数据和资历仍然要有依据。"
    }
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 25,
    "committed_revision": 26,
    "state_hash": "75fddc0e14a21f3e15873c56c6d4bb6e1e5d19d13a7890b3d38afc4a4b15162e",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:53.270815+00:00"
  }
}
```

### 4.9 合稿（默认合进选的两项）

```bash
"$PY" -B -X utf8 "$WB" candidates merge --group CAND-d1d3e3d54a2f402d --version-id V-87f5762536aa45c4 --workspace "$W" --expected-revision 26
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-d1d3e3d54a2f402d",
    "status": "merged",
    "merged_item": "OPT-05002f554e6d4ea9",
    "label": "理性金句、感性金句",
    "delegated": false,
    "version_id": "V-87f5762536aa45c4",
    "merged_items": [
      "OPT-05002f554e6d4ea9",
      "OPT-82e8d42d86fd4207"
    ]
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 26,
    "committed_revision": 27,
    "state_hash": "f08e351a6d92ade97ed832793d9c1605d8ba9407af20413c10571a5753533a4b",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:53.683660+00:00"
  }
}
```

## 五、Vlog设计（做到分镜和参考音乐）

### 5.1 context 取方法卡

```bash
"$PY" -B -X utf8 "$WB" context --platform douyin --purpose trust --task-type vlog_design --workspace "$W"
```

退出码 0，stdout：
```json
{
  "learner_id": "learner-9c443d09c0ae4695",
  "revision": 27,
  "profile_revision": 0,
  "synthetic": true,
  "active_positioning": null,
  "task": null,
  "facts": [],
  "active_preferences": [],
  "source_weights": {
    "ai_suggestion": 0.2,
    "knowledge": 0.55,
    "personal": 0.25
  },
  "degraded": true,
  "omitted_count": 0,
  "platform_profile": {
    "status": "missing",
    "platform": "抖音",
    "next_action": "抖音还没有本人确认的平台档案。先运行 platform init --platform 抖音 取建档问题和建议默认值，逐个问过本人后 platform save；本人说先不建也可以继续写，但要说明这篇没有平台档案可继承"
  },
  "platform_materials": {
    "platform": "抖音",
    "preferences": [],
    "saves": [],
    "learnings": [],
    "counts": {
      "preferences": 0,
      "saves": 0,
      "learnings": 0
    },
    "pointers_only": true
  },
  "method_cards": [
    {
      "source_id": "M10-01",
      "heading": "一、Vlog设计怎么用",
      "document_id": "M10",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M10-02",
      "heading": "二、入口分流与方向形成",
      "document_id": "M10",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M10-03",
      "heading": "三、人物暗线与整体感觉",
      "document_id": "M10",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M10-04",
      "heading": "四、每套50个候选，选出15个完整场景",
      "document_id": "M10",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M10-05",
      "heading": "五、三套之间的差异与大纲交付",
      "document_id": "M10",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    }
  ],
  "knowledge": {
    "task_type": "vlog_design",
    "status": "generic_fallback",
    "cards_are_evidence": false,
    "platform_route": {
      "platform": "抖音",
      "documents": [
        "M04",
        "M05"
      ],
      "borrowed_from": null,
      "note": "",
      "source": "default"
    },
    "next_action": "方法卡只有标题和ID，正文未读。写稿前先运行 knowledge bundle --task-type vlog_design --platform douyin --purpose trust，需要的卡用 knowledge read 实际读取；确实没有适用方法时向用户说明原因，不能跳过知识库直接写"
  },
  "inbox": {
    "pending_count": 0,
    "items": []
  },
  "flows": {
    "active_count": 2,
    "items": [
      {
        "id": "FLOW-8cbd4a7cf9df437a",
        "module": "uplift",
        "title": "合成：关店那篇补金句",
        "rhythm": "step",
        "current": 1,
        "total": 2,
        "station": "补充建议",
        "waiting": false,
        "open_groups": [],
        "to_merge": [],
        "updated_at": "2026-11-25T07:31:53.603208+00:00",
        "next_action": "接着做第1站“补充建议”：做完 flow save-station 存成果，给本人看过再 flow advance 到下一站"
      },
      {
        "id": "FLOW-a342e3cc2784418b",
        "module": "situation",
        "title": "合成：涨价那段口播放进情境里",
        "rhythm": "step",
        "current": 1,
        "total": 2,
        "station": "四个情境与比较",
        "waiting": false,
        "open_groups": [],
        "to_merge": [],
        "updated_at": "2026-11-25T07:31:50.379348+00:00",
        "next_action": "接着做第1站“四个情境与比较”：做完 flow save-station 存成果，给本人看过再 flow advance 到下一站"
      }
    ],
    "next_action": "有进行中的流程：同一件事接着做，不重复开；flow show --id <FLOW-ID> 读各站已经存下的成果"
  }
}
```

### 5.2 knowledge read 读四列分镜

```bash
"$PY" -B -X utf8 "$WB" knowledge read --source-id M10-06 --locator 六、选套后的四列分镜 --used-for 走查：分镜写法 --workspace "$W" --expected-revision 27
```

退出码 0，stdout：
```json
{
  "result": {
    "evidence_id": "E-b4a483b3b4514e9f",
    "source_type": "method",
    "source_id": "M10-06",
    "snapshot_ref": "evidence/E-b4a483b3b4514e9f.txt",
    "locator": "六、选套后的四列分镜",
    "excerpt": "## 六、选套后的四列分镜\n\n为所选一套的全部15个场景出分镜，按场景分组，场景标题放在表外（可保留原编号），不能只做前几场示意。表格严格只有四列：行动｜景别｜视角｜语言。不加序号、时长、运镜、声音、台词、字幕、道具、情绪、拍摄说明这些列，也不改个名字塞进格子里。\n\n- 行动：一个行动可以拆2—3镜，不机械凑满；一个场景可以有多个行动；镜头数量按实际确认的分镜，不改变15场的计数。保住原来的行动，不换成更容易拍或画的动作；手和物的接触、人物朝向和眼神方向前后连贯；手机机位要在现场够得着。\n- 景别：按实际构图填，例如全景、中景、近景、特写；全景要看得清完整人物和环境关系，特写让关键局部占主要画幅；不为变化而机械轮换。\n- 视角：只能填“客观”或“主观”。客观是从旁观位置看人物；主观是人物当时眼里看到的，比如自己的手从画框边进来。俯拍、高机位、手部特写都不自动等于主观。\n- 语言：表头只写“语言”，不加括号说明。承接大纲的OS，写贴着眼前具体对象的感受、偏好或吐槽；可以填“—”或留空，一句话可以覆盖连续几个镜头，不要求一镜一句。不标字幕、旁白、口播，不替本人选使用方式，不写解释人物心理的话，不为语言另开确认环节。这些是拍前创作的句子，不能称为现场原话；只整理已拍素材时以实际素材为准，缺了不补造。\n\n自拟格式示例（一个场景内）：\n\n| 行动 | 景别 | 视角 | 语言 |\n|---|---|---|---|\n| 坐到台阶上，把纸袋放在膝盖上 | 全景 | 客观 | — |\n| 撕开可颂，碎屑掉在围裙上 | 特写 | 主观 | 黄油味还在。 |\n\n分镜和参考音乐交付后一起问要不要改；改完再确认。",
    "content_hash": "c2276554aab3fdea2236e8814135d2558e0c79016c20da59f5dec2b4306bfaab",
    "accessed_at": "2026-11-25T07:31:54.206666+00:00",
    "access_mode": "local",
    "verification_state": "verified_local",
    "permitted_uses": [
      "analysis",
      "public_content",
      "personalization"
    ],
    "used_for": "走查：分镜写法",
    "receipt_ref": "receipts/read-E-b4a483b3b4514e9f.json",
    "origin": null,
    "published_at": null,
    "source_version": "1.0",
    "low_trust": true,
    "extensions": {}
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 27,
    "committed_revision": 28,
    "state_hash": "3495bdaa97be6a1c8f9befddcb9b56dc3fdb3ae305c2f2f5cc11bf72a8cda1ca",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:54.297591+00:00"
  }
}
```

### 5.3 开流程（四站照方法目录）

```bash
"$PY" -B -X utf8 "$WB" flow start --module vlog --title "合成：周一闭店日的 Vlog" --workspace "$W" --expected-revision 28
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-b9a0adde8fa74bcb",
    "module": "vlog",
    "rhythm": "step",
    "total": 4,
    "flow": {
      "id": "FLOW-b9a0adde8fa74bcb",
      "module": "vlog",
      "title": "合成：周一闭店日的 Vlog",
      "rhythm": "step",
      "current": 1,
      "updated_at": "2026-11-25T07:31:54.646736+00:00",
      "stations": [
        {
          "n": 1,
          "name": "说想法",
          "state": "current",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        },
        {
          "n": 2,
          "name": "三套里选一套",
          "state": "pending",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        },
        {
          "n": 3,
          "name": "分镜和 10 首参考音乐",
          "state": "pending",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        },
        {
          "n": 4,
          "name": "定画幅，出故事板",
          "state": "pending",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        }
      ],
      "total": 4,
      "waiting": false,
      "state": "active",
      "module_name": "Vlog设计",
      "task_id": null,
      "version_ids": [],
      "rhythm_ref": null,
      "created_at": "2026-11-25T07:31:54.646736+00:00",
      "ended_at": null,
      "drafted_by": "host",
      "note": "流程里每一站的成果是宿主生成的草稿，不是本人原话，也不能当本人事实的来源。"
    },
    "readback": {
      "saved": true,
      "revision": 29
    },
    "next_action": "按第1站「说想法」做；做完用 flow save-station --id FLOW-b9a0adde8fa74bcb --station 1 --input <blocks.json> 存成果，给本人看过再 flow advance；要本人拿主意的地方先停下（出候选用 candidates save，别的用 flow wait）。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 28,
    "committed_revision": 29,
    "state_hash": "a51f8419f41e0b16137ab3b09af33a20e0c515e941b8d4bcc9ed80c1a999a5d7",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:54.733199+00:00"
  }
}
```

### 5.4 第1站：记下本人想拍的事

输入 `vlog-1.json`：
```json
{
  "blocks": [
    {
      "type": "items",
      "items": [
        {
          "label": "你想拍的",
          "text": "占位：周一闭店那天"
        },
        {
          "label": "想体现的特点",
          "text": "占位：爱较真"
        }
      ]
    }
  ]
}
```

```bash
"$PY" -B -X utf8 "$WB" flow save-station --id FLOW-b9a0adde8fa74bcb --station 1 --input "$IN/vlog-1.json" --workspace "$W" --expected-revision 29
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-b9a0adde8fa74bcb",
    "station": 1,
    "station_name": "说想法",
    "result_id": "RES-79acfd477b724989",
    "version": 1,
    "blocks": 1,
    "drafted_by": "host"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 29,
    "committed_revision": 30,
    "state_hash": "4af6b4237164373d3767d9deb8477771449bd4007895dda2523ad1ffbf6069be",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:55.220952+00:00"
  }
}
```

### 5.5 到第2站

```bash
"$PY" -B -X utf8 "$WB" flow advance --id FLOW-b9a0adde8fa74bcb --workspace "$W" --expected-revision 30
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-b9a0adde8fa74bcb",
    "current": 2,
    "previous": 1,
    "total": 4,
    "station_name": "三套里选一套",
    "waiting": false
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 30,
    "committed_revision": 31,
    "state_hash": "7f23366cd73b2a440d1a8c7e81d615266b383edc79cb2381235e530818547a90",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:55.659218+00:00"
  }
}
```

### 5.6 存三套方案（每套15场）

输入 `vlog-sets.json`：
```json
{
  "kind": "vlog_sets",
  "title": "三套方案，选一整套",
  "allow_delegate": false,
  "row_columns": [
    "场景",
    "具体内容与行动",
    "内心OS"
  ],
  "sections": [
    {
      "n": 1,
      "name": "三套方案",
      "items": [
        {
          "name": "第1套",
          "lead": [
            {
              "label": "方向依据",
              "text": "占位依据"
            },
            {
              "label": "人物暗线",
              "text": "占位暗线"
            },
            {
              "label": "整体感觉",
              "text": "占位感觉"
            }
          ],
          "rows": [
            [
              "占位场景1",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景2",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景3",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景4",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景5",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景6",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景7",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景8",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景9",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景10",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景11",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景12",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景13",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景14",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景15",
              "占位内容与行动",
              "—"
            ]
          ]
        },
        {
          "name": "第2套",
          "lead": [
            {
              "label": "方向依据",
              "text": "占位依据"
            },
            {
              "label": "人物暗线",
              "text": "占位暗线"
            },
            {
              "label": "整体感觉",
              "text": "占位感觉"
            }
          ],
          "rows": [
            [
              "占位场景1",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景2",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景3",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景4",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景5",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景6",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景7",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景8",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景9",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景10",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景11",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景12",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景13",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景14",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景15",
              "占位内容与行动",
              "—"
            ]
          ]
        },
        {
          "name": "第3套",
          "lead": [
            {
              "label": "方向依据",
              "text": "占位依据"
            },
            {
              "label": "人物暗线",
              "text": "占位暗线"
            },
            {
              "label": "整体感觉",
              "text": "占位感觉"
            }
          ],
          "rows": [
            [
              "占位场景1",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景2",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景3",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景4",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景5",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景6",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景7",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景8",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景9",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景10",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景11",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景12",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景13",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景14",
              "占位内容与行动",
              "—"
            ],
            [
              "占位场景15",
              "占位内容与行动",
              "—"
            ]
          ]
        }
      ]
    }
  ],
  "expect": {
    "total": 3
  }
}
```

```bash
"$PY" -B -X utf8 "$WB" candidates save --flow FLOW-b9a0adde8fa74bcb --input "$IN/vlog-sets.json" --workspace "$W" --expected-revision 31
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-3b47dd5e8ca84e4f",
    "flow_id": "FLOW-b9a0adde8fa74bcb",
    "station": 2,
    "kind": "vlog_sets",
    "sections": 1,
    "items": 3,
    "extras": 0,
    "replaces": null,
    "flow_waiting": true,
    "drafted_by": "host",
    "group": {
      "id": "CAND-3b47dd5e8ca84e4f",
      "flow_id": "FLOW-b9a0adde8fa74bcb",
      "station": 2,
      "kind": "vlog_sets",
      "title": "三套方案，选一整套",
      "allow_delegate": false,
      "selected": null,
      "delegated": false,
      "status": "open",
      "declined": false,
      "count": 3,
      "expect": {
        "total": 3
      },
      "replaces": null,
      "replaced_by": null,
      "selection": null,
      "merged_item": null,
      "merged_version_id": null,
      "drafted_by": "host",
      "multiple": false,
      "max_select": null,
      "selected_items": [],
      "merged_items": []
    },
    "options": [
      {
        "n": 1,
        "name": "三套方案",
        "ids": [
          "OPT-4355ddd20d6e41e7",
          "OPT-404a29e5abbb4f71",
          "OPT-8ca6736bfca441f6"
        ]
      }
    ],
    "extra_ids": [],
    "next_action": "这一组已经显示在网页的这一站上，等本人选：本人在网页上点选，或在对话里说了选哪个后用 candidates select --group CAND-3b47dd5e8ca84e4f --item <候选ID> --quote \"<本人原话>\" 记下。不要替本人选。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 31,
    "committed_revision": 32,
    "state_hash": "f2b32a6f6a22e5d48c0188c017318ba716a4e818c41e4fcd986dfb6cc4f2d940",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:56.108298+00:00"
  }
}
```

### 5.7 本人选第2套

```bash
"$PY" -B -X utf8 "$WB" candidates select --group CAND-3b47dd5e8ca84e4f --item OPT-404a29e5abbb4f71 --quote 选第二套 --workspace "$W" --expected-revision 32
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-3b47dd5e8ca84e4f",
    "flow_id": "FLOW-b9a0adde8fa74bcb",
    "station": 2,
    "selected": "OPT-404a29e5abbb4f71",
    "delegated": false,
    "declined": false,
    "label": "第2套",
    "confirmation_turn_id": "TURN-5324c8cf35e445a3",
    "by_rhythm": false,
    "flow_waiting": false,
    "raw_file": "raw/TURN-5324c8cf35e445a3.json",
    "group": {
      "id": "CAND-3b47dd5e8ca84e4f",
      "flow_id": "FLOW-b9a0adde8fa74bcb",
      "station": 2,
      "kind": "vlog_sets",
      "title": "三套方案，选一整套",
      "allow_delegate": false,
      "selected": "OPT-404a29e5abbb4f71",
      "delegated": false,
      "status": "selected",
      "declined": false,
      "count": 3,
      "expect": {
        "total": 3
      },
      "replaces": null,
      "replaced_by": null,
      "selection": {
        "label": "第2套",
        "confirmation_ref": "TURN-5324c8cf35e445a3",
        "confirmed_by": "选第二套",
        "confirmed_via": "chat",
        "selected_at": "2026-11-25T07:31:56.538834+00:00",
        "by_rhythm": false
      },
      "merged_item": null,
      "merged_version_id": null,
      "drafted_by": "host",
      "multiple": false,
      "max_select": null,
      "selected_items": [
        "OPT-404a29e5abbb4f71"
      ],
      "merged_items": []
    },
    "confirmed_via": "chat",
    "readback": {
      "saved": true,
      "status": "selected",
      "confirmed_by": "选第二套",
      "confirmed_via": "chat",
      "raw_file_matches": true,
      "revision": 33
    },
    "next_action": "照这个选择合稿：稿件用 workflow add-version 存，然后 candidates merge --group CAND-3b47dd5e8ca84e4f，再 flow advance 或 flow end。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 32,
    "committed_revision": 33,
    "state_hash": "2ad2a5931162365459c19d6eb305d5485360beb5369189319c48985bbf8579f9",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:56.635835+00:00"
  }
}
```

### 5.8 合稿标记

```bash
"$PY" -B -X utf8 "$WB" candidates merge --group CAND-3b47dd5e8ca84e4f --workspace "$W" --expected-revision 33
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-3b47dd5e8ca84e4f",
    "status": "merged",
    "merged_item": "OPT-404a29e5abbb4f71",
    "label": "第2套",
    "delegated": false,
    "version_id": null
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 33,
    "committed_revision": 34,
    "state_hash": "2cc63b5d7a122296ff6068ecbd313b5c08f27107885b0f00586601a9e95a74b2",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:57.156558+00:00"
  }
}
```

### 5.9 到第3站

```bash
"$PY" -B -X utf8 "$WB" flow advance --id FLOW-b9a0adde8fa74bcb --workspace "$W" --expected-revision 34
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-b9a0adde8fa74bcb",
    "current": 3,
    "previous": 2,
    "total": 4,
    "station_name": "分镜和 10 首参考音乐",
    "waiting": false
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 34,
    "committed_revision": 35,
    "state_hash": "7ba1d1c90f4b6d9d88270e7206754b14c9467bed119da275ad2a3f66649b414e",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:57.617242+00:00"
  }
}
```

### 5.10 第3站：15场分镜和参考音乐块

走查没有联网能力，参考音乐块如实写明未核验，不编曲目和链接。

输入 `vlog-3.json`：
```json
{
  "blocks": [
    {
      "type": "table",
      "title": "第 1 场 · 占位场景1",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 2 场 · 占位场景2",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 3 场 · 占位场景3",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 4 场 · 占位场景4",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 5 场 · 占位场景5",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 6 场 · 占位场景6",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 7 场 · 占位场景7",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 8 场 · 占位场景8",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 9 场 · 占位场景9",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 10 场 · 占位场景10",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 11 场 · 占位场景11",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 12 场 · 占位场景12",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 13 场 · 占位场景13",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 14 场 · 占位场景14",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "table",
      "title": "第 15 场 · 占位场景15",
      "columns": [
        "行动",
        "景别",
        "视角",
        "语言"
      ],
      "rows": [
        [
          "占位行动一",
          "全景",
          "客观",
          "—"
        ],
        [
          "占位行动二",
          "特写",
          "主观",
          "占位感受"
        ]
      ]
    },
    {
      "type": "links",
      "title": "参考音乐",
      "note": "走查环境没有联网核验，曲目一首都不列；真实使用时只列核验过的曲目和链接",
      "items": [
        {
          "title": "（待核验，未列曲目）",
          "note": "宿主没有联网能力时如实说明，不编"
        }
      ]
    }
  ]
}
```

```bash
"$PY" -B -X utf8 "$WB" flow save-station --id FLOW-b9a0adde8fa74bcb --station 3 --input "$IN/vlog-3.json" --workspace "$W" --expected-revision 35
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-b9a0adde8fa74bcb",
    "station": 3,
    "station_name": "分镜和 10 首参考音乐",
    "result_id": "RES-6d97024bb5e54eb2",
    "version": 1,
    "blocks": 16,
    "drafted_by": "host"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 35,
    "committed_revision": 36,
    "state_hash": "d2b4c571b7d304e994f769ef694e6d67e1b325c872709acb510a47ee4f6bd512",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:58.087141+00:00"
  }
}
```

### 5.11 等本人看分镜

```bash
"$PY" -B -X utf8 "$WB" flow wait --id FLOW-b9a0adde8fa74bcb --workspace "$W" --expected-revision 36
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-b9a0adde8fa74bcb",
    "current": 3,
    "waiting": true
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 36,
    "committed_revision": 37,
    "state_hash": "e9d4453a8ae8606e391fd63c13fde3b37c5a192adbbe25326e89898a73b9169b",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:58.554282+00:00"
  }
}
```

### 5.12 建 vlog_design 任务

这个任务类型不需要简报。

输入 `task-vlog_design.json`：
```json
{
  "task_type": "vlog_design",
  "mode": null,
  "platform": "douyin",
  "purpose": "trust"
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow start --input "$IN/task-vlog_design.json" --workspace "$W" --expected-revision 37
```

退出码 0，stdout：
```json
{
  "result": {
    "id": "TASK-5674fe604eb64344",
    "content_id": "CONTENT-09c5b2ac9a1a4174",
    "task_type": "vlog_design",
    "mode": null,
    "platform": "douyin",
    "purpose": "trust",
    "state": "collecting",
    "source_profile_revision": 0,
    "positioning_id": null,
    "selected_refs": {
      "topic_id": null,
      "hook_id": null,
      "positioning_id": null,
      "brief_version_id": null
    },
    "brief_ref": null,
    "versions": [],
    "topics": [],
    "hooks": [],
    "briefs": [],
    "requires_revalidation": false,
    "quality_state": "not_checked",
    "selected_version": null,
    "published_version": null,
    "extensions": {},
    "platform_profile_id": null
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 37,
    "committed_revision": 38,
    "state_hash": "dc13b4ee1121cdb3575d4b9e7cf8079c84495ff98860edc8fb65983f31aae205",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:59.030556+00:00"
  }
}
```

### 5.13 把分镜整理成文字存一版

输入 `vlog-version.json`：
```json
{
  "text": "合成分镜整理：第1场 占位场景1……我每周一都会去河边那家旧书店坐一下午。",
  "claims": [
    {
      "id": "C-vlog-story",
      "version_id": "pending",
      "text_span": "我每周一都会去河边那家旧书店坐一下午",
      "claim_type": "personal_fact",
      "evidence_refs": [],
      "support_status": "unsupported",
      "review_note": "为表达设计，档案里没有"
    }
  ]
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow add-version --task-id TASK-5674fe604eb64344 --input "$IN/vlog-version.json" --workspace "$W" --expected-revision 38
```

退出码 0，stdout：
```json
{
  "result": {
    "version_id": "V-89102f7217334675",
    "validation": {
      "status": "needs_semantic_review",
      "blockers": [],
      "warnings": [],
      "duration": {
        "chinese_characters": 30,
        "english_words": 0,
        "digit_units": 2,
        "spoken_units": 32,
        "estimated_seconds": 16.0,
        "range_seconds": [
          15.111,
          17.143
        ],
        "measured_seconds": null,
        "target_seconds": null,
        "exceeds_target": false,
        "budget_units": null,
        "assumption": "汉字/英语单词/逐位数字各一单位；忽略方括号舞台说明；字幕不重复计数。数字实际读法与用户试读优先。",
        "next_action": "用户试读复核"
      },
      "shot_timing": {
        "total_seconds": 0,
        "measured": false
      },
      "semantic_review_required": true,
      "limitations": "哈希与字段通过不证明陈述真实；语义检查可能漏检，保留用户审阅",
      "experience_check": "remind",
      "experience_reminders": [
        {
          "claim_id": "C-vlog-story",
          "text_span": "我每周一都会去河边那家旧书店坐一下午"
        }
      ],
      "reminder_note": "这几处经历在档案里没有：为表达设计的可以留着，本人看一眼即可；它们不写回档案当事实。当真实证明用的效果、客户反馈、数据和资历仍然要有依据。"
    }
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 38,
    "committed_revision": 39,
    "state_hash": "b7dfa0bb96784f5ccd68870288baf0a5f25b677fe69f56324fc4ca3f76e3e69b",
    "readback_ok": true,
    "created_at": "2026-11-25T07:31:59.529429+00:00"
  }
}
```

### 5.14 关联任务和版本

```bash
"$PY" -B -X utf8 "$WB" flow link --id FLOW-b9a0adde8fa74bcb --task-id TASK-5674fe604eb64344 --version-id V-89102f7217334675 --workspace "$W" --expected-revision 39
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-b9a0adde8fa74bcb",
    "task_id": "TASK-5674fe604eb64344",
    "version_ids": [
      "V-89102f7217334675"
    ]
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 39,
    "committed_revision": 40,
    "state_hash": "b0b313147a30430aa975f85e0b72966037e1c0196afd488d09532f44a151b865",
    "readback_ok": true,
    "created_at": "2026-11-25T07:32:00.027009+00:00"
  }
}
```

## 六、钩子：两套各半

### 6.1 context 取钩子方法卡

M11-01、M03-08、M04-04 排在最前。

```bash
"$PY" -B -X utf8 "$WB" context --platform douyin --purpose trust --task-type hooks --workspace "$W"
```

退出码 0，stdout：
```json
{
  "learner_id": "learner-9c443d09c0ae4695",
  "revision": 40,
  "profile_revision": 0,
  "synthetic": true,
  "active_positioning": null,
  "task": null,
  "facts": [],
  "active_preferences": [],
  "source_weights": {
    "ai_suggestion": 0.2,
    "knowledge": 0.55,
    "personal": 0.25
  },
  "degraded": true,
  "omitted_count": 0,
  "platform_profile": {
    "status": "missing",
    "platform": "抖音",
    "next_action": "抖音还没有本人确认的平台档案。先运行 platform init --platform 抖音 取建档问题和建议默认值，逐个问过本人后 platform save；本人说先不建也可以继续写，但要说明这篇没有平台档案可继承"
  },
  "platform_materials": {
    "platform": "抖音",
    "preferences": [],
    "saves": [],
    "learnings": [],
    "counts": {
      "preferences": 0,
      "saves": 0,
      "learnings": 0
    },
    "pointers_only": true
  },
  "method_cards": [
    {
      "source_id": "M11-01",
      "heading": "一、开头十六法怎么用",
      "document_id": "M11",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M03-08",
      "heading": "八、开头与标题思路",
      "document_id": "M03",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "general"
    },
    {
      "source_id": "M04-04",
      "heading": "四、开头怎么写",
      "document_id": "M04",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "platform"
    },
    {
      "source_id": "M04-01",
      "heading": "一、一条视频先处理一个主要任务",
      "document_id": "M04",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "platform"
    },
    {
      "source_id": "M04-02",
      "heading": "二、五段式内容结构",
      "document_id": "M04",
      "score": 0,
      "applicability": "generic_fallback",
      "read": false,
      "route": "platform"
    }
  ],
  "knowledge": {
    "task_type": "hooks",
    "status": "generic_fallback",
    "cards_are_evidence": false,
    "platform_route": {
      "platform": "抖音",
      "documents": [
        "M04",
        "M05"
      ],
      "borrowed_from": null,
      "note": "",
      "source": "default"
    },
    "next_action": "方法卡只有标题和ID，正文未读。写稿前先运行 knowledge bundle --task-type hooks --platform douyin --purpose trust，需要的卡用 knowledge read 实际读取；确实没有适用方法时向用户说明原因，不能跳过知识库直接写"
  },
  "inbox": {
    "pending_count": 0,
    "items": []
  },
  "flows": {
    "active_count": 3,
    "items": [
      {
        "id": "FLOW-b9a0adde8fa74bcb",
        "module": "vlog",
        "title": "合成：周一闭店日的 Vlog",
        "rhythm": "step",
        "current": 3,
        "total": 4,
        "station": "分镜和 10 首参考音乐",
        "waiting": true,
        "open_groups": [],
        "to_merge": [],
        "updated_at": "2026-11-25T07:31:59.909264+00:00",
        "next_action": "停在第3站“分镜和 10 首参考音乐”等本人拿主意；本人回话后接着做，再 flow advance 到下一站"
      },
      {
        "id": "FLOW-8cbd4a7cf9df437a",
        "module": "uplift",
        "title": "合成：关店那篇补金句",
        "rhythm": "step",
        "current": 1,
        "total": 2,
        "station": "补充建议",
        "waiting": false,
        "open_groups": [],
        "to_merge": [],
        "updated_at": "2026-11-25T07:31:53.603208+00:00",
        "next_action": "接着做第1站“补充建议”：做完 flow save-station 存成果，给本人看过再 flow advance 到下一站"
      },
      {
        "id": "FLOW-a342e3cc2784418b",
        "module": "situation",
        "title": "合成：涨价那段口播放进情境里",
        "rhythm": "step",
        "current": 1,
        "total": 2,
        "station": "四个情境与比较",
        "waiting": false,
        "open_groups": [],
        "to_merge": [],
        "updated_at": "2026-11-25T07:31:50.379348+00:00",
        "next_action": "接着做第1站“四个情境与比较”：做完 flow save-station 存成果，给本人看过再 flow advance 到下一站"
      }
    ],
    "next_action": "有进行中的流程：同一件事接着做，不重复开；flow show --id <FLOW-ID> 读各站已经存下的成果"
  }
}
```

### 6.2 knowledge read 读十六法第5—8法

```bash
"$PY" -B -X utf8 "$WB" knowledge read --source-id M11-03 --locator 三、第5—8法 --used-for 走查：十六法那一半 --workspace "$W" --expected-revision 40
```

退出码 0，stdout：
```json
{
  "result": {
    "evidence_id": "E-0bbcf3705c354557",
    "source_type": "method",
    "source_id": "M11-03",
    "snapshot_ref": "evidence/E-0bbcf3705c354557.txt",
    "locator": "三、第5—8法",
    "excerpt": "## 三、第5—8法\n\n5．动物性本能\n用途：用食欲、声音、颜色、材质、触感、舒适、速度或危险感等感官和生理反应，先抓住瞬时注意。\n写法：用具体对象、动作和变化唤起感官反应，反应要由文字本身引出，不靠音效或画面才成立；不只说“很好吃”“很刺激”。描写声音属于文案内容，不等于给声音制作建议。\n示例：奶泡刚落进杯子那一下，滋的一声，你是不是已经闻到味儿了。\n\n6．围观与热闹\n用途：用多人聚集、共同反应、现场变化和公共事件，唤起“他们在干什么”“那边发生了什么”的围观心理。\n写法：交代哪些人聚在一起、围着什么、争论什么或对什么共同反应，让人想知道现场的结果；讨论、投票、协作、排队、挑战都行，不能只说“现场很热闹”。\n示例：今早五个老客人围在柜台前，为新价目表上那一块钱吵了十分钟。\n\n7．窥探\n用途：营造窥探的视角，让观众看见平时不公开、不让别人看的一面。\n写法：打开平时不公开的一面，并说清观众正在窥见什么：后台、内部过程、成本、失败记录、私人状态、内心念头或主动的自我暴露；不局限行业内幕，不能只喊“揭秘”。角色心理和私密情境可以设计，但尊重本人明确的披露限制，不冒充真实效果证明。\n示例：这是我算了三个晚上的成本表，最后一格，我一直没敢填。\n\n8．反常\n用途：打破观众对熟悉场景、身份、关系或行为的默认预期，引出“为什么会这样”。\n写法：先找到观众熟悉的常规（可以明说，也可以靠共同经验），再呈现具体的例外、倒置、错位、相反的动作或结果；没有共同预期就不构成反常，也不能只说“我不一样”。\n示例：涨价那天，我反而送了每位老客人一块饼干。",
    "content_hash": "3730d2ae02f67ea9a9c5f6cd908643713483fedb7dd4624703346b4ee54e63e3",
    "accessed_at": "2026-11-25T07:32:00.729586+00:00",
    "access_mode": "local",
    "verification_state": "verified_local",
    "permitted_uses": [
      "analysis",
      "public_content",
      "personalization"
    ],
    "used_for": "走查：十六法那一半",
    "receipt_ref": "receipts/read-E-0bbcf3705c354557.json",
    "origin": null,
    "published_at": null,
    "source_version": "1.0",
    "low_trust": true,
    "extensions": {}
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 40,
    "committed_revision": 41,
    "state_hash": "20837d497d0c5ae0d3c796c74de95beacb9005e392b08159e871cc3a8cef4bdd",
    "readback_ok": true,
    "created_at": "2026-11-25T07:32:00.855926+00:00"
  }
}
```

### 6.3 建 hooks 任务

这个任务类型不需要简报。

输入 `task-hooks.json`：
```json
{
  "task_type": "hooks",
  "mode": null,
  "platform": "douyin",
  "purpose": "trust"
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow start --input "$IN/task-hooks.json" --workspace "$W" --expected-revision 41
```

退出码 0，stdout：
```json
{
  "result": {
    "id": "TASK-044d25a08a9741ab",
    "content_id": "CONTENT-298192023b1d493d",
    "task_type": "hooks",
    "mode": null,
    "platform": "douyin",
    "purpose": "trust",
    "state": "collecting",
    "source_profile_revision": 0,
    "positioning_id": null,
    "selected_refs": {
      "topic_id": null,
      "hook_id": null,
      "positioning_id": null,
      "brief_version_id": null
    },
    "brief_ref": null,
    "versions": [],
    "topics": [],
    "hooks": [],
    "briefs": [],
    "requires_revalidation": false,
    "quality_state": "not_checked",
    "selected_version": null,
    "published_version": null,
    "extensions": {},
    "platform_profile_id": null
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 41,
    "committed_revision": 42,
    "state_hash": "c560da22ec6e25c7c46232de884dc7e840ae1ffe2ba934e62a347a416eb4e16c",
    "readback_ok": true,
    "created_at": "2026-11-25T07:32:01.383252+00:00"
  }
}
```

### 6.4 存选题

输入 `hooks-topics.json`：
```json
[
  {
    "id": "TOPIC-walk",
    "text": "合成选题：第一次给老客人涨价",
    "mechanism": "处境",
    "evidence_refs": [],
    "personal_refs": [],
    "scores": {
      "personal": 3,
      "knowledge": 3,
      "ai_suggestion": 3
    },
    "reasons": {
      "personal": "占位",
      "knowledge": "占位",
      "ai_suggestion": "占位"
    },
    "assumptions": [
      "占位"
    ],
    "tradeoff": "占位",
    "extensions": {}
  }
]
```

```bash
"$PY" -B -X utf8 "$WB" workflow options --task-id TASK-044d25a08a9741ab --stage topics --input "$IN/hooks-topics.json" --workspace "$W" --expected-revision 42
```

退出码 0，stdout：
```json
{
  "result": {
    "option_ids": [
      "TOPIC-walk"
    ],
    "ranking": [
      {
        "id": "TOPIC-walk",
        "score": 3.0,
        "meaning": "仅本轮适配排序，不是爆款概率"
      }
    ],
    "mechanism_count": 1,
    "semantic_diversity_review_required": true
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 42,
    "committed_revision": 43,
    "state_hash": "84e79f9a22dea4f37dd635de21e12e8caa16ccc556944b5890b4f687302695e9",
    "readback_ok": true,
    "created_at": "2026-11-25T07:32:01.910432+00:00"
  }
}
```

### 6.5 选题选定

```bash
"$PY" -B -X utf8 "$WB" workflow select --task-id TASK-044d25a08a9741ab --stage topic --option-id TOPIC-walk --workspace "$W" --expected-revision 43
```

退出码 0，stdout：
```json
{
  "result": {
    "task_id": "TASK-044d25a08a9741ab",
    "selected_refs": {
      "brief_version_id": null,
      "hook_id": null,
      "positioning_id": null,
      "topic_id": "TOPIC-walk"
    }
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 43,
    "committed_revision": 44,
    "state_hash": "f74a5fe8b1abe19f5e70dcd1db4ad6993ccc5604b34b2573b18cbc7ad4b46491",
    "readback_ok": true,
    "created_at": "2026-11-25T07:32:02.442438+00:00"
  }
}
```

### 6.6 存6个开头，声明两套各半

3个天机开头公式（tianji），3个开头十六法（sixteen）。

输入 `hooks-split.json`：
```json
{
  "rows": [
    {
      "id": "HOOK-1",
      "text": "合成开头1：占位",
      "mechanism": "问题型",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "tianji"
      }
    },
    {
      "id": "HOOK-2",
      "text": "合成开头2：占位",
      "mechanism": "场景型",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "tianji"
      }
    },
    {
      "id": "HOOK-3",
      "text": "合成开头3：占位",
      "mechanism": "选择型",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "tianji"
      }
    },
    {
      "id": "HOOK-4",
      "text": "合成开头4：占位",
      "mechanism": "反常",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "sixteen"
      }
    },
    {
      "id": "HOOK-5",
      "text": "合成开头5：占位",
      "mechanism": "情绪说破",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "sixteen"
      }
    },
    {
      "id": "HOOK-6",
      "text": "合成开头6：占位",
      "mechanism": "怀旧与失去",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "sixteen"
      }
    }
  ],
  "split_evenly": [
    "tianji",
    "sixteen"
  ]
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow options --task-id TASK-044d25a08a9741ab --stage hooks --input "$IN/hooks-split.json" --workspace "$W" --expected-revision 44
```

退出码 0，stdout：
```json
{
  "result": {
    "option_ids": [
      "HOOK-1",
      "HOOK-2",
      "HOOK-3",
      "HOOK-4",
      "HOOK-5",
      "HOOK-6"
    ],
    "ranking": [
      {
        "id": "HOOK-1",
        "score": 3.0,
        "meaning": "仅本轮适配排序，不是爆款概率"
      },
      {
        "id": "HOOK-2",
        "score": 3.0,
        "meaning": "仅本轮适配排序，不是爆款概率"
      },
      {
        "id": "HOOK-3",
        "score": 3.0,
        "meaning": "仅本轮适配排序，不是爆款概率"
      },
      {
        "id": "HOOK-4",
        "score": 3.0,
        "meaning": "仅本轮适配排序，不是爆款概率"
      },
      {
        "id": "HOOK-5",
        "score": 3.0,
        "meaning": "仅本轮适配排序，不是爆款概率"
      },
      {
        "id": "HOOK-6",
        "score": 3.0,
        "meaning": "仅本轮适配排序，不是爆款概率"
      }
    ],
    "mechanism_count": 6,
    "semantic_diversity_review_required": true
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 44,
    "committed_revision": 45,
    "state_hash": "ff09d17a3eacb7bfee2c1dca5eab74811a3825d95e9037eb224b3450f98c397b",
    "readback_ok": true,
    "created_at": "2026-11-25T07:32:02.980612+00:00"
  }
}
```

### 6.7 两套数量不等时被拒

4个 tianji、2个 sixteen。

输入 `hooks-split-bad.json`：
```json
{
  "rows": [
    {
      "id": "HOOK-1b",
      "text": "合成开头1：占位",
      "mechanism": "问题型",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "tianji"
      }
    },
    {
      "id": "HOOK-2b",
      "text": "合成开头2：占位",
      "mechanism": "场景型",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "tianji"
      }
    },
    {
      "id": "HOOK-3b",
      "text": "合成开头3：占位",
      "mechanism": "选择型",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "tianji"
      }
    },
    {
      "id": "HOOK-4b",
      "text": "合成开头4：占位",
      "mechanism": "反常",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "sixteen"
      }
    },
    {
      "id": "HOOK-5b",
      "text": "合成开头5：占位",
      "mechanism": "情绪说破",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "sixteen"
      }
    },
    {
      "id": "HOOK-6b",
      "text": "合成开头6：占位",
      "mechanism": "怀旧与失去",
      "evidence_refs": [],
      "personal_refs": [],
      "scores": {
        "personal": 3,
        "knowledge": 3,
        "ai_suggestion": 3
      },
      "reasons": {
        "personal": "占位",
        "knowledge": "占位",
        "ai_suggestion": "占位"
      },
      "assumptions": [
        "占位"
      ],
      "tradeoff": "占位",
      "extensions": {
        "method_set": "tianji"
      }
    }
  ],
  "split_evenly": [
    "tianji",
    "sixteen"
  ]
}
```

```bash
"$PY" -B -X utf8 "$WB" workflow options --task-id TASK-044d25a08a9741ab --stage hooks --input "$IN/hooks-split-bad.json" --workspace "$W" --expected-revision 45
```

退出码 2，stderr：
```json
{"ok": false, "error": "这一组钩子 声明各套各出一半，实际天机开头公式4个、开头十六法2个，数量要相等", "exit_code": 2}
```

### 6.8 给本人点选：开一条关联钩子任务的开头流程

```bash
"$PY" -B -X utf8 "$WB" flow start --module opening --title 合成：涨价那篇的6个开头 --task-id TASK-044d25a08a9741ab --station 两套各半的6个开头 --workspace "$W" --expected-revision 45
```

退出码 0，stdout：
```json
{
  "result": {
    "flow_id": "FLOW-8e1256a598c44192",
    "module": "opening",
    "rhythm": "step",
    "total": 1,
    "flow": {
      "id": "FLOW-8e1256a598c44192",
      "module": "opening",
      "title": "合成：涨价那篇的6个开头",
      "rhythm": "step",
      "current": 1,
      "updated_at": "2026-11-25T07:32:03.715038+00:00",
      "stations": [
        {
          "n": 1,
          "name": "两套各半的6个开头",
          "state": "current",
          "waiting": false,
          "blocks": [],
          "result_id": null,
          "version": 0,
          "saved_at": null
        }
      ],
      "total": 1,
      "waiting": false,
      "state": "active",
      "module_name": "开头处理",
      "task_id": "TASK-044d25a08a9741ab",
      "version_ids": [],
      "rhythm_ref": null,
      "created_at": "2026-11-25T07:32:03.715038+00:00",
      "ended_at": null,
      "drafted_by": "host",
      "note": "流程里每一站的成果是宿主生成的草稿，不是本人原话，也不能当本人事实的来源。"
    },
    "readback": {
      "saved": true,
      "revision": 46
    },
    "next_action": "按第1站「两套各半的6个开头」做；做完用 flow save-station --id FLOW-8e1256a598c44192 --station 1 --input <blocks.json> 存成果，给本人看过再 flow advance；要本人拿主意的地方先停下（出候选用 candidates save，别的用 flow wait）。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 45,
    "committed_revision": 46,
    "state_hash": "0fff0377887311eb7eff42c4dd9be90a5dc678ee368773e8811f85385c5d0621",
    "readback_ok": true,
    "created_at": "2026-11-25T07:32:03.850499+00:00"
  }
}
```

### 6.9 存候选组，声明两套各半

输入 `openings-split.json`：
```json
{
  "kind": "openings",
  "title": "天机开头公式和开头十六法各3个",
  "allow_delegate": true,
  "columns": [
    {
      "key": "text",
      "label": "文案"
    },
    {
      "key": "scene",
      "label": "画面"
    }
  ],
  "sections": [
    {
      "n": 1,
      "name": "开头候选",
      "items": [
        {
          "name": "问题型",
          "method_set": "tianji",
          "fields": {
            "text": "合成开头1：占位",
            "scene": "占位场景、氛围和灯光"
          }
        },
        {
          "name": "问题型",
          "method_set": "tianji",
          "fields": {
            "text": "合成开头2：占位",
            "scene": "占位场景、氛围和灯光"
          }
        },
        {
          "name": "问题型",
          "method_set": "tianji",
          "fields": {
            "text": "合成开头3：占位",
            "scene": "占位场景、氛围和灯光"
          }
        },
        {
          "name": "反常",
          "method_set": "sixteen",
          "fields": {
            "text": "合成开头4：占位",
            "scene": "占位场景、氛围和灯光"
          }
        },
        {
          "name": "情绪说破",
          "method_set": "sixteen",
          "fields": {
            "text": "合成开头5：占位",
            "scene": "占位场景、氛围和灯光"
          }
        },
        {
          "name": "怀旧与失去",
          "method_set": "sixteen",
          "fields": {
            "text": "合成开头6：占位",
            "scene": "占位场景、氛围和灯光"
          }
        }
      ]
    }
  ],
  "expect": {
    "total": 6,
    "split_evenly": [
      "tianji",
      "sixteen"
    ]
  }
}
```

```bash
"$PY" -B -X utf8 "$WB" candidates save --flow FLOW-8e1256a598c44192 --input "$IN/openings-split.json" --workspace "$W" --expected-revision 46
```

退出码 0，stdout：
```json
{
  "result": {
    "group_id": "CAND-ab635ed96ab24622",
    "flow_id": "FLOW-8e1256a598c44192",
    "station": 1,
    "kind": "openings",
    "sections": 1,
    "items": 6,
    "extras": 0,
    "replaces": null,
    "flow_waiting": true,
    "drafted_by": "host",
    "group": {
      "id": "CAND-ab635ed96ab24622",
      "flow_id": "FLOW-8e1256a598c44192",
      "station": 1,
      "kind": "openings",
      "title": "天机开头公式和开头十六法各3个",
      "allow_delegate": true,
      "selected": null,
      "delegated": false,
      "status": "open",
      "declined": false,
      "count": 6,
      "expect": {
        "split_evenly": [
          "tianji",
          "sixteen"
        ],
        "total": 6
      },
      "replaces": null,
      "replaced_by": null,
      "selection": null,
      "merged_item": null,
      "merged_version_id": null,
      "drafted_by": "host",
      "multiple": false,
      "max_select": null,
      "selected_items": [],
      "merged_items": []
    },
    "options": [
      {
        "n": 1,
        "name": "开头候选",
        "ids": [
          "OPT-3272dbde7a2346b9",
          "OPT-57174fab106e447f",
          "OPT-49e146deb42b40e6",
          "OPT-18dc1f1af3594d65",
          "OPT-9f447465201c4e89",
          "OPT-2aa849a3c6dc4787"
        ]
      }
    ],
    "extra_ids": [],
    "next_action": "这一组已经显示在网页的这一站上，等本人选：本人在网页上点选，或在对话里说了选哪个后用 candidates select --group CAND-ab635ed96ab24622 --item <候选ID> --quote \"<本人原话>\" 记下。不要替本人选。"
  },
  "persistence_receipt": {
    "workspace_id": "learner-9c443d09c0ae4695",
    "previous_revision": 46,
    "committed_revision": 47,
    "state_hash": "6f4044d10a57e2102a966444d97cb35f97dd383cbdaa48503f24183084b2aff4",
    "readback_ok": true,
    "created_at": "2026-11-25T07:32:04.489599+00:00"
  }
}
```

### 6.10 读回：每个候选标明用的哪套

```bash
"$PY" -B -X utf8 "$WB" candidates show --id CAND-ab635ed96ab24622 --workspace "$W"
```

退出码 0，stdout：
```json
{
  "group": {
    "id": "CAND-ab635ed96ab24622",
    "flow_id": "FLOW-8e1256a598c44192",
    "station": 1,
    "kind": "openings",
    "title": "天机开头公式和开头十六法各3个",
    "columns": [
      {
        "key": "text",
        "label": "文案"
      },
      {
        "key": "scene",
        "label": "画面"
      }
    ],
    "sections": [
      {
        "n": 1,
        "name": "开头候选",
        "category": null,
        "lead": [],
        "items": [
          {
            "id": "OPT-3272dbde7a2346b9",
            "fields": {
              "scene": "占位场景、氛围和灯光",
              "text": "合成开头1：占位"
            },
            "kept": false,
            "rows": [],
            "name": "问题型",
            "lead": [],
            "method_set": "tianji"
          },
          {
            "id": "OPT-57174fab106e447f",
            "fields": {
              "scene": "占位场景、氛围和灯光",
              "text": "合成开头2：占位"
            },
            "kept": false,
            "rows": [],
            "name": "问题型",
            "lead": [],
            "method_set": "tianji"
          },
          {
            "id": "OPT-49e146deb42b40e6",
            "fields": {
              "scene": "占位场景、氛围和灯光",
              "text": "合成开头3：占位"
            },
            "kept": false,
            "rows": [],
            "name": "问题型",
            "lead": [],
            "method_set": "tianji"
          },
          {
            "id": "OPT-18dc1f1af3594d65",
            "fields": {
              "scene": "占位场景、氛围和灯光",
              "text": "合成开头4：占位"
            },
            "kept": false,
            "rows": [],
            "name": "反常",
            "lead": [],
            "method_set": "sixteen"
          },
          {
            "id": "OPT-9f447465201c4e89",
            "fields": {
              "scene": "占位场景、氛围和灯光",
              "text": "合成开头5：占位"
            },
            "kept": false,
            "rows": [],
            "name": "情绪说破",
            "lead": [],
            "method_set": "sixteen"
          },
          {
            "id": "OPT-2aa849a3c6dc4787",
            "fields": {
              "scene": "占位场景、氛围和灯光",
              "text": "合成开头6：占位"
            },
            "kept": false,
            "rows": [],
            "name": "怀旧与失去",
            "lead": [],
            "method_set": "sixteen"
          }
        ]
      }
    ],
    "extras": [],
    "allow_delegate": true,
    "selected": null,
    "delegated": false,
    "status": "open",
    "declined": false,
    "row_columns": [],
    "count": 6,
    "kept_count": 0,
    "expect": {
      "split_evenly": [
        "tianji",
        "sixteen"
      ],
      "total": 6
    },
    "replaces": null,
    "replaced_by": null,
    "selection": null,
    "merged_item": null,
    "merged_version_id": null,
    "created_at": "2026-11-25T07:32:04.264103+00:00",
    "drafted_by": "host",
    "note": "候选是宿主生成的草稿，不是本人原话，也不能当本人事实的来源；选定的那个合进稿件后，稿件照常过质量门禁和本人审阅。",
    "multiple": false,
    "max_select": null,
    "selected_items": [],
    "merged_items": [],
    "method_sets": [
      {
        "id": "tianji",
        "name": "天机开头公式"
      },
      {
        "id": "sixteen",
        "name": "开头十六法"
      }
    ]
  }
}
```

### 6.11 少标一个方法套时被拒

输入 `openings-split-missing.json`：
```json
{
  "kind": "openings",
  "title": "天机开头公式和开头十六法各3个",
  "allow_delegate": true,
  "columns": [
    {
      "key": "text",
      "label": "文案"
    },
    {
      "key": "scene",
      "label": "画面"
    }
  ],
  "sections": [
    {
      "n": 1,
      "name": "开头候选",
      "items": [
        {
          "name": "问题型",
          "fields": {
            "text": "合成开头1：占位",
            "scene": "占位场景、氛围和灯光"
          }
        },
        {
          "name": "问题型",
          "method_set": "tianji",
          "fields": {
            "text": "合成开头2：占位",
            "scene": "占位场景、氛围和灯光"
          }
        },
        {
          "name": "问题型",
          "method_set": "tianji",
          "fields": {
            "text": "合成开头3：占位",
            "scene": "占位场景、氛围和灯光"
          }
        },
        {
          "name": "反常",
          "method_set": "sixteen",
          "fields": {
            "text": "合成开头4：占位",
            "scene": "占位场景、氛围和灯光"
          }
        },
        {
          "name": "情绪说破",
          "method_set": "sixteen",
          "fields": {
            "text": "合成开头5：占位",
            "scene": "占位场景、氛围和灯光"
          }
        },
        {
          "name": "怀旧与失去",
          "method_set": "sixteen",
          "fields": {
            "text": "合成开头6：占位",
            "scene": "占位场景、氛围和灯光"
          }
        }
      ]
    }
  ],
  "expect": {
    "total": 6,
    "split_evenly": [
      "tianji",
      "sixteen"
    ]
  }
}
```

```bash
"$PY" -B -X utf8 "$WB" candidates save --flow FLOW-8e1256a598c44192 --input "$IN/openings-split-missing.json" --workspace "$W" --expected-revision 47
```

退出码 2，stderr：
```json
{"ok": false, "error": "候选组 声明了各套各出一半（split_evenly），但有1个候选没写 method_set；每个候选都要标明用的是哪套方法", "exit_code": 2}
```
