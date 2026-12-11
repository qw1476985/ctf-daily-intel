"""每日情报：近期 CTF 比赛 + free-for-dev 新增免费资源，生成 Markdown 并（在 Actions 里）开一个 Issue 推送到邮箱。"""
import json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
UA = {"User-Agent": "Mozilla/5.0 (ctf-daily-intel)"}

def get(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def fmt_time(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(CST).strftime("%m-%d %H:%M")
    except Exception:
        return s

def ctf_events(days=14):
    now = int(time.time())
    url = f"https://ctftime.org/api/v1/events/?limit=30&start={now}&finish={now + days*86400}"
    rows = []
    for e in get(url):
        d = e.get("duration", {})
        dur = f"{d.get('days',0)}天{d.get('hours',0)}时".replace("0天", "")
        rows.append(f"| [{e['title']}]({e['ctftime_url']}) | {fmt_time(e['start'])} | {dur} | {e.get('format','')} | {e.get('weight',0)} |")
    head = "| 比赛 | 开始(北京时间) | 时长 | 赛制 | 权重 |\n|---|---|---|---|---|"
    return head + "\n" + "\n".join(rows) if rows else "未来两周 CTFtime 上暂无比赛。"

def free_for_dev(hours=24):
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    h = {"Accept": "application/vnd.github+json"}
    tok = os.getenv("GITHUB_TOKEN")
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    commits = get(f"https://api.github.com/repos/ripienaar/free-for-dev/commits?since={since}&per_page=50", h)
    if not commits:
        return "过去 24 小时没有新增。"
    base = commits[-1]["parents"][0]["sha"] if commits[-1].get("parents") else commits[-1]["sha"]
    diff = get(f"https://api.github.com/repos/ripienaar/free-for-dev/compare/{base}...{commits[0]['sha']}", h)
    added = []
    for f in diff.get("files", []):
        for line in (f.get("patch") or "").splitlines():
            if line.startswith("+") and re.match(r"^\+\s*\*\s*\[", line):
                added.append("- " + line[1:].strip().lstrip("* ").strip())
    return "\n".join(added[:30]) or "过去 24 小时没有新增条目。"

def _mymemory(q):
    url = "https://api.mymemory.translated.net/get?langpair=en|zh-CN&q=" + urllib.parse.quote(q[:480])
    out = get(url).get("responseData", {}).get("translatedText", "")
    return out if out and "MYMEMORY WARNING" not in out else q

def _gtx(q):
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=zh-CN&dt=t&q=" + urllib.parse.quote(q)
    return "".join(seg[0] for seg in get(url)[0] if seg and seg[0]) or q

def _translate(q):
    for fn in (_gtx, _mymemory):
        try:
            out = fn(q)
            if out and out != q:
                return out
        except Exception as ex:
            print(f"[{fn.__name__} 失败] {ex}", file=sys.stderr)
        time.sleep(0.5)
    return q

def to_zh(text):
    """用免费翻译接口（Google 网页翻译，失败再试 MyMemory，均无需密钥）把每条说明翻成中文；名称和链接保留原样，失败就保留英文。"""
    lines = []
    for line in text.splitlines():
        m = re.match(r"^(- \[[^\]]+\]\([^)]+\)\s*-\s*)(.+)$", line)
        if not m:
            lines.append(line); continue
        lines.append(m.group(1) + _translate(m.group(2)))
    return "\n".join(lines)

def main():
    today = datetime.now(CST).strftime("%Y-%m-%d")
    parts = [f"# 每日情报 {today}"]
    for title, fn in [("🏁 未来两周 CTF 比赛", ctf_events), ("🎁 free-for-dev 新增免费资源", lambda: to_zh(free_for_dev()))]:
        try:
            parts.append(f"## {title}\n\n{fn()}")
        except Exception as ex:
            parts.append(f"## {title}\n\n抓取失败：{ex}")
    body = "\n\n".join(parts)
    print(body)
    repo, tok = os.getenv("GITHUB_REPOSITORY"), os.getenv("GITHUB_TOKEN")
    if repo and tok and "--no-issue" not in sys.argv:
        data = json.dumps({"title": f"每日情报 {today}", "body": body}).encode()
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}/issues", data=data, method="POST",
                                     headers={**UA, "Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
        urllib.request.urlopen(req, timeout=30)

if __name__ == "__main__":
    main()
