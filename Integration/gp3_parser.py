#!/usr/bin/env python3
"""
GP3 cross-app forensic parser (Discord + Session).

Reads an extracted Android data tree (the .../data/data folder pulled from the
device) and reports the artifacts the two apps leave behind, in one table.

Usage:
    python gp3_parser.py <path to data/data>  [-o out.csv]

It does NOT decrypt anything. For Session it reports the account, the encrypted
attachment blobs, the names (not values) of the encryption secrets, and whether
the message database is encrypted.
"""
import csv
import os
import sys
import glob
import argparse
import xml.etree.ElementTree as ET

DISCORD = "com.discord"
SESSION = "network.loki.messenger"

# columns kept the same for both apps so the rows merge
COLUMNS = ["app", "type", "source", "value"]


def discord_rows(root):
    rows = []
    base = os.path.join(root, DISCORD)
    if not os.path.isdir(base):
        return rows

    # voice notes / recordings
    for ogg in sorted(glob.glob(os.path.join(base, "files", "*.ogg"))):
        size = os.path.getsize(ogg)
        rows.append([DISCORD, "voice recording",
                     os.path.relpath(ogg, root), "%s (%d bytes)" % (os.path.basename(ogg), size)])

    # account id from the key-value store folder name
    kv = os.path.join(base, "files", "kv-storage")
    if os.path.isdir(kv):
        for name in os.listdir(kv):
            if name.startswith("@account."):
                acct = name.split(".", 1)[1]
                rows.append([DISCORD, "account id",
                             os.path.relpath(os.path.join(kv, name), root), acct])

    # confirm there is no chat database
    dbdir = os.path.join(base, "databases")
    if os.path.isdir(dbdir):
        dbs = [f for f in os.listdir(dbdir) if f.endswith(".db")]
        rows.append([DISCORD, "databases present",
                     os.path.relpath(dbdir, root), ", ".join(sorted(dbs)) or "(none)"])
    return rows


def is_encrypted_sqlite(path):
    try:
        with open(path, "rb") as f:
            return f.read(16) != b"SQLite format 3\x00"
    except OSError:
        return None


def session_rows(root):
    rows = []
    base = os.path.join(root, SESSION)
    if not os.path.isdir(base):
        return rows

    # preferences: account + encryption secret names (values withheld)
    prefs = os.path.join(base, "shared_prefs", "network.loki.messenger_preferences.xml")
    if os.path.isfile(prefs):
        try:
            tree = ET.parse(prefs)
            for el in tree.getroot():
                key = el.get("name", "")
                val = el.get("value") or (el.text or "")
                low = key.lower()
                if "encrypted_secret" in low:
                    rows.append([SESSION, "encryption secret (present)",
                                 "shared_prefs", "%s = <withheld>" % key])
                elif low == "pref_disable_passphrase":
                    rows.append([SESSION, "passphrase setting", "shared_prefs",
                                 "pref_disable_passphrase = %s" % val])
                elif "registration" in low or ("account" in low and "id" in low) \
                        or low in ("profile_name", "profilename"):
                    rows.append([SESSION, "account field", "shared_prefs",
                                 "%s = %s" % (key, val)])
        except ET.ParseError:
            rows.append([SESSION, "preferences", "shared_prefs", "(could not parse xml)"])

    # attachment blobs
    for mms in sorted(glob.glob(os.path.join(base, "app_parts", "*.mms"))):
        rows.append([SESSION, "attachment blob (encrypted)",
                     os.path.relpath(mms, root),
                     "%s (%d bytes)" % (os.path.basename(mms), os.path.getsize(mms))])

    # message database encryption check
    db = os.path.join(base, "databases", "session.db")
    if os.path.isfile(db):
        enc = is_encrypted_sqlite(db)
        state = "encrypted (no SQLite header)" if enc else "NOT encrypted"
        rows.append([SESSION, "message database",
                     os.path.relpath(db, root), "session.db: %s" % state])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir", help="path to the extracted data/data folder")
    ap.add_argument("-o", "--out", default="gp3_parser_output.csv")
    args = ap.parse_args()

    rows = discord_rows(args.data_dir) + session_rows(args.data_dir)

    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        w.writerows(rows)

    # print a readable table
    widths = [max(len(COLUMNS[i]), *(len(str(r[i])) for r in rows)) for i in range(len(COLUMNS))] if rows else [10]*4
    line = "  ".join(COLUMNS[i].ljust(widths[i]) for i in range(len(COLUMNS)))
    print(line)
    print("-" * len(line))
    for r in rows:
        print("  ".join(str(r[i]).ljust(widths[i]) for i in range(len(COLUMNS))))
    print("\n%d artifacts written to %s" % (len(rows), args.out))


if __name__ == "__main__":
    main()

