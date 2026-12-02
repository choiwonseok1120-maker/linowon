#!/usr/bin/env python3
"""Fetch pet-related news headlines (title + link only) and write news.json.
Run by GitHub Actions every 3 hours. Uses only the Python standard library."""
import json, os, re, sys, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

QUERIES = ["ペット 犬 猫", "保護犬 保護猫", "ペット 防災", "動物病院 ペット", "フェレット うさぎ 爬虫類 ペット"]
MAX_ITEMS = 40

def feed_url(q):
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q + " when:7d", "hl": "ja", "gl": "JP", "ceid": "JP:ja"})

def parse(xml_bytes):
    out = []
    root = ET.fromstring(xml_bytes)
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = it.findtext("pubDate")
        src_el = it.find("source")
        source = (src_el.text or "").strip() if src_el is not None else ""
        if source and title.endswith(" - " + source):
            title = title[: -len(" - " + source)].rstrip()
        if not (title and link.startswith("http") and pub):
            continue
        try:
            ts = int(parsedate_to_datetime(pub).astimezone(timezone.utc).timestamp() * 1000)
        except Exception:
            continue
        out.append({"title": title, "source": source or "News", "url": link, "ts": ts})
    return out

LOG = []
def log(*a):
    m = " ".join(str(x) for x in a)
    print(m, file=sys.stderr)
    LOG.append(m)

UA = {"User-Agent": "Mozilla/5.0 (MungCat news bot)"}
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
GN_DEBUG = [0]
GN_FAIL = [0]
EXCITE_LIST = "https://www.excite.co.jp/news/pet/"
MAX_PAGES = 15

def http_get(url, limit=500_000, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA, "Accept-Language": "ja,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(limit)

def article_links(listing_html):
    seen, out = set(), []
    for m in re.finditer(r'(?:https?:)?(?://www\.excite\.co\.jp)?/news/article/([A-Za-z0-9_\-]+)/?', listing_html):
        slug = m.group(1)
        if slug in seen:
            continue
        seen.add(slug)
        out.append("https://www.excite.co.jp/news/article/%s/" % slug)
    return out[:MAX_PAGES]

def meta(html, *names):
    for n in names:
        for pat in (r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]+content=["\']([^"\']*)["\']' % re.escape(n),
                    r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:property|name)=["\']%s["\']' % re.escape(n)):
            m = re.search(pat, html, re.I)
            if m and m.group(1).strip():
                return m.group(1).strip()
    return ""

def unescape(s):
    import html as h
    return h.unescape(s)

def parse_article(url, html):
    title = unescape(meta(html, "og:title", "twitter:title"))
    title = re.sub(r"\s*[|｜]\s*(?:Excite|エキサイト).*$", "", title).strip()
    img = unescape(meta(html, "og:image", "twitter:image"))
    if img.startswith("//"):
        img = "https:" + img
    if not img.startswith("https://"):
        img = ""
    pub = meta(html, "article:published_time", "pubdate", "date")
    ts = None
    if pub:
        try:
            ts = int(datetime.fromisoformat(pub.replace("Z", "+00:00")).timestamp() * 1000)
        except Exception:
            ts = None
    if ts is None:
        ts = int(datetime.now(timezone.utc).timestamp() * 1000)
    source = unescape(meta(html, "og:site_name")) or "Excite ニュース"
    if not title:
        return None
    return {"title": title, "source": source, "url": url, "ts": ts, "img": img}


import base64, time

def gn_id(url):
    m = re.search(r"/articles/([^/?]+)", url)
    return m.group(1) if m else ""

def resolve_google(url):
    """Resolve a news.google.com/rss/articles/... link to the publisher URL (best effort)."""
    if "news.google.com" not in url:
        return url
    gid = gn_id(url)
    if not gid:
        return ""
    try:
        raw = base64.urlsafe_b64decode(gid + "=" * (-len(gid) % 4))
        m = re.search(rb"https?://[^\x00-\x20\"<>]+", raw)
        if m:
            return m.group(0).decode("utf-8", "ignore")
    except Exception:
        pass
    try:
        sg = ts = None
        for pu in ("https://news.google.com/articles/" + gid + "?hl=ja&gl=JP&ceid=JP:ja",
                   "https://news.google.com/rss/articles/" + gid + "?hl=ja&gl=JP&ceid=JP:ja"):
            req = urllib.request.Request(pu, headers={"User-Agent": BROWSER_UA, "Accept-Language": "ja,en;q=0.8",
                                                      "Cookie": "CONSENT=YES+cb; SOCS=CAI"})
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    html = r.read(1_500_000).decode("utf-8", "replace")
                    final = r.geturl()
            except Exception as e:
                log("gn page failed", pu[:50], repr(e)[:80])
                continue
            sg = re.search(r'data-n-a-sg="([^"]+)"', html)
            ts = re.search(r'data-n-a-ts="([^"]+)"', html)
            if sg and ts:
                break
            if GN_DEBUG[0] < 2:
                GN_DEBUG[0] += 1
                log("gn debug", pu[:45], "len", len(html), "final", final[:70], "has_attr", "data-n-a" in html, "consent", "consent" in html.lower(), "head", re.sub(r"\s+", " ", html[:160]))
        if not (sg and ts):
            return ""
        inner = json.dumps(["garturlreq", [["X", "X", ["X", "X"], None, None, 1, 1, "US:en", None, 1, None, None, None, None, None, 0, 1], "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0], gid, int(ts.group(1)), sg.group(1)], separators=(",", ":"))
        body = urllib.parse.urlencode({"f.req": json.dumps([[["Fbv4je", inner, None, "generic"]]], separators=(",", ":"))}).encode()
        req = urllib.request.Request("https://news.google.com/_/DotsSplashUi/data/batchexecute", data=body,
                                     headers={**UA, "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"})
        with urllib.request.urlopen(req, timeout=10) as r:
            txt = r.read().decode("utf-8", "replace")
        part = txt.split("\n\n", 1)[1]
        arr = json.loads(part)
        out = json.loads(arr[0][2])
        u = out[1]
        return u if isinstance(u, str) and u.startswith("http") else ""
    except Exception as e:
        log("gn resolve failed", gid[:12], repr(e)[:120])
        return ""

def og_image(url):
    try:
        html = http_get(url, limit=250_000, timeout=10).decode("utf-8", "replace")
    except Exception as e:
        log("og fetch failed", url[:60], repr(e)[:80])
        return ""
    img = unescape(meta(html, "og:image", "twitter:image", "twitter:image:src"))
    if img.startswith("//"):
        img = "https:" + img
    elif img.startswith("/"):
        pu = urllib.parse.urlparse(url)
        img = "%s://%s%s" % (pu.scheme, pu.netloc, img)
    return img if img.startswith("https://") else ""

def add_images(items, limit=24, budget=240):
    t0 = time.time()
    ok = 0
    for it in items[:limit]:
        if it.get("img") or time.time() - t0 > budget:
            continue
        if GN_FAIL[0] >= 3 and "news.google.com" in it["url"]:
            continue
        real = resolve_google(it["url"])
        if not real:
            if "news.google.com" in it["url"]:
                GN_FAIL[0] += 1
            continue
        if "news.google.com" not in real:
            it["url"] = real
        img = og_image(real)
        if img:
            it["img"] = img
            ok += 1
    log("images found", ok, "of", min(limit, len(items)))

def excite_items():
    out = []
    try:
        html = http_get(EXCITE_LIST).decode("utf-8", "replace")
        links = article_links(html)
        log("excite list bytes", len(html), "article links", len(links))
    except Exception as e:
        log("excite list failed", repr(e))
        return out
    for u in links:
        try:
            it = parse_article(u, http_get(u).decode("utf-8", "replace"))
            if it:
                out.append(it)
        except Exception as e:
            log("skip", u, repr(e))
    return out

def main():
    items, seen = [], set()
    for x in excite_items():
        seen.add(x["title"])
        items.append(x)
    for q in QUERIES:
        try:
            req = urllib.request.Request(feed_url(q), headers={"User-Agent": "Mozilla/5.0 (MungCat news bot)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                got = parse(r.read())
        except Exception as e:
            log("skip google", q, repr(e))
            continue
        for x in got:
            key = x["title"]
            if key in seen:
                continue
            seen.add(key)
            items.append(x)
    items.sort(key=lambda x: -x["ts"])
    items = items[:MAX_ITEMS]
    add_images(items)
    if not items:
        print("no items fetched; keeping previous news.json", file=sys.stderr)
        return
    data = {"updated": int(datetime.now(timezone.utc).timestamp() * 1000), "items": items}
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    log("wrote", len(items), "items;", sum(1 for x in items if x.get("img")), "with image")

if __name__ == "__main__":
    try:
        main()
    finally:
        with open("fetch_log.txt", "w", encoding="utf-8") as f:
            f.write(datetime.now(timezone.utc).isoformat() + "\n" + "\n".join(LOG) + "\n")
