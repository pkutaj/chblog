"""c.house helpers (Okta cookie from $CHOUSE_COOKIE)."""
import os, sys
import urllib.request, urllib.error, json

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None

def _cookie():
    c = os.environ.get("CHOUSE_COOKIE")
    f = os.path.expanduser("~/.chouse.cookie")
    if not c and os.path.exists(f): c = open(f).read().strip()
    if not c: sys.exit("no c.house cookie: put it in ~/.chouse.cookie (name=value, bare value, or Netscape cookies.txt)")
    jar = [l.split("\t") for l in c.splitlines() if l.strip() and not l.startswith("# ") and l.count("\t") >= 6]
    if jar: return "; ".join(f"{x[5]}={x[6].strip()}" for x in jar if "c.house" in x[0])
    return c if "=" in c else "auth=" + c   # c.house session cookie is named `auth`

def chouse_sql(sql):
    req = urllib.request.Request("https://c.house/query", data=sql.encode(), method="POST", headers={
        "Content-Type": "text/plain;charset=UTF-8", "Origin": "https://c.house",
        "Referer": "https://c.house/", "Cookie": _cookie(),
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130 Safari/537.36"})
    try:
        return urllib.request.build_opener(_NoRedirect).open(req, timeout=20).read().decode()
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307): sys.exit("c.house cookie expired (Okta redirect) - refresh ~/.chouse.cookie")
        sys.exit(f"c.house HTTP {e.code}: {e.read().decode()[:300]}")

def q(v): return "'" + v.replace("\\", "\\\\").replace("'", "\\'") + "'"

def chouse_get(name):
    r = json.loads(chouse_sql(f"SELECT long_url, is_public FROM chouse.urls WHERE short_id = {q(name)} ORDER BY created_at DESC LIMIT 1 FORMAT JSON"))
    return r["data"][0] if r["data"] else None

def chouse_set(name, url, public):
    row = json.dumps({"short_id": name, "long_url": url, "is_public": public})
    chouse_sql(f"INSERT INTO chouse.urls (short_id, long_url, is_public) FORMAT JSONEachRow {row}")

