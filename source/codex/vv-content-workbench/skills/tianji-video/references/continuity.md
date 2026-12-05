# 本地任务进度与修订

用户只做一次问答时无需建项目。需要保存、暂停后继续或多轮版本管理时，使用用户指定的任务目录。缺少保存目录时先在对话继续，不因此阻止专业工作。每个新任务用独立项目，不能自动继承上个用户/项目的产品与定位。

脚本只保存本地状态，不联网。需要 Python 3.10+。将 `<包目录>`、`<项目目录>` 和 `<技能>` 替换为实际绝对路径及本包标识；脚本中的 skill 值为 personal-ip / marketing / video-analysis。

```sh
python3 "<包目录>/scripts/project_state.py" init --project "<项目目录>" --skill <技能>
python3 "<包目录>/scripts/project_state.py" show --project "<项目目录>" --skill <技能>
python3 "<包目录>/scripts/project_state.py" apply --project "<项目目录>" --skill <技能> --expect-version 1 --input "<项目目录>/update.json"
```

`init` 只建立空状态，没有任何必填用户画像；已存在时不会覆盖。先读取 state 的版本再 apply。每次更新追加不可变历史快照，版本冲突时重读，不静默覆盖。

营销项目更新 JSON 示例（其他技能无需 selected_method；将其业务选择放入 choices、成果放入 artifacts。例中成果文件必须先真实写出；不能照抄示例用户事实）：

```json
{
  "facts": {"product": {"value": "用户本轮描述的实际产品", "status": "confirmed", "source": "用户当前消息"}},
  "selected_method": "precise_user_capture",
  "artifacts": {"portfolio": {"path": "outputs/portfolio-v1.md", "depends_on": ["fact:product"]}},
  "stages": {"P": {"status": "completed", "artifact": "portfolio"}},
  "resume_point": "集中补问"
}
```

每个产物记录它实际依赖的事实键、所选方法或上游产物，例如 `fact:product`、`fact:price`、`method`、`artifact:portfolio`。细分价格/案例/受众等事实；不要把整份档案塞进一个事实键。阶段 skipped 需具体原因和 `depends_on`，供事实变化后重新评估。脚本校验文件真实存在和哈希；它不替代专业质量判断，不能因为记录成功就宣称方法完成。

产品改变时，先更新事实再重做被标为 stale 的方法组合、问题、成稿与相关视觉。价格/证据改变只影响引用它的产物；换开头/口吻只回对应责任站，保留无关方法分析。修改产物使用新文件名，保留初稿基线。新产物先登记上游再登记下游。

其他完整包的阶段沿其当前入口与任务进度协议记录，不套用本包编号；局部改稿不冒充此前站点完成。视频记录素材哈希、已读范围、事实时间线及明确的分析目标，不把抽样读帧登记为完整观看。上传定位或样本同时保留真实归属；作品作者、第三方与本人资料分开，未知归属不写成本人事实。

## 共用定位

定位输入和变更规则见 [定位报告交接](positioning-handoff.md)。同一用户选定的项目允许适用技能按各自协议共用定位，但各业务的状态仍独立；上文“独立项目”指避免串用无关用户或任务资料，不要求为每个技能复制定位。视频主分析依赖作品本身；已明确且获准使用的本人定位只供末尾借鉴，其变化仅复核该补充，不自动使原片事实或独立质量判断失效。第三方定位、作品表现与改编想法不记录为本人定位变化。

脚本状态默认保存在用户项目的 `.an` 目录下；已有项目继续使用实际绑定的存储位置并保留历史。每个模块使用唯一存储入口；发现同一模块的多个冲突目录时停止写入并说明冲突，不自行合并或删除。
