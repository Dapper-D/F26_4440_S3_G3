import csv
import html
import argparse
import subprocess
import sys
import tarfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
APPS = ["Reddit", "Instagram", "Discord", "Session"]
APP_NAMES = {"com.discord": "Discord", "network.loki.messenger": "Session"}
COLOURS = {"Reddit": "#ffe5d9", "Instagram": "#fde2f3", "Discord": "#e0e7ff", "Session": "#dcfce7"}
COLUMNS = ["time", "time_basis", "app", "type", "sender", "content", "source", "examiner"]
CATEGORIES = {
    "Direct message": "Messages", "Comment": "Messages",
    "account id": "Accounts", "account field": "Accounts", "Follow": "Accounts", "Profile visited": "Accounts",
    "voice recording": "Media", "attachment blob (encrypted)": "Media", "Post": "Media", "Stories loaded": "Media",
    "encryption secret (present)": "Tokens and keys", "passphrase setting": "Tokens and keys",
    "Post opened": "Activity", "Post saved": "Activity", "Upvote": "Activity", "Downvote": "Activity",
    "message database": "App storage", "databases present": "App storage",
}
CATEGORY_ORDER = ["Messages", "Accounts", "Media", "Tokens and keys", "Activity", "App storage"]


def run(command):
    print("> " + " ".join(command), flush=True)
    subprocess.run(command, check=True)


def skip_links(member, path):
    if member.issym() or member.islnk():
        return None
    return tarfile.data_filter(member, path)


def unpack(archives, target):
    if (target / "data" / "data").exists():
        return target / "data" / "data"
    target.mkdir(parents=True, exist_ok=True)
    for archive in archives:
        with tarfile.open(archive) as tar:
            tar.extractall(target, filter=skip_links)
    return target / "data" / "data"


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def evidence_times(archives):
    times = {}
    for archive in archives:
        with tarfile.open(archive) as tar:
            for member in tar.getmembers():
                times[member.name.split("data/data/", 1)[-1]] = member.mtime
    return times


def utc(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def nana_rows(path):
    return [{
        "time": r["time"],
        "time_basis": "recorded by app" if r["time"] else "no time stored",
        "app": r["app"], "type": r["type"], "sender": r["sender"],
        "content": r["content"], "source": r["source"], "examiner": "Nana Adjedu",
    } for r in read_csv(path)]


def dapo_rows(path, times):
    rows = []
    for r in read_csv(path):
        source = r["source"].replace("\\", "/")
        if source == "shared_prefs":
            source = f"{r['app']}/shared_prefs/{r['app']}_preferences.xml"
        stamp = times.get(source)
        rows.append({
            "time": utc(stamp) if stamp else "",
            "time_basis": "file time on device (approx.)" if stamp else "no time stored",
            "app": APP_NAMES.get(r["app"], r["app"]), "type": r["type"], "sender": "",
            "content": r["value"], "source": r["source"], "examiner": "Omoworare Dapo",
        })
    return rows


def hide_names(rows, names):
    for r in rows:
        for c in COLUMNS:
            for name in names:
                r[c] = r[c].replace(name, "real_account")
    return rows


def table(headers, rows, colour_by=None):
    head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    body = ""
    for row in rows:
        style = f' style="background:{COLOURS.get(row[colour_by], "#fff")}"' if colour_by is not None else ""
        body += f"<tr{style}>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in row) + "</tr>"
    return f"<table><tr>{head}</tr>{body}</table>"


def summary_section(rows):
    counts = defaultdict(Counter)
    for r in rows:
        counts[r["app"]][CATEGORIES.get(r["type"], "Activity")] += 1
    data = [[app] + [counts[app][c] for c in CATEGORY_ORDER] + [sum(counts[app].values())] for app in APPS]
    return table(["App"] + CATEGORY_ORDER + ["Total"], data, colour_by=0)


def tools_section(log):
    data = []
    for app in APPS:
        actions = [a for a in log if a["app"] == app]
        line = [app, len(actions)]
        for tool in ["andriller", "aleapp", "our_parser"]:
            yes = sum(a[tool] == "Yes" for a in actions)
            part = sum(a[tool] == "Partial" for a in actions)
            line.append(f"{yes} yes, {part} partial")
        data.append(line)
    return table(["App", "Logged actions", "Andriller", "ALEAPP", "Our parsers"], data, colour_by=0)


def missing_section(log):
    data = [[a["app"], a["id"], a["action"], a["examiner"]] for a in log
            if a["aleapp"] == "No" and a["andriller"] == "No" and a["our_parser"] == "No"]
    return len(data), table(["App", "Log ID", "Action", "Examiner"], data, colour_by=0)


def parser_only_section(log):
    data = []
    for a in log:
        if a["our_parser"] in ("Yes", "Partial") and a["aleapp"] == "No" and a["andriller"] == "No":
            data.append([a["app"], a["id"], a["action"], a["our_parser"], a["examiner"]])
    return len(data), table(["App", "Log ID", "Action", "Our parsers", "Examiner"], data, colour_by=0)


def write_html(rows, log, path):
    missing_count, missing_table = missing_section(log)
    extra_count, extra_table = parser_only_section(log)
    timeline = table(COLUMNS, [[r[c] for c in COLUMNS] for r in rows], colour_by=2)
    page = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Group 3 integrated report</title>
<style>
body {{ font-family: Arial, sans-serif; margin: 24px; max-width: 1400px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 13px; margin-bottom: 28px; }}
th, td {{ border: 1px solid #ccc; padding: 6px; text-align: left; vertical-align: top; }}
th {{ background: #333; color: #fff; }}
</style></head><body>
<h1>Group 3 integrated report: Reddit, Instagram, Discord, Session</h1>
<p>Generated {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")} by gp3_report.py from the acquired evidence of all four apps.
Reddit and Instagram: Nana Adjedu. Discord and Session: Omoworare Dapo.</p>
<h2>1. Summary per app</h2>
<p>Artifacts our parsers recovered, grouped by kind.</p>
{summary_section(rows)}
<h2>2. What each tool recovered</h2>
<p>Each logged test action scored against Andriller, ALEAPP and our own parsers.</p>
{tools_section(log)}
<h2>3. Logged actions no method recovered ({missing_count})</h2>
{missing_table}
<h2>4. Found only by our parsers ({extra_count})</h2>
<p>Logged actions that ALEAPP and Andriller both missed, but our own parsers recovered.</p>
{extra_table}
<h2>5. Combined timeline ({len(rows)} artifacts, UTC)</h2>
<p>"recorded by app" times come from inside the app databases. "file time on device (approx.)" is when the phone last wrote the file, before acquisition; Discord and Session keep no readable event times. Rows with no time stored are at the end.</p>
{timeline}
</body></html>"""
    Path(path).write_text(page, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dapo-evidence", nargs="*", default=[str(HERE / "evidence" / "discord_data.tar.gz"), str(HERE / "evidence" / "session_data.tar.gz")])
    ap.add_argument("--log", default=str(HERE / "activity_log.csv"))
    ap.add_argument("--hide", nargs="*", default=[])
    args = ap.parse_args()

    dapo_data = unpack(args.dapo_evidence, Path("working/dapo"))
    run([sys.executable, "parser.py"])
    run([sys.executable, str(HERE / "gp3_parser.py"), str(dapo_data), "-o", "gp3_parser_output.csv"])

    rows = nana_rows("timeline.csv") + dapo_rows("gp3_parser_output.csv", evidence_times(args.dapo_evidence))
    rows = hide_names(rows, args.hide)
    rows.sort(key=lambda r: (r["time"] == "", r["time"]))

    with open("F26_4440_G3_CombinedTimeline.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    write_html(rows, read_csv(args.log), "F26_4440_G3_IntegratedReport.html")

    print()
    for app in APPS:
        print(f"{app:10} {sum(r['app'] == app for r in rows)} artifacts")
    print(f"\nSaved F26_4440_G3_CombinedTimeline.csv and F26_4440_G3_IntegratedReport.html ({len(rows)} artifacts)")


main()
