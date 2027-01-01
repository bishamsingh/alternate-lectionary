# alternate-lectionary
An alternate lectionary cycle covering Bible passages omitted or lightly treated in the Revised Common Lectionary, with thematic pairing of Old Testament, New Testament, and Gospel readings, with an optional Apocrypha reading.

## Structure
Each week is a markdown file in `year-1/` (and future years) with:
- Theme
- Old Testament reading (continuous block of at least 5 verses)
- New Testament reading (continuous block of at least 5 verses; any New Testament book except the Gospels, so Acts and Revelation are allowed here)
- Gospel reading (continuous block of at least 5 verses)
- Apocrypha reading (optional; only where an apocryphal or deuterocanonical passage clearly fits the theme; continuous block of at least 5 verses, placed after the Gospel)
- RCL check (overlap notes)
- Study angle
- "Read on BibleGateway (NIV)" link to the Old Testament, New Testament and Gospel readings, in order
- "Apocrypha on BibleGateway (NRSVUE)" link, only in weeks with an Apocrypha reading, to that reading alone (the NIV does not include the Apocrypha)

Each reading is separated from the others by blank lines, so every reading renders separately on GitHub. The two links, when both are present, are also separated by a blank line. Example:

```markdown
[Read on BibleGateway (NIV)](https://www.biblegateway.com/passage/?search=Esther%204:1-17;%20Hebrews%2011:23-28;%20Mark%2013:9-13&version=NIV)

[Apocrypha on BibleGateway (NRSVUE)](https://www.biblegateway.com/passage/?search=Esther%20%28Greek%29%204:17-5:1&version=NRSVUE)
```

## Year 1
Complete: Weeks 01–52. Covers Genesis through the historical books (Samuel–Kings, Chronicles), selected wisdom literature (Job, Ecclesiastes, Song of Songs, Esther), Daniel and Jonah, and the return from exile (Ezra/Nehemiah), plus major stories from Judges.

Every reading in each week is a continuous passage of at least five verses to support the flow of Bible study discussion.

Every reading has been checked verse by verse against the Revised Common Lectionary (Years A, B and C, both tracks). No passage is used twice in Year 1. The only remaining RCL overlaps are Old Testament narratives that are longer than the RCL's excerpt; each is flagged on the week's RCL check line, which begins "Overlap:" and explains why it was kept. Week 42 now reads Job 1:1-22, which shares only Job 1:1 with the RCL; that overlap is flagged as valuable.

Eleven weeks add an optional Apocrypha reading after the Gospel: 15 (Letter of Jeremiah 1:1-16), 31 (Wisdom of Solomon 9:1-18), 32 (Sirach 47:12-22), 38 (Baruch 1:15-2:10), 41 (Prayer of Manasseh 1:1-15), 42 (Sirach 2:1-11), 44 (Sirach 11:14-28), 46 (Esther (Greek) 4:17-5:1, Additions C and D), 47 (Prayer of Azariah 1:1-27), 48 (Bel and the Dragon 1:28-42) and 50 (1 Esdras 4:42-47). None of them overlaps the RCL. BibleGateway cannot open Esther (Greek) chapters 11-16 directly, so week 46 cites Esther (Greek) 4:17-5:1, which makes BibleGateway display Additions C and D (13:8-15:16).

Repository for the men's Bible study group.

## Validation
`scripts/validate.py` checks every week file in `year-1/`, `year-2/` and `year-3/` (whichever exist):

- each Old Testament, New Testament and Gospel reading, and the optional Apocrypha reading, is one continuous block of at least 5 verses;
- the New Testament reading is not from a Gospel, and a section still labelled "Epistle" fails;
- an Apocrypha reading comes from an apocryphal/deuterocanonical book, follows the Gospel, and is mentioned on the RCL check line and in the study angle;
- each reading is separated by blank lines so that it renders separately;
- the NIV BibleGateway link (https, `version=NIV`) lists exactly the Old Testament, New Testament and Gospel readings, in order;
- the NRSVUE BibleGateway link (https, `version=NRSVUE`) lists exactly the Apocrypha reading, and is present only when the week has one;
- no reading overlaps the RCL, unless the week's RCL check line contains the word "Overlap" and names that reading;
- no passage shares verses with another reading anywhere in the cycle.

Run it from the repository root:

```
python3 scripts/validate.py
```

It prints `NOTE` for each flagged valuable overlap and `FAIL` for each problem, then a summary, and exits with status 1 if there are problems. The RCL data is `scripts/rcl_readings.json`, taken from the Vanderbilt Divinity Library's Sunday/Special Days citation index; `scripts/verse_counts.json` holds the verse count of every chapter, including the apocryphal books (NRSVUE numbering).
