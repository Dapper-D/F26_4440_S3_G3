import sqlite3
import json
import csv
import re
import base64
import struct
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

IG_APP = Path("working/instagram/com.instagram.android")
RD_APP = Path("working/reddit/com.reddit.frontpage")
IG = IG_APP / "databases"
RD = RD_APP / "databases"

names = {}


def open_db(path):
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def to_time(value, unit):
    if value is None:
        return ""
    seconds = int(value) / unit
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def row(time, app, kind, sender, content, source):
    return {"time": time, "app": app, "type": kind, "sender": sender, "content": content, "source": source}


def instagram_messages():
    rows = []
    db = open_db(IG / "direct.db")
    for (info,) in db.execute("SELECT thread_info FROM threads"):
        t = json.loads(info)
        for person in [t["inviter"]] + t["recipients"]:
            names[person["id"]] = person["username"]
        for person in t["recipients"]:
            if person.get("friendship_status", {}).get("following"):
                rows.append(row("", "Instagram", "Follow", "tealkettle_88",
                                f"follows {person['username']} (mutual: {person['friendship_status'].get('followed_by')})",
                                "direct.db / threads.thread_info"))
    for text, msg in db.execute("SELECT text, message FROM messages"):
        m = json.loads(msg)
        rows.append(row(to_time(m["timestamp_in_micro"], 1_000_000), "Instagram", "Direct message",
                        names.get(m["user_id"], m["user_id"]), text, "direct.db / messages"))
    db.close()
    return rows


def instagram_stories():
    rows = []
    for path in IG.glob("user_reel_medias_room_db_*"):
        if path.suffix or path.name.endswith(("-wal", "-shm", "-journal")):
            continue
        db = open_db(path)
        for stored, data in db.execute("SELECT stored_time, data FROM user_reel_medias"):
            d = json.loads(data)
            owner = d["medias"][0]["user"]
            names[str(owner["id"])] = owner["username"]
            rows.append(row(to_time(stored, 1000), "Instagram", "Stories loaded", owner["username"],
                            f"{len(d['medias'])} stories", f"{path.name} / user_reel_medias"))
            if owner["friendship_status"].get("following"):
                rows.append(row("", "Instagram", "Follow", "tealkettle_88", f"follows {owner['username']}",
                                f"{path.name} / user_reel_medias"))
        db.close()
    return rows


def read_strings(data, key):
    values = []
    for m in re.finditer(re.escape(key) + b"s", data):
        if m.start() > 0 and re.match(rb"[A-Za-z_]", data[m.start() - 1:m.start()]):
            continue
        i = m.end()
        for size in (8, 2, 1):
            n = int.from_bytes(data[i:i + size], "little")
            raw = data[i + size:i + size + n]
            if 0 < n < 2000 and len(raw) == n:
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                if text.isprintable():
                    values.append(text)
                    break
    return values


def first(values, pattern=r"."):
    for v in values:
        if re.search(pattern, v):
            return v
    return ""


def read_uint(data, key):
    i = data.find(key)
    if i == -1:
        return None
    return struct.unpack("<I", data[i + len(key):i + len(key) + 4])[0]


def instagram_posts():
    rows = []
    for path in (IG_APP / "cache" / "ig_pando_response_cache").rglob("*"):
        if not path.is_file():
            continue
        data = path.read_bytes()
        if b"profile_timeline" not in data or b"XDTCommentDict" not in data:
            continue
        caption = first(read_strings(data, b"text"))
        media = first(read_strings(data, b"strong_id__"), r"^\d+_\d+$")
        owner = first(read_strings(data, b"username"))
        taken = read_uint(data, b"taken_atl")
        loaded = ""
        token = re.search(rb"(eyJ2ZXJzaW9u[A-Za-z0-9+/=]+)", data)
        if token:
            payload = json.loads(base64.b64decode(token.group(1) + b"=="))
            loaded_ms = int(payload["payload"]["server_token"].split("|")[0])
            loaded = to_time(loaded_ms, 1000)
            if taken and abs(taken - loaded_ms / 1000) > 30 * 86400:
                taken = None
        rows.append(row(to_time(taken, 1) if taken else loaded, "Instagram", "Post",
                        owner,
                        f"caption: {caption}; media id {media}"
                        + ("" if taken else "; time = profile loaded"),
                        f"cache/ig_pando_response_cache/{path.name}"))
    return rows


def instagram_profile_visits():
    rows = []
    seen = set()
    folder = IG_APP / "cache" / "quickpromotion_sdk"
    if not folder.exists():
        return rows
    for path in folder.iterdir():
        name = unquote(unquote(path.name))
        match = re.search(r"other_profile_igid:(\d+)\|profile_click_source:([a-z_]+)", name)
        if match and match.group(1) not in seen:
            seen.add(match.group(1))
            who = names.get(match.group(1), match.group(1))
            full = os.path.abspath(path)
            if os.name == "nt":
                full = "\\\\?\\" + full
            rows.append(row(to_time(os.stat(full).st_mtime, 1), "Instagram", "Profile visited", "tealkettle_88",
                            f"opened {who}'s profile from {match.group(2)}", "cache/quickpromotion_sdk (file name, file time)"))
    return rows


def reddit_dbs():
    for path in sorted(RD.glob("reddit_db_*")):
        if not path.name.endswith(("-wal", "-shm", "-journal")):
            yield path


def reddit_titles(db):
    titles = {}
    for link_id, link_json in db.execute("SELECT linkId, linkJson FROM link"):
        if not link_json:
            continue
        j = json.loads(link_json)
        info = (j.get("title", ""), j.get("subreddit", ""), j.get("likes"))
        titles[link_id] = info
        titles[link_id.replace("t3_", "")] = info
        titles["t3_" + link_id.replace("t3_", "")] = info
    return titles


def reddit_activity():
    rows = []
    for path in reddit_dbs():
        try:
            rows += reddit_one_db(path)
        except sqlite3.Error as error:
            print(f"  skipped {path.name}: {error}")
    return rows


def reddit_one_db(path):
    rows = []
    user = path.name.replace("reddit_db_", "")
    db = open_db(path)
    titles = reddit_titles(db)
    query = "SELECT parentLinkId, readTimestampUtc, isRead, isSaved FROM link_mutations WHERE isSaved = 1 OR isRead = 1"
    for link_id, ts, is_read, is_saved in db.execute(query):
        title, sub, _ = titles.get(link_id, ("", "", None))
        kind = "Post saved" if is_saved == 1 else "Post opened"
        rows.append(row(to_time(ts, 1000), "Reddit", kind, user, f"{link_id} r/{sub}: {title}",
                        f"{path.name} / link_mutations"))
    for link_id, (title, sub, likes) in titles.items():
        if likes is not None and link_id.startswith("t3_"):
            rows.append(row("", "Reddit", "Upvote" if likes else "Downvote", user, f"{link_id} r/{sub}: {title}",
                            f"{path.name} / link.linkJson likes"))
    for (comment_json,) in db.execute("SELECT commentJson FROM comments"):
        c = json.loads(comment_json)
        rows.append(row(to_time(c.get("created_utc"), 1), "Reddit", "Comment", c.get("author", ""),
                        f"{c.get('body', '')} (on r/{c.get('subreddit', '')}: {c.get('link_title', '')})",
                        f"{path.name} / comments"))
    db.close()
    print(f"  {path.name}: {len(rows)} rows")
    return rows


def main():
    results = []
    for parser in [instagram_messages, instagram_stories, instagram_posts, instagram_profile_visits, reddit_activity]:
        try:
            found = parser()
            print(f"{parser.__name__}: {len(found)} rows")
            results += found
        except Exception as error:
            print(f"{parser.__name__}: FAILED ({error})")
    results.sort(key=lambda r: (r["time"] == "", r["time"]))
    with open("timeline.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["time", "app", "type", "sender", "content", "source"])
        writer.writeheader()
        writer.writerows(results)
    print(f"\nSaved {len(results)} rows to timeline.csv\n")
    for r in results:
        print(f"{r['time'] or '(no time)':24} {r['app']:9} {r['type']:16} {r['sender']:18} {r['content']}")


main()
