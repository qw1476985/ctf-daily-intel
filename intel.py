"""每日情报：近期 CTF 比赛 + free-for-dev 新增免费资源，生成 Markdown 并（在 Actions 里）开一个 Issue 推送到邮箱。"""
import json, os, re, sys, time, urllib.request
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

def to_zh(text):
    """用 GitHub Models（Actions 自带 GITHUB_TOKEN，免费）把英文翻成中文；失败就返回原文。"""
    tok = os.getenv("GITHUB_TOKEN")
    if not tok or not text.strip():
        return text
    prompt = ("把下面 Markdown 列表逐条翻译成简体中文。保留每条开头的 [名称](链接) 原样不译，"
              "只翻译后面的说明，保持一行一条、格式不变，不要加任何额外内容：\n\n" + text)
    data = json.dumps({"model": "openai/gpt-4o-mini", "temperature": 0,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://models.github.ai/inference/chat/completions", data=data, method="POST",
                                 headers={**UA, "Authorization": f"Bearer {tok}", "Content-Type": "application/json",
                                          "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    raw = ""
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read().decode()
            out = json.loads(raw)["choices"][0]["message"]["content"].strip()
        return out or text
    except Exception as ex:
        body = getattr(ex, "read", lambda: b"")().decode(errors="ignore") if hasattr(ex, "read") else raw
        print(f"[翻译失败，保留英文] {ex} | {body[:300]!r}", file=sys.stderr)
        return text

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
