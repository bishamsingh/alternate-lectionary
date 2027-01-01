# alternate-lectionary
An alternate lectionary cycle covering Bible passages omitted or lightly treated in the Revised Common Lectionary, with thematic pairing of Old Testament, Epistle, and Gospel readings.

## Structure
Each week is a markdown file in `year-1/` (and future years) with:
- Theme
- Old Testament reading (continuous block of at least 5 verses)
- Epistle reading (continuous block of at least 5 verses)
- Gospel reading (continuous block of at least 5 verses)
- RCL check (overlap notes)
- Study angle
- BibleGateway link to all three readings

## Year 1
Complete: Weeks 01–52. Covers Genesis through the historical books (Samuel–Kings, Chronicles), selected wisdom literature (Job, Ecclesiastes, Song of Songs, Esther), Daniel and Jonah, and the return from exile (Ezra/Nehemiah), plus major stories from Judges.

All three readings in each week are continuous passages of at least five verses to support the flow of Bible study discussion.

Every reading has been checked verse by verse against the Revised Common Lectionary (Years A, B and C, both tracks). No passage is used twice in Year 1. The only remaining RCL overlaps are Old Testament narratives that are longer than the RCL's excerpt; each is flagged on the week's RCL check line, which begins "Overlap:" and explains why it was kept.

Repository for the men's Bible study group.

## Validation
`scripts/validate.py` checks every week file in `year-1/`, `year-2/` and `year-3/` (whichever exist):

- each Old Testament, Epistle and Gospel reading is one continuous block of at least 5 verses;
- the BibleGateway link (https) lists exactly the passages on the three reading lines;
- no reading overlaps the RCL, unless the week's RCL check line contains the word "Overlap" and names that reading;
- no passage shares verses with another reading anywhere in the cycle.

Run it from the repository root:

```
python3 scripts/validate.py
```

It prints `NOTE` for each flagged valuable overlap and `FAIL` for each problem, then a summary, and exits with status 1 if there are problems. The RCL data is `scripts/rcl_readings.json`, taken from the Vanderbilt Divinity Library's Sunday/Special Days citation index; `scripts/verse_counts.json` holds the verse count of every chapter.
