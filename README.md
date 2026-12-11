# ctf-daily-intel

每天北京时间 8:00 由 GitHub Actions 自动运行，抓取：

- CTFtime 未来两周的 CTF 比赛
- free-for-dev 过去 24 小时新增的免费开发者资源

免费资源说明会用 GitHub Models 自动翻成中文。结果以 Issue 形式发布，GitHub 会把新 Issue 推送到你的邮箱。手动跑：Actions → 每日情报 → Run workflow。
本地运行：`python intel.py --no-issue`
