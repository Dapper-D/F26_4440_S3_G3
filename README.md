# CSIS 4440 Group Project 3 — Cross-Platform Social Media Forensics on Android

Group 3 (F25_4440_GP3). We test how much evidence four Android apps leave on a
device, and how well open-source tools recover it, using test accounts on an
emulator.

- **Omoworare Dapo** — Discord and Session
- **Nana Adjedu** — Reddit and Instagram

> The proposal named Telegram and X. Telegram now charges an SMS fee to verify a
> new account on an emulator, and X throttled logins from the emulator, so both
> were replaced with Discord and Session. Both are messaging apps and both run on
> the emulator. This is covered in the report.

## What we did

For each app we followed the same five stages so the results compare:

1. **Generate activity** on test accounts, logging every action with a timestamp.
2. **Acquire** the app's private data with `adb` as root (`tar` of `/data/data/<pkg>`).
3. **Preserve** each archive with a SHA-256 hash and work only on copies.
4. **Analyze** by hand (DB Browser, `findstr`), with ALEAPP, and with Andriller.
5. **Score** each logged action: recovered, partial, or not recovered, and by which method.

## Environment

- Android emulator, Small Phone, Android 11 (API 30), x86, Google APIs image (root via `adb root`)
- Discord 354.12, Session 1.33.8
- ALEAPP 2026.4.6-dev, Andriller 3.6.3, Python 3.11, DB Browser for SQLite

## Key findings (Discord + Session)

- **Discord** keeps no chat database on the device. No message text was recovered,
  including the deleted message. The voice note was recovered as `.ogg`, and the
  account ID from the key-value store.
- **Session** encrypts its message database (`session.db`, SQLCipher), so no
  message text was recovered. The account identity, three encrypted attachment
  blobs, and the database/attachment **encryption secrets** (stored in shared
  preferences with no passphrase set) were recovered.
- **Tools:** ALEAPP has Discord and Session modules and pulled account/cache
  artifacts from both. Andriller recovered nothing from either.

## Repository layout

```
scripts/        gp3_parser.py and its CSV output
screenshots/    report screenshots (key/secret values blurred)
report/         final report (.docx)
hashes.txt      SHA-256 of the acquired archives
```

Raw evidence archives and extracted app data are **not** committed (they contain
account keys). Keep them off the repo.

## Parser

`scripts/gp3_parser.py` reads an extracted `data/data` folder and lists both apps'
artifacts in one table (same columns for each). It does not decrypt anything; for
Session it reports the encryption secret names with values withheld.

```
python gp3_parser.py <path to data/data> -o out.csv
```

## Ethics

All data came from test accounts we created. No real third-party data was
collected. Recovered keys and tokens were documented, not used against live
services. Screenshots have phone numbers, display names and key values blurred.

Coursework for CSIS 4440. Not for use against accounts or devices you do not own.
