import json, os, re, subprocess, urllib.parse, urllib.request

# 只在抓到「還沒有的影片」時才加進 data.json（只增不減），寫入時依日期由新到舊排序
LISTS = {
    "love": ["PLYfJOvcvKb2QSiv6qXUbQojMBKEZt_LMG"],                                        # 慈濟充滿愛
    "story": ["PLYfJOvcvKb2Seuo-c2W3VAwDL49qbUlw7", "PLYfJOvcvKb2SjeXBJt7q3LsiaQVVFLxMF"],  # 證嚴上人說故事（新、舊）
}
CHANNEL = "UCpz7JeXgdtx9IbMxxwQrX5Q"                # dennyyang666（傳法健身）
BAD = ("Private video", "Deleted video")
KEY = os.environ.get("YT_KEY")


def api(path, **q):
    q["key"] = KEY
    return json.load(urllib.request.urlopen("https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)))


def api_playlist(pl):
    items, tok = [], ""
    while True:
        d = api("playlistItems", part="snippet,contentDetails", maxResults=50, playlistId=pl, pageToken=tok)
        items += [[i["snippet"]["resourceId"]["videoId"], i["snippet"]["title"],
                   (i.get("contentDetails", {}).get("videoPublishedAt") or "")[:10].replace("-", "")] for i in d["items"]]
        tok = d.get("nextPageToken")
        if not tok:
            return items


def secs(iso):
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    h, mi, s = (int(x or 0) for x in m.groups()) if m else (0, 0, 0)
    return h * 3600 + mi * 60 + s


def api_channel():
    rows = api_playlist("UU" + CHANNEL[2:])
    out = []
    for i in range(0, len(rows), 50):
        part = rows[i:i + 50]
        d = api("videos", part="contentDetails", id=",".join(r[0] for r in part))
        dur = {v["id"]: secs(v["contentDetails"]["duration"]) for v in d["items"]}
        out += [[r[0], r[1], dur.get(r[0], 0)] for r in part]
    return out


def ytdlp(url):
    r = subprocess.run(["yt-dlp", "--flat-playlist", "-J", url], capture_output=True, text=True, check=True)
    return [e for e in json.loads(r.stdout)["entries"] if e and e.get("id")]


def get_list(pl):
    if KEY:
        return api_playlist(pl)
    return [[e["id"], e.get("title") or "", ""] for e in ytdlp("https://www.youtube.com/playlist?list=" + pl)]


def get_dance():
    if KEY:
        return api_channel()
    return [[e["id"], e.get("title") or "", int(e.get("duration") or 0)] for e in ytdlp("https://www.youtube.com/channel/" + CHANNEL + "/videos")]


def dkey(r):   # 排序用日期：標題日期 > 上傳日期 > 當作舊片
    m = re.search(r"(20\d{2})\D?(\d{1,2})\D?(\d{1,2})", r[1])
    if m:
        return "%s%02d%02d" % (m[1], int(m[2]), int(m[3]))
    return r[2] if re.fullmatch(r"\d{8}", str(r[2] if len(r) > 2 else "")) else "20230101"


try:
    old = json.load(open("data.json", encoding="utf-8"))
except Exception:
    old = {}
out = {k: list(v) for k, v in old.items()}

for k, pls in LISTS.items():
    known = {r[0] for r in out.get(k, [])}
    new = []
    for pl in pls:
        try:
            for r in get_list(pl):
                if r[0] not in known and r[1] not in BAD:
                    known.add(r[0]); new.append(r)
        except Exception as e:
            print("failed", k, pl, e)
    print(k, "new:", len(new))
    if new:
        out[k] = sorted(new + out.get(k, []), key=dkey, reverse=True)

try:
    rows = [r for r in get_dance() if r[1] not in BAD]
    if rows and rows != out.get("dance"):
        out["dance"] = rows               # 傳法健身以頻道最新為準
    print("dance", len(rows))
except Exception as e:
    print("failed dance", e)

if out != old:                            # 沒有變動就不寫檔，也就不會產生 commit
    json.dump(out, open("data.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("data.json updated")
else:
    print("no change")
