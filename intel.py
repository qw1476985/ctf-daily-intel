"""每日情报：减少信息差。CTF 比赛、GitHub 爆火项目、HN / V2EX 热榜、AI 新论文和新模型、
带奖金的黑客松、新科技实习、新增免费资源。生成中文 Markdown，并（在 Actions 里）开一个 Issue 推送到邮箱。
全部用公开接口，无需任何密钥。本地预览：python intel.py --no-issue"""
import html as htmllib, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
UA = {"User-Agent": "Mozilla/5.0 (ctf-daily-intel)"}

def fetch(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()

def get(url, headers=None):
    return json.loads(fetch(url, headers))

def gh_headers():
    h = {"Accept": "application/vnd.github+json"}
    if os.getenv("GITHUB_TOKEN"):
        h["Authorization"] = f"Bearer {os.getenv('GITHUB_TOKEN')}"
    return h

def esc(s):
    """表格单元格里不能有竖线和换行。"""
    return re.sub(r"\s+", " ", str(s or "")).replace("|", "/").strip()

def fmt_time(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(CST).strftime("%m-%d %H:%M")
    except Exception:
        return s

# ---------------- 翻译（免费，无需密钥） ----------------

def _mymemory(q):
    url = "https://api.mymemory.translated.net/get?langpair=en|zh-CN&q=" + urllib.parse.quote(q[:480])
    out = get(url).get("responseData", {}).get("translatedText", "")
    return out if out and "MYMEMORY WARNING" not in out else q

def _gtx(q):
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=zh-CN&dt=t&q=" + urllib.parse.quote(q)
    return "".join(seg[0] for seg in get(url)[0] if seg and seg[0]) or q

def zh(q):
    """单条翻译：Google 网页翻译 → MyMemory → 原文。"""
    if not q or not re.search(r"[A-Za-z]{3}", q):
        return q
    for fn in (_gtx, _mymemory):
        try:
            out = fn(q)
            if out and out != q:
                return out
        except Exception as ex:
            print(f"[{fn.__name__} 失败] {ex}", file=sys.stderr)
        time.sleep(0.5)
    return q

def zh_many(items):
    """批量翻译：先整批一次请求（按行对齐），对不上就逐条翻。"""
    items = [esc(x) for x in items]
    if not items:
        return []
    try:
        out = _gtx("\n".join(items)).split("\n")
        if len(out) == len(items):
            return [o.strip() or i for o, i in zip(out, items)]
    except Exception as ex:
        print(f"[批量翻译失败] {ex}", file=sys.stderr)
    return [zh(i) for i in items]

# ---------------- 各数据源 ----------------

def ctf_events(days=14):
    now = int(time.time())
    url = f"https://ctftime.org/api/v1/events/?limit=30&start={now}&finish={now + days*86400}"
    rows = []
    for e in get(url):
        d = e.get("duration", {})
        dur = f"{d.get('days',0)}天{d.get('hours',0)}时".replace("0天", "")
        rows.append(f"| [{esc(e['title'])}]({e['ctftime_url']}) | {fmt_time(e['start'])} | {dur} | {e.get('format','')} | {e.get('weight',0)} |")
    head = "| 比赛 | 开始(北京时间) | 时长 | 赛制 | 权重 |\n|---|---|---|---|---|"
    return head + "\n" + "\n".join(rows) if rows else "未来两周 CTFtime 上暂无比赛。"

def github_trending(n=10):
    page = fetch("https://github.com/trending?since=daily")
    repos = []
    for art in page.split('<article class="Box-row">')[1:n + 1]:
        path = re.search(r'<h2[^>]*>\s*<a[^>]*href="(/[^"]+)"', art).group(1)
        desc = re.search(r'<p class="col-9[^"]*">\s*(.*?)\s*</p>', art, re.S)
        desc = htmllib.unescape(re.sub(r"<[^>]+>", "", desc.group(1))) if desc else ""
        stars = re.search(r"([\d,]+) stars today", art)
        lang = re.search(r'itemprop="programmingLanguage">([^<]+)', art)
        repos.append((path.strip("/"), desc, stars.group(1) if stars else "?", lang.group(1) if lang else ""))
    descs = zh_many([(r[1] or "-")[:200] for r in repos])
    rows = [f"| [{p}](https://github.com/{p}) | {esc(d)[:80]} | {lang} | +{s} |" for (p, _, s, lang), d in zip(repos, descs)]
    return "| 项目 | 简介 | 语言 | 今日星标 |\n|---|---|---|---|\n" + "\n".join(rows)

def hacker_news(n=10):
    hits = get(f"https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage={n}")["hits"]
    hits.sort(key=lambda h: h.get("points", 0), reverse=True)
    titles = zh_many([h["title"] for h in hits])
    out = []
    for h, t in zip(hits, titles):
        disc = f"https://news.ycombinator.com/item?id={h['objectID']}"
        link = h.get("url") or disc
        out.append(f"- [{t}]({link})（{h.get('points',0)} 分，[讨论 {h.get('num_comments',0)}]({disc})）")
    return "\n".join(out)

def v2ex_hot(n=10):
    topics = get("https://www.v2ex.com/api/topics/hot.json")[:n]
    return "\n".join(f"- [{esc(t['title'])}]({t['url']})（{t['node']['title']}，{t.get('replies',0)} 回复）" for t in topics)

def hf_papers(n=8):
    papers = get("https://huggingface.co/api/daily_papers?limit=50")
    papers.sort(key=lambda p: p["paper"].get("upvotes", 0), reverse=True)
    papers = papers[:n]
    titles = zh_many([p["paper"]["title"] for p in papers])
    return "\n".join(f"- [{t}](https://huggingface.co/papers/{p['paper']['id']})（👍 {p['paper'].get('upvotes',0)}）"
                     for p, t in zip(papers, titles))

def hf_models(n=6):
    models = [m for m in get("https://huggingface.co/api/models?sort=trendingScore&limit=30")
              if "uncensored" not in m["id"].lower()][:n]
    return "\n".join(f"- [{m['id']}](https://huggingface.co/{m['id']})（{m.get('pipeline_tag') or '其他'}，❤️ {m.get('likes',0)}）"
                     for m in models)

def hackathons(n=8):
    """Devpost 上正在报名、按奖金排序的黑客松（赚钱机会）。"""
    hs = get(f"https://devpost.com/api/hackathons?status[]=open&order_by=prize-amount&per_page={n}")["hackathons"]
    units = {"minute": "分钟", "hour": "小时", "day": "天", "month": "个月", "year": "年"}
    rows = []
    for h in hs:
        prize = re.sub(r"<[^>]+>", "", h.get("prize_amount", ""))
        where = h.get("displayed_location", {}).get("location", "")
        left = h.get("time_left_to_submission", "")
        m = re.search(r"(\d+)\s+(minute|hour|day|month|year)s?\s+left", left)
        left = f"{'约 ' if 'about' in left else ''}{m.group(1)} {units[m.group(2)]}后截止" if m else left
        where = "线上" if where == "Online" else where
        rows.append(f"| [{esc(h['title'])}]({h['url']}) | {prize} | {left} | {esc(where)} | {h.get('registrations_count',0)} |")
    return "| 黑客松 | 奖金 | 截止 | 地点 | 报名人数 |\n|---|---|---|---|---|\n" + "\n".join(rows)

def internships(hours=24, n=25):
    """SimplifyJobs 每日更新的北美科技实习，取过去 24 小时新上的软件 / AI / 量化岗位。"""
    url = "https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/.github/scripts/listings.json"
    now = time.time()
    keep = {"Software", "AI/ML/Data", "Quant"}
    new = [x for x in get(url) if x.get("active") and x.get("is_visible", True)
           and x.get("category") in keep and now - x.get("date_posted", 0) < hours * 3600]
    if not new:
        return "过去 24 小时没有新上的软件 / AI / 量化实习。"
    new.sort(key=lambda x: x.get("date_posted", 0), reverse=True)
    cat = {"Software": "软件", "AI/ML/Data": "AI/数据", "Quant": "量化"}
    rows = [f"| {esc(x['company_name'])} | [{esc(x['title'])}]({x['url']}) | {cat[x['category']]} | {esc(', '.join(x.get('locations', [])[:2]))} | {esc(', '.join(x.get('terms', [])))} |"
            for x in new[:n]]
    more = f"\n\n共 {len(new)} 个，只列前 {n} 个。完整列表：https://github.com/SimplifyJobs/Summer2027-Internships" if len(new) > n else ""
    return "| 公司 | 岗位 | 方向 | 地点 | 学期 |\n|---|---|---|---|---|\n" + "\n".join(rows) + more

def free_for_dev(hours=24):
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    h = gh_headers()
    commits = get(f"https://api.github.com/repos/ripienaar/free-for-dev/commits?since={since}&per_page=50", h)
    if not commits:
        return "过去 24 小时没有新增。"
    base = commits[-1]["parents"][0]["sha"] if commits[-1].get("parents") else commits[-1]["sha"]
    diff = get(f"https://api.github.com/repos/ripienaar/free-for-dev/compare/{base}...{commits[0]['sha']}", h)
    added = []
    for f in diff.get("files", []):
        for line in (f.get("patch") or "").splitlines():
            if line.startswith("+") and re.match(r"^\+\s*\*\s*\[", line):
                added.append(line[1:].strip().lstrip("* ").strip())
    if not added:
        return "过去 24 小时没有新增条目。"
    out = []
    for line in added[:30]:
        m = re.match(r"^(\[[^\]]+\]\([^)]+\)\s*[-–—]\s*)(.+)$", line)
        out.append("- " + (m.group(1) + zh(m.group(2)) if m else line))
    return "\n".join(out)

SECTIONS = [
    ("🏁 未来两周 CTF 比赛", ctf_events),
    ("💰 赚钱机会：正在报名的高奖金黑客松", hackathons),
    ("💼 新上的科技实习（过去 24 小时）", internships),
    ("🔥 GitHub 今日爆火项目", github_trending),
    ("🤖 AI 今日热门论文", hf_papers),
    ("🧠 AI 热门新模型", hf_models),
    ("📰 Hacker News 热榜", hacker_news),
    ("💬 V2EX 热帖", v2ex_hot),
    ("🎁 新增免费资源（free-for-dev）", free_for_dev),
]

def main():
    today = datetime.now(CST).strftime("%Y-%m-%d")
    parts = [f"# 每日情报 {today}"]
    for title, fn in SECTIONS:
        try:
            parts.append(f"## {title}\n\n{fn()}")
        except Exception as ex:
            parts.append(f"## {title}\n\n抓取失败：{ex}")
    body = "\n\n".join(parts)
    print(body)
    repo, tok = os.getenv("GITHUB_REPOSITORY"), os.getenv("GITHUB_TOKEN")
    if repo and tok and "--no-issue" not in sys.argv:
        data = json.dumps({"title": f"每日情报 {today}", "body": body[:65000]}).encode()
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}/issues", data=data, method="POST",
                                     headers={**UA, "Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
        urllib.request.urlopen(req, timeout=30)

if __name__ == "__main__":
    main()
