# ctf-daily-intel

每日情报，目标是减少信息差。每天北京时间 8:00 由 GitHub Actions 自动运行，抓取：

- 🏁 CTFtime 未来两周的 CTF 比赛
- 💰 Devpost 正在报名、按奖金排序的黑客松（赚钱机会）
- 💼 SimplifyJobs 过去 24 小时新上的软件 / AI / 量化实习
- 🔥 GitHub 今日爆火项目
- 🤖 Hugging Face 今日热门 AI 论文、🧠 热门新模型
- 📰 Hacker News 热榜、💬 V2EX 热帖
- 🎁 free-for-dev 过去 24 小时新增的免费开发者资源

英文标题和说明会自动翻成中文（免费翻译接口，无需密钥），名称和链接保持原样。结果以 Issue 形式发布，GitHub 会把新 Issue 推送到你的邮箱。手动跑：Actions → 每日情报 → Run workflow。
本地运行：`python intel.py --no-issue`
