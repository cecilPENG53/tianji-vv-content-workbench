# 飞书知识源适配

knowledge/remote-library.json固定默认入口与目录导航，不是全文或授权证明。首次按[连接流程](connection-onboarding.md)完成入口正文验证或记录暂缓。`connection check`只通过已安装的lark-cli读取一个入口页；其状态由doctor独立展示。每次创作再根据任务需要读取相关篇章，不把连接探针哈希充当内容证据。

实际工具返回后登记获准摘录、定位、时间、范围和host_reported状态，调用knowledge ingest。只拿到目录或搜索摘要保持未读。缺权限/取消/失效/部分读取分别说明；继续使用本地方法或明确待验证建议。安装器不发起OAuth，不自动连接网络；显式connection check与knowledge sync执行只读请求，不上传个人档案。

无lark-cli时，宿主工具实际以当前用户身份读取固定入口正文后，可将下面的字段保存为临时JSON并调用`knowledge ingest --workspace "<目录>" --expected-revision <当前版本> --input "<JSON>"`。`body`必须来自实际正文，`store_allowed`必须是用户允许存储；只为连接验证时`permitted_uses`用`["analysis"]`，不推定公开引用许可。

```json
{"source_id":"VV-FEISHU-entry","body":"<实际读取的正文>","source_type":"reference_content","locator":"入口页正文","used_for":"首次知识库连接验证","access_mode":"host_reported","read_scope":"body","store_allowed":true,"permitted_uses":["analysis"],"origin":"https://my.feishu.cn/wiki/FYFKwKKneiXrGYknHnlc1zafnrd"}
```

使用返回的真实evidence_id执行`connection verify-evidence`，仅接受当前工作区、24小时内、固定入口的host_reported正文；用户粘贴内容和其他网页不能证明连接。如果用户不允许保存正文，保持未验证的宿主读取说明，不编造持久回执。


v0.2.2首次使用同时检查knowledge sync-status。入口页没有直属子页面；五个集合与入口同级，knowledge/remote-library.json的sync_roots固定列出集合节点，逐一验证属于入口的同一space后递归同步。只有目录完整、正文成功缓存并索引后才报告本地知识库可用。详见connection-onboarding.md；连接探针不能代替正文同步。
