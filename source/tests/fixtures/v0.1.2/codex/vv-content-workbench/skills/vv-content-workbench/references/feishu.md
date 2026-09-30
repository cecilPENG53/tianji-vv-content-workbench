# 飞书知识库接入

首次启动必须执行 [连接引导](connection-onboarding.md)，主动协助完成工具检查、本人登录或授权、正文读取、任务检索和状态保存；本页提供入口及访问边界。不可将发送链接或本地资料检查代替接入验收。

主知识库入口：https://my.feishu.cn/wiki/FYFKwKKneiXrGYknHnlc1zafnrd
库名：VV_短视频时代知识库。

主库板块和抽查入口配置在 `knowledge/remote-library.json`，任务分配见 `retrieval.md`。2026-09-26 教师浏览器可读首页、钩子目录和「圈定人群」开篇正文；当前 CLI 缺少用户授权。首页显示 Org access，不预设为任何人均可访问的公开库。上述历史记录不能替代当前学员读取检查。

随包包含六份本地通用方法与索引，安装后即可使用这些本地资料。该链接指向远程资料，不是整个飞书知识库的离线备份。本版没有携带教师账号、cookie、token、客户端密钥或可转授的访问权限。

## 首次检查

检查当前宿主是否已有获准使用的飞书文档/知识库连接器或浏览器读取能力。已有工具按其说明使用，不能假定 Codex 与 WorkBuddy 的工具名相同。没有可用工具就说明尚未连接，不擅自安装其他插件或索要教师凭证。

只有用户授权的当前身份实际读到正文，才记录为可读。可用以下两篇检测：
- 圈定人群：https://my.feishu.cn/wiki/G5VxwM8E7iDmgIk8zgLcZez5npd
- 无脚本拍摄中编导提问技巧：https://my.feishu.cn/wiki/UVzewe9NZit8uOkcdyEcuZy4nIc

教师曾检查这些页面不代表当前学员可以读取。标题/目录可见不等于正文可读。读取时返回一个具体章节的方法，并让来源能回指原文。

## 访问状态

把实际结论写入个人工作目录 .vv-workbench.json 的 knowledge_access，字段可包括 mode、checked_at、reader、readable_urls、limitation；禁止存放凭证。

- local_snapshot：使用安装包内方法。
- partial_remote：仅部分指定页面正文可读，尚不能任意检索全库。
- remote_verified：当前工具在当前授权范围能检索并读取所需正文；不等于未来永远可用。

检查应伴随真实工具结果；不能由安装器预填 remote_verified。权限失败后按工具指引完成本人授权；没有授权时继续使用本地资料，不扩大共享权限。

## 更新

本地资料随安装包版本更新。用户导入的新方法保存 knowledge-local/ 并标明来源版本；远程资料本次使用前读取，记录当时采用的章节与时间。个人反馈不自动写回公共飞书库。
