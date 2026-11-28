# PROGRESS

目标：Cloud9 x JetBrains "Sky's The Limit 2026" 参赛项目。选 Category 1（VALORANT 战术侦察），做出可运行 demo + 测试 + 文档 + 视频脚本。

## 里程碑

### M0 规则与选型（2026-11-28）
- 抓取并梳理 Devpost 规则 → `RULES_NOTES.md`（WebFetch 403，改用 curl）。
- 选定 Category 1：官方 GRID 数据最完整（技能落点 + 准星 + 回合阵型），可视化程度最高。
- 数据仓库放到项目外 `/root/hackathons/_stl-data/gridrepo`（遵守禁止再分发条款）；项目内 `var/` 全部 gitignore。

### M1 数据管线
- 摸清 GRID 格式：`round-ended-freezetime` 全量状态含买完后的站位与武器；技能补充包含精确落点与准星。
- 关键坑：全量状态里的 round segment `sequenceNumber` 恒为 1，必须用结构事件的真实回合号 → 修复后 49 回合/27 次下包正确归位。
- 实现 `skyscout/ingest.py`（zstd 流式 + 多进程），构建 SQLite：casts / setups / kills / rounds / sites。
- 站点从真实下包点聚类得到，攻方出生点从买完站位密度估计；不使用 Riot 地图素材。

### M2 分析层
- `analytics.py`：热力图、买完站位、Operator 画像（含击杀视线）、下包倾向、节奏、球队概览、双队对比。
- `brief.py`：纯规则、带样本量的教练简报 + 反制建议。
- FastAPI（仅 127.0.0.1）+ 无构建前端（原生 JS/SVG）。

### M3 测试
- 22 个 pytest：解析坑位、分区、聚合、简报、API。

## 待办
- [ ] 全量索引构建完成并校验
- [ ] 用真实数据校准地图朝向/站点字母
- [ ] PyCharm Community 实际使用 + 提交 .idea
- [ ] 截图 / 视频素材（Gemini MCP）
- [ ] SUBMISSION.md / VIDEO_SCRIPT.md / HUMAN_STEPS.md
