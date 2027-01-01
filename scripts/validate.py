#!/usr/bin/env python3
"""Validate the alternate lectionary.

Checks, for every week file in year-1/, year-2/, year-3/ (whichever exist):
  1. Each of the OT, Epistle and Gospel readings is a continuous block of at least 5 verses.
  2. The BibleGateway link lists exactly the same passages as the three reading lines.
  3. No reading overlaps the Revised Common Lectionary (scripts/rcl_readings.json, from the
     Vanderbilt Sunday/Special Days citation index, Years A, B and C), unless the week's
     "RCL check" line flags it with the word "Overlap" and names that reading's reference.
  4. No passage is used twice anywhere in the cycle: readings in different weeks (or slots)
     may not share any verse.

Usage:  python3 scripts/validate.py [repo_root]
Exit status: 0 if everything passes, 1 if any problem is found.
"""
import glob
import json
import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(HERE)

with open(os.path.join(HERE, "verse_counts.json"), encoding="utf-8") as f:
    VC = json.load(f)
with open(os.path.join(HERE, "rcl_readings.json"), encoding="utf-8") as f:
    RCL = json.load(f)["readings"]

ALIAS = {"Song of Songs": "Song of Solomon", "Song of Songs of Solomon": "Song of Solomon",
         "Psalm": "Psalms", "Canticles": "Song of Solomon"}
SLOTS = ["Old Testament", "Epistle", "Gospel"]
REF = re.compile(r"^(?:(\d)\s+)?([A-Za-z][A-Za-z ]*?)\s+(\d+):(\d+)(?:\s*[-–]\s*(?:(\d+):)?(\d+))?$")
CONT = re.compile(r"^(\d+):(\d+)(?:\s*[-–]\s*(?:(\d+):)?(\d+))?$")


def canon(book):
    book = re.sub(r"\s+", " ", book.strip())
    return ALIAS.get(book, book)


def parse_segment(seg, prev_book):
    seg = seg.strip()
    m = REF.match(seg)
    if m:
        num, bk, ch, v1, ch2, v2 = m.groups()
        bk = canon(((num + " ") if num else "") + bk)
    else:
        m = CONT.match(seg)
        if not m or not prev_book:
            return None
        ch, v1, ch2, v2 = m.groups()
        bk = prev_book
    ch, v1 = int(ch), int(v1)
    if v2 is None:
        ch2, v2 = ch, v1
    elif ch2 is None:
        ch2, v2 = ch, int(v2)
    else:
        ch2, v2 = int(ch2), int(v2)
    return bk, ch, v1, ch2, v2


def parse_ref(text):
    """Parse a reference that may list several segments separated by ';'."""
    text = text.split(" — ")[0].split(" -- ")[0].strip()
    out, book = [], None
    for seg in text.split(";"):
        if not seg.strip():
            continue
        p = parse_segment(seg, book)
        if p is None:
            return None, f'cannot parse "{seg.strip()}"'
        book = p[0]
        out.append(p)
    return out, None


def index(bk, ch, v):
    return sum(VC[bk][: ch - 1]) + v


def verses(p):
    bk, ch, v1, ch2, v2 = p
    return set(range(index(bk, ch, v1), index(bk, ch2, v2) + 1))


def check_range(p):
    bk, ch, v1, ch2, v2 = p
    if bk not in VC:
        return f"unknown book '{bk}'"
    n = VC[bk]
    if not (1 <= ch <= len(n) and 1 <= ch2 <= len(n)):
        return "chapter out of range"
    if v1 > n[ch - 1] or v2 > n[ch2 - 1]:
        return "verse out of range"
    if (ch2, v2) < (ch, v1):
        return "end precedes start"
    return None


def rcl_index(bk, label):
    ch, v = (int(x) for x in label.split(":"))
    return index(bk, ch, v)


def main():
    problems = []
    notes = []
    readings = []  # (file, slot, line, ref, book, verses)
    files = []
    for year in ("year-1", "year-2", "year-3"):
        files += sorted(glob.glob(os.path.join(ROOT, year, "*.md")))
    if not files:
        print("No week files found in year-1/, year-2/ or year-3/.")
        return 1

    for path in files:
        rel = os.path.relpath(path, ROOT)
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        found = {}
        rcl_line = None
        link = None
        for i, line in enumerate(lines, 1):
            for slot in SLOTS:
                if line.startswith(f"**{slot}:**"):
                    found[slot] = (i, line.split(":**", 1)[1].strip())
            if line.startswith("**RCL check:**"):
                rcl_line = line.split(":**", 1)[1].strip()
            if line.startswith("**BibleGateway:**"):
                link = (i, line.split(":**", 1)[1].strip())
        listed = []
        for slot in SLOTS:
            if slot not in found:
                problems.append(f"{rel}: missing '{slot}' line")
                continue
            ln, text = found[slot]
            ref = text.split(" — ")[0].strip()
            segs, err = parse_ref(text)
            if err:
                problems.append(f"{rel}:{ln}: {slot}: {err} (in '{ref}')")
                continue
            bad = [check_range(p) for p in segs if check_range(p)]
            if bad:
                problems.append(f"{rel}:{ln}: {slot}: {ref}: {bad[0]}")
                continue
            listed += segs
            books = {p[0] for p in segs}
            total = sum(len(verses(p)) for p in segs)
            if len(segs) > 1:
                continuous = len(books) == 1 and all(
                    index(b[0], b[1], b[2]) == index(a[0], a[3], a[4]) + 1
                    for a, b in zip(segs, segs[1:]))
                if not continuous:
                    problems.append(f"{rel}:{ln}: {slot}: {ref} is not one continuous block")
            if total < 5:
                problems.append(f"{rel}:{ln}: {slot}: {ref} has only {total} verse(s); minimum is 5")
            vs = set()
            for p in segs:
                vs |= verses(p)
            readings.append((rel, slot, ln, ref, segs[0][0], vs))

        # link check
        if link is None:
            problems.append(f"{rel}: missing BibleGateway link")
        else:
            ln, url = link
            if not url.startswith("https://www.biblegateway.com/passage/"):
                problems.append(f"{rel}:{ln}: BibleGateway link is not an https://www.biblegateway.com/passage/ URL")
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("search", [""])[0]
            lsegs, err = parse_ref(q) if q else (None, "no search parameter")
            if err:
                problems.append(f"{rel}:{ln}: BibleGateway link: {err}")
            elif lsegs != listed:
                problems.append(f"{rel}:{ln}: BibleGateway link passages do not match the listed readings "
                                 f"(link: {q})")

        # RCL overlap
        flagged = bool(rcl_line and re.search(r"\bOverlap\b", rcl_line))
        if rcl_line is None:
            problems.append(f"{rel}: missing 'RCL check' line")
        for (r_rel, slot, ln, ref, bk, vs) in readings:
            if r_rel != rel:
                continue
            hits = []
            for r in RCL:
                if r["book"] != bk:
                    continue
                ov = vs & set(range(rcl_index(bk, r["start"]), rcl_index(bk, r["end"]) + 1))
                if ov:
                    hits.append((len(ov), r))
            if hits:
                desc = "; ".join(
                    f"{', '.join(sorted(set(d.split(' ')[0] for d in r['days'])))} "
                    f"{r['book']} {r['start']}-{r['end']} ({n}v)" for n, r in sorted(hits, key=lambda h: -h[0]))
                if flagged and ref in rcl_line:
                    notes.append(f"{rel}:{ln}: {slot}: {ref} overlaps RCL [{desc}] - flagged as valuable overlap")
                else:
                    problems.append(f"{rel}:{ln}: {slot}: {ref} overlaps RCL [{desc}] and the RCL check line does not flag it (needs the word 'Overlap' and the reference '{ref}' on that line)")

    # duplicates across the whole cycle
    for i in range(len(readings)):
        for j in range(i + 1, len(readings)):
            a, b = readings[i], readings[j]
            if a[4] == b[4] and a[5] & b[5]:
                problems.append(f"duplicate passage: {a[0]} {a[1]} ({a[3]}) and {b[0]} {b[1]} ({b[3]}) share verses")

    for n in notes:
        print("NOTE ", n)
    for p in problems:
        print("FAIL ", p)
    weeks = len(files)
    print(f"Checked {weeks} week files, {len(readings)} readings: "
          f"{len(problems)} problem(s), {len(notes)} flagged valuable overlap(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
