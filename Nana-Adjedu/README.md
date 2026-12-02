# Nana: Reddit and Instagram

Test accounts: **Narrow-Setting991** (Reddit) and **tealkettle\_88** (Instagram). 

## Results

|Tool|Actions recovered (out of 14)|
|-|-|
|Andriller CE 3.6.3|0 (0%)|
|ALEAPP|5 (36%)|
|Our parser|11 (79%)|
|Our parser + ALEAPP|13 (93%)|

## The 14 test actions

|#|App|Action|ALEAPP|Andriller|Our parser|
|-|-|-|-|-|-|
|1|Reddit|Viewed posts|No|No|Yes|
|2|Reddit|Saved post 1|No|No|Yes|
|3|Reddit|Saved post 2|No|No|Yes|
|4|Reddit|Comment "Bluefinch 02"|No|No|Yes|
|5|Reddit|Upvote|No|No|Yes|
|6|Reddit|Downvote|No|No|Yes|
|7|Reddit|Chat "Bluefinch 03" (sent)|Yes|No|No|
|8|Reddit|Chat "Bluefinch 04" (reply)|Yes|No|No|
|9|Instagram|Post "Bluefinch 05"|Yes (photo only)|No|Yes (caption, post id, time)|
|10|Instagram|Viewed stories|No|No|Yes (loaded)|
|11|Instagram|Comment "Bluefinch 06"|No|No|No|
|12|Instagram|DM "Bluefinch 07" (sent)|Yes|No|Yes|
|13|Instagram|DM "Bluefinch 08" (reply)|Yes|No|Yes|
|14|Instagram|Followed accounts|No|No|Yes|

Nobody recovered the Instagram comment (#11) because Instagram does not keep it on the phone.

## Files in this folder

* `parser.py`: our custom parser. Run `python parser.py` from the project folder; it reads the unpacked app data read-only and writes `timeline.csv`.
* `Evidence\_Screenshots\_Reddit\_Instagram.docx`: every screenshot with a short explanation of what it shows.
* `evidence/reddit.zip`: the Reddit evidence (reddit.tar).
* `hashes.txt`: SHA256 hashes of the evidence.

## Large files (on OneDrive)

These are too big for GitHub (over 25 MB):

* `instagram.zip`: the Instagram evidence (instagram.tar)
* `aleapp\_reports.zip`: ALEAPP results
* `andriller\_reports.zip`: Andriller results



Link: https://collegedouglas-my.sharepoint.com/:f:/r/personal/adjedun\_student\_douglascollege\_ca/\_layouts/15/onedrive.aspx?id=%2Fpersonal%2Fadjedun%5Fstudent%5Fdouglascollege%5Fca%2FDocuments%2Fnana%5Fevidence%5Flarge%5Ffiles\&share=cgpBB8Lk7r%5FbRpmMEXXaeCQREgUCcV2LicvshFGjXwGtEeRHSQ



## Checking the evidence

Unzip first, then compare with `hashes.txt`:

```
certutil -hashfile reddit.tar SHA256
certutil -hashfile instagram.tar SHA256
```

