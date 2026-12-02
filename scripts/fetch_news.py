#!/usr/bin/env python3
"""Fetch pet news headlines (title + link + thumbnail URL only) and write news.json.
Run by GitHub Actions every 3 hours. Uses only the Python standard library.

Sources: Japanese pet media. Their own RSS is used when it exists; otherwise the
site's articles are found through a Google News "site:" search RSS.
Article text and photos are NOT copied: the site shows the title, the source name,
the publisher's own thumbnail URL and a link to the original article."""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

MAX_ITEMS = 40
MAX_AGE_DAYS = 14          # older articles are dropped (some sources mix in years-old pages)
PER_SOURCE = 12            # so one busy source does not push out all the others
PET_WORDS = re.compile(r"犬|猫|ねこ|ネコ|いぬ|イヌ|ペット|動物|わんこ|にゃん|うさぎ|ウサギ|フェレット|ハムスター|インコ|鳥|爬虫類|保護|獣医")

# name: shown on the site / site: Google News "site:" query / own: publisher RSS (preferred)
# pet_only: keep only titles with pet words (for general-interest sites)
SOURCES = [
    {"name": "わんちゃんホンポ", "site": "wanchan.jp"},
    {"name": "ねこちゃんホンポ", "site": "nekochan.jp"},
    {"name": "sippo", "site": "sippo.asahi.com"},
    {"name": "いぬのきもち・ねこのきもち", "site": "pet.benesse.ne.jp"},
    {"name": "ねこうぇぶ", "site": "nekoweb.jp", "own": "https://nekoweb.jp/feed"},
    {"name": "Cat Press", "site": "cat-press.com", "own": "https://cat-press.com/feed"},
    {"name": "もふたん", "site": "mofutan.net", "own": "https://mofutan.net/feed", "pet_only": True},
]

def gnews_url(site):
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": "site:%s when:%dd" % (site, MAX_AGE_DAYS), "hl": "ja", "gl": "JP", "ceid": "JP:ja"})

CONTENT_NS = "{http://purl.org/rss/1.0/modules/content/}encoded"
MEDIA_NS = "{http://search.yahoo.com/mrss/}"

def item_image(it):
    """Thumbnail URL from a publisher RSS item (media:content, enclosure, or first <img>)."""
    for tag in (MEDIA_NS + "content", MEDIA_NS + "thumbnail", "enclosure"):
        for el in it.iter(tag):
            u = el.get("url") or ""
            typ = el.get("type") or ""
            medium = el.get("medium") or ""
            # media:thumbnail is always an image; others must say image in type or medium
            is_img = tag.endswith("thumbnail") or typ.startswith("image/") or medium == "image" \
                or (not typ and not medium and re.search(r"\.(jpe?g|png|webp|gif)(\?|$)", u, re.I))
            if u.startswith("https://") and is_img:
                return u
    for tag in (CONTENT_NS, "description"):
        # exact "src" attribute only (not data-src / data-lazy-src)
        m = re.search(r'<img\b[^>]*?\ssrc=["\'](https://[^"\']+)["\']', it.findtext(tag) or "", re.I)
        if m:
            return unescape(m.group(1))
    return ""

def parse(xml_bytes, src):
    out = []
    root = ET.fromstring(xml_bytes)
    for it in root.iter("item"):
        title = unescape((it.findtext("title") or "").strip())
        link = (it.findtext("link") or "").strip()
        pub = it.findtext("pubDate")
        src_el = it.find("source")
        gsrc = (src_el.text or "").strip() if src_el is not None else ""
        for tail in {gsrc, src["name"], src["site"]} - {""}:
            if title.endswith(" - " + tail):
                title = title[: -len(" - " + tail)].rstrip()
        if not (title and link.startswith("http") and pub):
            continue
        if src.get("pet_only") and not PET_WORDS.search(title):
            continue
        try:
            ts = int(parsedate_to_datetime(pub).astimezone(timezone.utc).timestamp() * 1000)
        except Exception:
            continue
        x = {"title": title, "source": src["name"], "url": link, "ts": ts}
        # Google News items: leave img empty so add_images() also resolves the publisher URL
        img = "" if "news.google.com" in link else item_image(it)
        if img:
            x["img"] = img
        out.append(x)
    return out

def fetch_source(src):
    """Publisher RSS first; Google News site: search as a fallback."""
    urls = ([src["own"]] if src.get("own") else []) + [gnews_url(src["site"])]
    for u in urls:
        got = None
        waits = [3, 15, 40]               # Google News answers 429 if asked too fast: wait and retry
        for k in range(len(waits)):
            if "news.google.com" in u:
                time.sleep(waits[k])      # always leave a gap between Google News requests
            try:
                got = parse(http_get(u, limit=3_000_000, timeout=30), src)
                break
            except urllib.error.HTTPError as e:
                log("feed failed", src["name"], u[:60], repr(e)[:100])
                if e.code != 429 or "news.google.com" not in u:
                    break
                ra = (e.headers.get("Retry-After") or "").strip() if e.headers else ""
                if ra.isdigit() and k + 1 < len(waits):
                    waits[k + 1] = min(max(int(ra), waits[k + 1]), 120)   # server's wait time, at most 2 minutes
            except Exception as e:
                log("feed failed", src["name"], u[:60], repr(e)[:100])
                break
        if got is None:
            continue
        fresh = [x for x in got if x["ts"] >= CUTOFF]
        log("feed", src["name"], "own" if u == src.get("own") else "google", "items", len(got), "fresh", len(fresh))
        if fresh:
            return fresh
    return []

LOG = []
def log(*a):
    m = " ".join(str(x) for x in a)
    print(m, file=sys.stderr)
    LOG.append(m)

UA = {"User-Agent": "Mozilla/5.0 (MungCat news bot)"}
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
GN_DEBUG = [0]
GN_FAIL = [0]

def http_get(url, limit=500_000, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA, "Accept-Language": "ja,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(limit)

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

CUTOFF = int((datetime.now(timezone.utc).timestamp() - MAX_AGE_DAYS * 86400) * 1000)

def norm(t):
    return re.sub(r"[\s「」『』【】（）()！!？?…・、。,.\-－—~〜]", "", t)

def main():
    allx = []
    for src in SOURCES:
        allx += fetch_source(src)
    # newest first, so the newest copy wins when two headlines are the same
    allx.sort(key=lambda x: -x["ts"])
    items, seen, per = [], set(), {}
    for x in allx:
        key = norm(x["title"])
        if key in seen or per.get(x["source"], 0) >= PER_SOURCE:
            continue
        seen.add(key)
        per[x["source"]] = per.get(x["source"], 0) + 1
        items.append(x)
    items = items[:MAX_ITEMS]
    add_images(items)
    if not items:
        log("no items fetched; keeping previous news.json")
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
