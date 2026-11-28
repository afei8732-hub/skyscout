# lou 本人要做的（AI 不能代做）

> 本项目已在本机做完并通过测试。下面每一步都需要你本人操作：注册、领码、录屏、上传、提交。
> **不要**把 GRID 数据、`var/` 数据库或任何 token 提交到 GitHub。

## 1. 注册与领码（约 10 分钟）
1. 打开 https://cloud9.devpost.com/ ，点 **Join Hackathon**，用你自己的 Devpost 账号登录/注册。
2. 注册后按规则每人可得 **1 个 All Products Pack** + **1 个 AI Ultimate** 兑换码（数量有限，先到先得）。在 Devpost 的 hackathon 页面/邮件里找领取入口。
3. 兑换说明：AI Ultimate 需要你已有 JetBrains IDE license、All Products Pack、试用或 EAP 才能激活；**学生 license 无效**。没有 license 就先开官方试用（免费，不绑卡）。
4. 记录你实际使用的 JetBrains 工具（PyCharm Community / PyCharm + Junie / Air），后面 Tooling 说明要写真实情况。

## 2. 在你自己的机器上跑起来
```bash
# 依赖
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 官方数据（必须放在项目目录之外）
git clone --filter=blob:none --sparse \
  https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git ../stl-hackathon-2026-grid-starter
(cd ../stl-hackathon-2026-grid-starter && git sparse-checkout set val val-ability-supplements meta)

export STL_DATA_DIR=../stl-hackathon-2026-grid-starter
python -m skyscout.ingest          # 约 10–15 分钟，8 核
python -m skyscout                 # http://127.0.0.1:8760
pytest -q                          # 27 passed
```
确认：首页能选 Sentinels → Lotus → Defence，Dossier 有数字和 heatmap。

## 3. 用 PyCharm 打开一次（Tooling 证据）
1. PyCharm 打开本目录，信任项目；确认右下角解释器是 `.venv`。
2. Run 配置里应能看到 `SkyScout ingest` / `SkyScout server` / `Tests`（已提交在 `.idea/runConfigurations`）。
3. 跑一次 **Tests** 配置，确认 27 passed。
4. 可选：`Code → Inspect Code` 跑一遍，把新问题修掉或忽略。把截图放进 `docs/`（可选）。

## 4. 录屏 + 配音（按 VIDEO_SCRIPT.md）
1. 1920×1080，浏览器 100%，只开 SkyScout 一个标签页；先点一遍所有标签页预热缓存，避免录制时转圈。
2. 用 OBS/系统录屏录 2:20–2:45；按脚本念英文旁白（或先录屏，后期配音）。
3. 不要用有版权的音乐/比赛画面；不要出现 Riot/Cloud9 官方 logo。项目界面本身可以录。
4. 参考素材：`var/media/skyscout-demo-draft.mp4`（2:06 静音走查 + Gemini 图片头/片尾）、`docs/media/endcard.png`、`docs/media/thumbnail.png`（YouTube 缩略图）。可直接用它当画面轨，配 `VIDEO_SCRIPT.md` 旁白；也可自己重录。
5. 导出 MP4，上传 YouTube：标题 `SkyScout — VALORANT tactical dossier (Cloud9 x JetBrains hackathon)`，可见性 **Public**（规则要求公开可见）。
6. 视频必须 < 3:00；建议 2:20–2:45。

## 5. 建 GitHub 仓库并推送（你自己做）
```bash
# 在本项目目录
git status                      # 确认没有 var/、*.zst、meta/、.sqlite
git ls-files | grep -E '\.zst$|(^|/)meta/|\.sqlite' && echo "!!! 有数据文件，停止 !!!"
git branch -M main
# 在 GitHub 网页新建空仓库（不要初始化 README），然后：
git remote add origin git@github.com:<你的用户名>/skyscout.git
git push -u origin main
```
推送后确认：仓库 Public、README 顶部能看到 MIT LICENSE、`.idea/` 在仓库里、没有数据文件。

## 6. 提交 Devpost（截止 2027-01-13 03:00 北京时间）
在 hackathon 页面点 **Enter a Submission**，填：
- **Category**：Category 1 (VAL/GC)
- **Project name**：SkyScout
- **Tagline**：One page of answers before the match.
- **Repo URL**：你的 GitHub 链接
- **Video URL**：YouTube 链接（Public）
- **"Try it out" / demo link**：填仓库链接即可（规则允许“评委可运行的构建 + 安装说明”）；不要填 127.0.0.1
- **Built with**：Python, FastAPI, SQLite, PyCharm, zstandard, orjson, SVG（按实际填）
- **Inspiration / What it does / How we built it / Challenges / Accomplishments / What we learned / What's next**：直接复制 `SUBMISSION.md` 对应段落
- **Methodology**：复制 `SUBMISSION.md` 的 Methodology 段
- **Tooling explanation**：复制 `TOOLING.md` 的 Summary 段（务必按你实际使用的 JetBrains 工具改）
- **Bonus（可选）**：AI_SHOWCASE.md 的 GitHub 链接；若你用了 Junie，把真实体验补进去再提交。

提交后截图保存确认页。**建议 2027-01-10 前提交**，不要卡截止。

## 7. 提交前 60 秒检查
- [ ] 视频 < 3:00 且 YouTube 公开
- [ ] 仓库公开，LICENSE 在根目录
- [ ] `git ls-files` 里没有任何 GRID 数据/数据库
- [ ] `.idea/` 已提交（workspace.xml 除外）
- [ ] README 的 Quick start 在干净环境能跑通
- [ ] 提交页面所有必填项都有内容
- [ ] 没有 token、cookie、密钥、个人邮箱出现在仓库/视频里

## 8. 如果时间不够
优先级：可运行 demo > 视频 > 提交表单 > 加分项。先保证 Category 1 的有效提交，再打磨。
