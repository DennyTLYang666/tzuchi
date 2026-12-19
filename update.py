import json, os, subprocess, urllib.parse, urllib.request

LISTS = {
    "love": "PLYfJOvcvKb2QSiv6qXUbQojMBKEZt_LMG",   # 慈濟充滿愛
    "story": "PLYfJOvcvKb2Seuo-c2W3VAwDL49qbUlw7",  # 證嚴上人說故事
}
BAD = ("Private video", "Deleted video")


def by_api(pl, key):
    items, tok = [], ""
    while True:
        q = urllib.parse.urlencode({"part": "snippet", "maxResults": 50, "playlistId": pl, "key": key, "pageToken": tok})
        d = json.load(urllib.request.urlopen("https://www.googleapis.com/youtube/v3/playlistItems?" + q))
        items += [[i["snippet"]["resourceId"]["videoId"], i["snippet"]["title"]] for i in d["items"]]
        tok = d.get("nextPageToken")
        if not tok:
            return items


def by_ytdlp(pl):
    r = subprocess.run(["yt-dlp", "--flat-playlist", "-J", "https://www.youtube.com/playlist?list=" + pl],
                       capture_output=True, text=True, check=True)
    return [[e["id"], e.get("title") or ""] for e in json.loads(r.stdout)["entries"] if e and e.get("id")]


try:
    out = json.load(open("data.json", encoding="utf-8"))
except Exception:
    out = {}
key = os.environ.get("YT_KEY")
for k, pl in LISTS.items():
    try:
        rows = by_api(pl, key) if key else by_ytdlp(pl)
        rows = [r for r in rows if r[1] not in BAD]
        if rows:
            out[k] = rows          # 抓不到時保留上次的資料
        print(k, len(rows))
    except Exception as e:
        print("failed", k, e)
json.dump(out, open("data.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
