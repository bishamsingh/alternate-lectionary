#!/usr/bin/env python3
"""Validate the alternate lectionary.

Checks, for every week file in year-1/, year-2/, year-3/ (whichever exist):
  1. Each of the Old Testament, New Testament and Gospel readings, and the optional
     Apocrypha reading, is a continuous block of at least 5 verses.
  2. The New Testament reading is not from a Gospel (Matthew, Mark, Luke, John); any other
     New Testament book, including Acts and Revelation, is allowed. The old "Epistle" label fails.
  3. An Apocrypha reading, if present, comes from an apocryphal/deuterocanonical book and is
     placed after the Gospel.
  4. The "Read on BibleGateway (NIV)" link is https, uses version=NIV, and lists exactly the
     Old Testament, New Testament and Gospel readings, in order. A week with an Apocrypha
     reading also has an "Apocrypha on BibleGateway (NRSVUE)" link containing only that reading;
     other weeks do not. Each reading is separated by blank lines so it renders on its own.
  5. No reading overlaps the Revised Common Lectionary (scripts/rcl_readings.json, from the
     Vanderbilt Sunday/Special Days citation index, Years A, B and C, including its Wisdom,
     Sirach and Baruch readings), unless the week's "RCL check" line flags it with the word
     "Overlap" and names that reading's reference.
  6. No passage is used twice anywhere in the cycle: readings in different weeks (or slots)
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
         "Psalm": "Psalms", "Canticles": "Song of Solomon",
         "Wisdom": "Wisdom of Solomon", "Ecclesiasticus": "Sirach",
         "Song of the Three Young Men": "Prayer of Azariah", "Song of the Three": "Prayer of Azariah",
         "Bel": "Bel and the Dragon", "Greek Esther": "Esther (Greek)",
         "Additions to Esther": "Esther (Greek)"}
REQUIRED = ["Old Testament", "New Testament", "Gospel"]
OPTIONAL = ["Apocrypha"]
SLOTS = REQUIRED + OPTIONAL + ["Epistle"]
GOSPELS = {"Matthew", "Mark", "Luke", "John"}
NT_BOOKS = GOSPELS | {"Acts", "Romans", "1 Corinthians", "2 Corinthians", "Galatians", "Ephesians",
    "Philippians", "Colossians", "1 Thessalonians", "2 Thessalonians", "1 Timothy", "2 Timothy",
    "Titus", "Philemon", "Hebrews", "James", "1 Peter", "2 Peter", "1 John", "2 John", "3 John",
    "Jude", "Revelation"}
APO_BOOKS = {"1 Esdras", "2 Esdras", "Tobit", "Judith", "Esther (Greek)", "Wisdom of Solomon", "Sirach",
    "Baruch", "Letter of Jeremiah", "Prayer of Azariah", "Susanna", "Bel and the Dragon",
    "Prayer of Manasseh", "1 Maccabees", "2 Maccabees", "3 Maccabees", "4 Maccabees", "Psalm 151"}
LINK_LABELS = {"NIV": "Read on BibleGateway (NIV)", "NRSVUE": "Apocrypha on BibleGateway (NRSVUE)"}
REF = re.compile(r"^(?:(\d)\s+)?([A-Za-z][A-Za-z ]*?(?:\s*\(Greek\))?)\s+(\d+):(\d+)(?:\s*[-–]\s*(?:(\d+):)?(\d+))?$")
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


# Esther (Greek) on BibleGateway uses the Hebrew chapter numbers for the main text, and the
# additions (chapters 11-16 in the KJV numbering) are shown only when a range crosses the point
# where they are inserted. Reading order, as displayed:
_EG_ORDER = None


def esther_greek_order():
    global _EG_ORDER
    if _EG_ORDER is None:
        heb = {c: VC["Esther"][c - 1] for c in range(1, 11)}
        seq = []
        seq += [(11, v) for v in range(2, 13)] + [(12, v) for v in range(1, 7)]          # Addition A
        seq += [(1, v) for v in range(1, heb[1] + 1)] + [(2, v) for v in range(1, heb[2] + 1)]
        seq += [(3, v) for v in range(1, 14)]
        seq += [(13, v) for v in range(1, 8)]                                           # Addition B
        seq += [(3, v) for v in range(14, heb[3] + 1)]
        seq += [(4, v) for v in range(1, heb[4] + 1)]
        seq += [(13, v) for v in range(8, 19)] + [(14, v) for v in range(1, 20)]         # Addition C
        seq += [(15, v) for v in range(1, 17)]                                           # Addition D
        seq += [(5, v) for v in range(1, heb[5] + 1)] + [(6, v) for v in range(1, heb[6] + 1)]
        seq += [(7, v) for v in range(1, heb[7] + 1)] + [(8, v) for v in range(1, 13)]
        seq += [(16, v) for v in range(1, 25)]                                           # Addition E
        seq += [(8, v) for v in range(13, heb[8] + 1)] + [(9, v) for v in range(1, heb[9] + 1)]
        seq += [(10, v) for v in range(1, 4)]
        seq += [(10, v) for v in range(4, 14)] + [(11, 1)]                                # Addition F
        _EG_ORDER = seq
    return _EG_ORDER


def esther_greek_span(p):
    """Indices (in display order) of the verses BibleGateway shows for an Esther (Greek) range.
    A range that crosses an insertion point includes the addition placed there."""
    bk, ch, v1, ch2, v2 = p
    order = esther_greek_order()
    starts = [i for i, cv in enumerate(order) if cv == (ch, v1)]
    ends = [i for i, cv in enumerate(order) if cv == (ch2, v2)]
    if not starts or not ends:
        return None
    s, e = starts[0], ends[-1]
    if e < s:
        return None
    return set(range(s, e + 1))


def verses(p):
    bk = p[0]
    if bk == "Esther (Greek)":
        span = esther_greek_span(p)
        return span if span is not None else set()
    return set(range(index(bk, p[1], p[2]), index(bk, p[3], p[4]) + 1))


def check_range(p):
    bk, ch, v1, ch2, v2 = p
    if bk not in VC:
        return f"unknown book '{bk}'"
    if bk == "Esther (Greek)":
        if esther_greek_span(p) is None:
            return "verse out of range or end precedes start"
        return None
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
        study = None
        links = {"NIV": [], "NRSVUE": []}
        for i, line in enumerate(lines, 1):
            for slot in SLOTS:
                if line.startswith(f"**{slot}:**"):
                    if slot in found:
                        problems.append(f"{rel}:{i}: duplicate '{slot}' line")
                    found[slot] = (i, line.split(":**", 1)[1].strip())
            if line.startswith("**RCL check:**"):
                rcl_line = line.split(":**", 1)[1].strip()
            if line.startswith("**Study angle:**"):
                study = line.split(":**", 1)[1].strip()
            found_link = False
            for ver, label in LINK_LABELS.items():
                m = re.fullmatch(r"\[" + re.escape(label) + r"\]\((\S+)\)", line.strip())
                if m:
                    links[ver].append((i, m.group(1)))
                    found_link = True
            if not found_link and ("biblegateway.com" in line.lower() or line.startswith("**BibleGateway:**")):
                problems.append(f"{rel}:{i}: unrecognized BibleGateway link; use "
                                "[Read on BibleGateway (NIV)](URL) or [Apocrypha on BibleGateway (NRSVUE)](URL)")
        if "Epistle" in found:
            problems.append(f"{rel}:{found['Epistle'][0]}: section is labelled 'Epistle'; rename it to 'New Testament'")
            found.setdefault("New Testament", found["Epistle"])
        listed = []
        present = []
        for slot in REQUIRED + OPTIONAL:
            if slot not in found:
                if slot in REQUIRED:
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
            books = {p[0] for p in segs}
            if slot == "New Testament":
                if books & GOSPELS:
                    problems.append(f"{rel}:{ln}: New Testament: {ref} is from a Gospel; the Gospel belongs in the Gospel slot")
                wrong = books - NT_BOOKS
                if wrong:
                    problems.append(f"{rel}:{ln}: New Testament: {ref} is not a New Testament book ({', '.join(sorted(wrong))})")
            elif slot == "Gospel" and not books <= GOSPELS:
                problems.append(f"{rel}:{ln}: Gospel: {ref} is not from Matthew, Mark, Luke or John")
            elif slot == "Old Testament" and books & (NT_BOOKS | APO_BOOKS):
                problems.append(f"{rel}:{ln}: Old Testament: {ref} is not an Old Testament book")
            elif slot == "Apocrypha" and not books <= APO_BOOKS:
                problems.append(f"{rel}:{ln}: Apocrypha: {ref} is not an apocryphal/deuterocanonical book")
            listed += segs
            present.append(slot)
            total = sum(len(verses(p)) for p in segs)
            if len(segs) > 1:
                continuous = len(books) == 1 and all(
                    verses(a) and verses(b) and min(verses(b)) == max(verses(a)) + 1
                    for a, b in zip(segs, segs[1:]))
                if not continuous:
                    problems.append(f"{rel}:{ln}: {slot}: {ref} is not one continuous block")
            if total < 5:
                problems.append(f"{rel}:{ln}: {slot}: {ref} has only {total} verse(s); minimum is 5")
            vs = set()
            for p in segs:
                vs |= verses(p)
            readings.append((rel, slot, ln, ref, segs[0][0], vs))
            if slot == "Apocrypha":
                if "Gospel" in found and ln < found["Gospel"][0]:
                    problems.append(f"{rel}:{ln}: Apocrypha section must come after the Gospel")
                if rcl_line is not None and ref not in rcl_line:
                    problems.append(f"{rel}:{ln}: Apocrypha: {ref} is not mentioned on the RCL check line")
                if study is None or ref.split(" ")[0] not in study and ref not in study:
                    problems.append(f"{rel}:{ln}: Apocrypha: {ref} is not mentioned in the study angle")

        # order of the required sections
        order = [found[s][0] for s in REQUIRED if s in found]
        if order != sorted(order):
            problems.append(f"{rel}: sections are out of order (expected Old Testament, New Testament, Gospel)")

        # each reading must render separately
        for slot, (ln, text) in found.items():
            before = lines[ln - 2] if ln >= 2 else ""
            after = lines[ln] if ln < len(lines) else ""
            if before.strip() or after.strip():
                problems.append(f"{rel}:{ln}: {slot}: separate each reading with blank lines so it renders on its own")

        # link checks
        expected = {"NIV": [], "NRSVUE": []}
        for slot in REQUIRED + OPTIONAL:
            if slot in found:
                segs, err = parse_ref(found[slot][1])
                if not err:
                    expected["NRSVUE" if slot == "Apocrypha" else "NIV"] += segs
        for ver, label in LINK_LABELS.items():
            entries = links[ver]
            needed = ver == "NIV" or "Apocrypha" in found
            if not needed:
                if entries:
                    problems.append(f"{rel}:{entries[0][0]}: unexpected '{label}' link; this week has no Apocrypha reading")
                continue
            if not entries:
                problems.append(f"{rel}: missing '{label}' link")
                continue
            if len(entries) > 1:
                problems.append(f"{rel}:{entries[1][0]}: duplicate '{label}' link")
            for ln, url in entries:
                if not url.startswith("https://www.biblegateway.com/passage/"):
                    problems.append(f"{rel}:{ln}: BibleGateway link is not an https://www.biblegateway.com/passage/ URL")
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
                versions = qs.get("version", [])
                if versions != [ver]:
                    got = ",".join(versions) or "missing"
                    problems.append(f"{rel}:{ln}: '{label}' link version is '{got}', expected {ver}")
                search = qs.get("search", [])
                q = search[0] if len(search) == 1 else ""
                lsegs, err = parse_ref(q) if q else (None, "no single search parameter")
                if err:
                    problems.append(f"{rel}:{ln}: '{label}' link: {err}")
                    continue
                if ver == "NIV" and any(seg[0] in APO_BOOKS for seg in lsegs):
                    problems.append(f"{rel}:{ln}: NIV link contains an Apocrypha reading (link: {q})")
                if ver == "NRSVUE" and any(seg[0] not in APO_BOOKS for seg in lsegs):
                    problems.append(f"{rel}:{ln}: NRSVUE link contains a non-Apocrypha reading (link: {q})")
                if lsegs != expected[ver]:
                    problems.append(f"{rel}:{ln}: '{label}' link passages do not match the listed readings (link: {q})")
        if links["NIV"] and links["NRSVUE"]:
            if links["NRSVUE"][0][0] < links["NIV"][-1][0]:
                problems.append(f"{rel}: the NRSVUE link must come after the NIV link")

        # RCL overlap
        flagged = bool(rcl_line and re.search(r"\bOverlap\b", rcl_line))
        if rcl_line is None:
            problems.append(f"{rel}: missing 'RCL check' line")
        for (r_rel, slot, ln, ref, bk, vs) in readings:
            if r_rel != rel:
                continue
            hits = []
            for r in RCL:
                if canon(r["book"]) != bk:
                    continue
                if bk == "Esther (Greek)":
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
    napo = sum(1 for r in readings if r[1] == "Apocrypha")
    print(f"Checked {weeks} week files, {len(readings)} readings ({napo} Apocrypha): "
          f"{len(problems)} problem(s), {len(notes)} flagged valuable overlap(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
