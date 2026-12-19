import json, os, re, subprocess, urllib.parse, urllib.request

LISTS = {
    "love": "PLYfJOvcvKb2QSiv6qXUbQojMBKEZt_LMG",   # 慈濟充滿愛
    "story": "PLYfJOvcvKb2Seuo-c2W3VAwDL49qbUlw7",  # 證嚴上人說故事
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
        d = api("playlistItems", part="snippet", maxResults=50, playlistId=pl, pageToken=tok)
        items += [[i["snippet"]["resourceId"]["videoId"], i["snippet"]["title"]] for i in d["items"]]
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


def get(k):
    if k == "dance":
        if KEY:
            return api_channel()
        return [[e["id"], e.get("title") or "", int(e.get("duration") or 0)] for e in ytdlp("https://www.youtube.com/channel/" + CHANNEL + "/videos")]
    pl = LISTS[k]
    if KEY:
        return api_playlist(pl)
    return [[e["id"], e.get("title") or ""] for e in ytdlp("https://www.youtube.com/playlist?list=" + pl)]


try:
    out = json.load(open("data.json", encoding="utf-8"))
except Exception:
    out = {}
for k in ["love", "story", "dance"]:
    try:
        rows = [r for r in get(k) if r[1] not in BAD]
        if rows:
            out[k] = rows          # 抓不到時保留上次的資料
        print(k, len(rows))
    except Exception as e:
        print("failed", k, e)
json.dump(out, open("data.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
