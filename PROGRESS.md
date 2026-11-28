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

## Gemini MCP 记录
- 背景图 `generate_image`：成功（`docs/media/hero-bg.jpg`，1376×768）。
- 背景音乐 `generate_music`：两次失败，按规则跳过。原文：
  1. `The operation timed out.`
  2. `生成失败: media generation succeeded but artifact retrieval failed: hNvQHb 里没等到可下载的产物链接（response_data）`
- 产品演示必须录真实界面（Gemini 无法录制本地应用）；计划用 Playwright 录屏 + Gemini 生成的开场/结尾卡，人工配音，见 `VIDEO_SCRIPT.md`。

### M4 全量索引 + 产品（2026-11-28）
- 全量构建（8 进程，约 13 分钟）：817 个有效系列 / 1,983 局 / 40,624 回合 / 406,230 条买完站位 / 284,102 次击杀 / 1,337,293 条带坐标技能施放 / 28 个站点 / 160 支队伍；0 条无地图施放。
- 站点改为“公开 callout 坐标作锚点 + 真实下包点分布算半径”（上限 1800），A/B/C 标注与图内位置核对通过。
- 修复：全量状态回合号恒为 1、部分下包事件缺坐标、重复买完状态、区域按字母而非数量排序、比分条 inline span 不渲染、地图超视口、脚本点击被吸顶栏遮挡。
- 5 个视图 + Personnel 球员画像 + 打印/Markdown 导出；服务仅绑 127.0.0.1:8760。
- 截图 `docs/screenshot-*.png`；Gemini 背景图/缩略图/结尾卡；录屏 `var/media/skyscout-demo-draft.mp4`（2:06，含 5s 片头/片尾，无配音）。

### M5 测试与 JetBrains
- `pytest -q` → 27 passed（合成数据，无需授权数据）。
- PyCharm Community 2024.3.5：`.idea/` + 3 个 Run 配置；inspect 从 35 个项目级问题修到仅 22 条（21 条为 headless 无解释器、1 条 stdlib 命名误报），报告 `docs/inspection/`。
- 数据合规：`scripts/guard_data.sh` 检查暂存文件；`var/`、`*.sqlite`、`.zst`、`meta/` 均未入库。

## 证据
- `var/skyscout.sqlite`（gitignored）+ `docs/verify.txt`（coverage/integrity 输出）
- `docs/screenshot-dossier-full.png` / `screenshot-utility.png` / `screenshot-setups.png` / `screenshot-operator.png` / `screenshot-compare.png`
- `docs/inspection/summary.md` + `xml/` + `profile.xml`
- `docs/media/endcard.png`、`thumbnail.png`（Gemini 背景）
- `var/media/skyscout-demo-draft.mp4`（未入库）

## 未完成项
- 英文配音、YouTube 公开上传、Devpost 提交、GitHub 建仓/推送：按 `HUMAN_STEPS.md` 由 lou 本人完成。
- Gemini `generate_music` 与 `create_video_task` 均因产物获取失败，未产出；改用 Gemini 生成图 + ffmpeg 片头/片尾。
- 地图为 GRID 世界坐标示意，非官方小地图朝向（已在 README Limitations 说明）。

## 结论 / 证据 / 未完成项
结论：完成 Category 1 可运行项目 SkyScout（FastAPI + SQLite + 原生 SVG），5 视图 + 球员画像 + 可打印简报；基于官方 GRID 817 系列/1,983 局/134 万条带坐标技能数据；27 测试通过；数据全程不落库、仅本机 127.0.0.1。证据：var/skyscout.sqlite、docs/verify.txt、docs/screenshot-*.png、docs/inspection/、.idea/、pytest 输出。未完成：配音/YouTube/Devpost/GitHub 推送（HUMAN_STEPS）；Gemini 音乐与视频产物获取两次失败；地图朝向为示意。
