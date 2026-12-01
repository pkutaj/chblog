"""CI: refresh chblog -> single-file page -> pastila.nl -> c.house/blog (both rows)."""
import os, sys, subprocess, hashlib, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pastila_nl, chouse
STATE = os.path.join(ROOT, ".published_hash"); NAME = "blog"
subprocess.run([sys.executable, "build.py", "--refresh"], cwd=ROOT, check=True)
posts = open(f"{ROOT}/posts.json").read().replace("</", "<\\/")
page = open(f"{ROOT}/index.html").read()
old = "await (await fetch('posts.json')).json()"
assert old in page, "index.html fetch line changed"
page = page.replace(old, posts)
h = hashlib.sha256(page.encode()).hexdigest()
if os.path.exists(STATE) and open(STATE).read() == h and os.environ.get("FORCE") != "1":
    print("unchanged"); sys.exit(0)
stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
page = page.replace("<ul id=list>", f'<div style="margin:0 0 1em;opacity:.6">last update: {stamp}</div>\n<ul id=list>', 1)
url = pastila_nl.upload(page)
chouse.chouse_set(NAME, url, False); chouse.chouse_set(NAME, url, True)
got = chouse.chouse_get(NAME)
assert got and got["long_url"] == url, f"c.house lookup mismatch: {got}"
open(STATE, "w").write(h)
print(f"https://c.house/{NAME} -> {url}")
