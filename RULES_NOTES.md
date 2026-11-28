# Cloud9 x JetBrains: Sky's The Limit 2026 — 规则摘要

来源：https://cloud9.devpost.com/ （2026-11-28 抓取）。官方页面在 WebFetch 里返回 403，用 curl + 浏览器 UA 读取，原文存 `.raw/`（未入库）。

## 关键时间（太平洋时间 → 北京时间）
- 提交开放：2026-11-17 11:00 PST
- **截止：2027-01-12 11:00 PST = 2027-01-13 03:00 CST**
- 评审：2027-01-27 15:00 – 2027-02-03 15:00 PST
- 公布：2027-02-08 12:00 PST

## 硬性要求
- 必须使用至少一个 JetBrains 工具：IntelliJ IDEA / PyCharm / WebStorm / Rider / DataGrip、JetBrains Air（独立应用/插件/Web/CLI）或 AI Coding Agent Junie。
- 代码仓库公开（GitHub/GitLab/Bitbucket），开源许可证放显眼位置，全部源码 + 资源 + 运行说明。
- 鼓励提交 `.idea` / `.junie` / `.air` 目录作为“确实用了 JetBrains 工具”的证据；允许同时用其他编辑器。
- 必须是新项目（New Projects Only），不能提交已有/未修改的作品。
- 提交物：可用的访问链接或评委可运行的构建、代码仓库、**≤3 分钟公开 YouTube 演示视频**、Methodology 说明、Tooling 说明。
- 每名注册者可得 1 个 All Products Pack + 1 个 AI Ultimate 兑换码（数量有限，需已有 IDE/All Products/试用/EAP 才能激活；学生 license 无效）。**未领取、未注册账号，交由 lou 本人完成。**

## 三个赛道
1. **VAL/GC**：VALORANT 战术侦察、道具布点与 Operator 选手画像 — 把原始比赛数据变成教练一眼能懂的视觉洞察（热力图、布点、狙击手站位）。
2. **LoL**：宏观侦察 + Draft 管理（Fearless Draft）。
3. **Event Mini Game**（推荐 Rider）。
奖金：每赛道冠军 $6,000 + GDC 2027 差旅（符合资格时），亚军 $2,000；另设 $1,000「Best AI-Powered Workflow Story」。

## 评审标准（等权重）
- Technological Implementation：是否深入、熟练地使用 JetBrains 工具；实现是否真实、非平凡。
- Design：是否是完整连贯的产品体验，而非技术 demo。
- Potential Impact：是否针对真实受众的真实问题，且演示能证明解决了它。
- Quality of the Idea：创意与差异化。
- Presentation：视频是否清晰展示端到端可用；是否讲清问题、受众、价值。

## 官方数据（Category 1/2）
- https://github.com/cloud9esports/stl-hackathon-2026-grid-starter
- GRID 逐事件数据：`val/` 857 场（2025–2026 VCT Americas / Masters / Game Changers），`val-ability-supplements/` 856 份，含每次技能释放的精确坐标与准星；`lol/` 745 场；`meta/` CSV。
- 数据为专有许可：**只能在比赛期间为参赛项目使用；禁止再分发；禁止商用；不得把数据或其提取物/缓存/数据库提交到项目仓库**。项目运行时通过 `STL_DATA_DIR` 指向本地克隆。
- 数据含无效场次（`session_valid=False`），需过滤。
- 使用 AI 工具时，若工具提供“排除训练/保留”选项必须开启；不得把数据上传给外部模型服务。

## 本项目选择
**Category 1（VAL/GC）**。理由：官方数据最完整（技能落点 + 准星 + 回合级阵型），视觉化程度最高，最能同时拿满 Design / Impact / Presentation；Cloud9 有 VCT Americas 与 GC 两支队伍，受众明确。

## 合规清单
- [x] 数据仓库存放在项目目录之外，运行时按路径读取
- [x] 不提交任何数据/派生数据库，`.gitignore` 覆盖 `var/`
- [x] 不开公网端口，仅 127.0.0.1
- [x] 不注册账号、不付费、不绑卡、不提交 Devpost（见 HUMAN_STEPS.md）
