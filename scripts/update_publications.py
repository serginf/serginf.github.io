#!/usr/bin/env python3
"""Add new DBLP records to _data/publications.yml.

    python3 scripts/update_publications.py              # fetch from DBLP and add
    python3 scripts/update_publications.py --dry-run    # only show what would be added
    python3 scripts/update_publications.py --file x.xml # use a saved copy of the DBLP page

What it does
  - Reads the DBLP person page (XML) and compares titles with the data file.
  - Adds the records that are missing, at the top of their year.
  - Never changes or removes an entry that is already in the file.

What it leaves to you
  - Check the type of each new entry: DBLP does not say whether a paper is a
    workshop paper, a demo or a short paper.
  - A preprint whose published version has the same title is skipped. If the
    published version is added later, delete the preprint entry by hand.
  - Papers that are not on DBLP are added by hand in the data file.

Only the Python standard library is needed.
"""

import argparse
import re
import sys
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from html.entities import name2codepoint
from pathlib import Path

DBLP_PID = "160/1064"
DATA_FILE = Path(__file__).resolve().parent.parent / "_data" / "publications.yml"

# DBLP journal abbreviation -> name used on the site.
JOURNALS = {
    "IEEE Trans. Knowl. Data Eng.": "IEEE TKDE",
    "Proc. VLDB Endow.": "PVLDB",
    "Data Sci. Eng.": "Data Science and Engineering",
    "Inf. Syst.": "Information Systems",
    "Inf. Syst. Frontiers": "Information Systems Frontiers",
    "Inf. Softw. Technol.": "Information and Software Technology",
    "J. Big Data": "Journal of Big Data",
    "Semantic Web": "Semantic Web Journal",
    "Future Gener. Comput. Syst.": "Future Generation Computer Systems",
    "Knowl. Inf. Syst.": "Knowledge and Information Systems",
    "Fundam. Informaticae": "Fundamenta Informaticae",
    "VLDB J.": "The VLDB Journal",
    "SIGMOD Rec.": "SIGMOD Record",
    "Proc. ACM Manag. Data": "PACMMOD",
}

RECORD_TYPES = {"article", "inproceedings", "incollection"}
PARTICLES = {"de", "del", "della", "der", "di", "du", "la", "le", "van", "von", "den", "ten", "ter"}


def normalize(title):
    """Key used to decide whether two titles are the same paper."""
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def abbreviate(name):
    """'Sergi Nadal 0001' -> 'S. Nadal'; 'Jean-Pierre van der Berg' -> 'J.-P. van der Berg'."""
    tokens = [t for t in name.split() if not re.fullmatch(r"\d{4}", t)]
    if len(tokens) < 2:
        return " ".join(tokens)
    start = len(tokens) - 1
    while start > 1 and tokens[start - 1].lower() in PARTICLES:
        start -= 1
    given = []
    for token in tokens[:start]:
        if token.endswith("."):
            given.append(token)
        else:
            given.append("-".join(part[0] + "." for part in token.split("-") if part))
    return " ".join(given + tokens[start:])


def text_of(element):
    """Text of an element including nested markup such as <i> or <sub>."""
    return re.sub(r"\s+", " ", "".join(element.itertext())).strip() if element is not None else ""


def parse_dblp(xml_text):
    """Return the publication records of a DBLP person page as dictionaries."""
    # The DBLP export uses HTML entity names (&eacute; ...) that plain XML does not define.
    def entity(match):
        name = match.group(1)
        if name in ("amp", "lt", "gt", "quot", "apos"):
            return match.group(0)
        return chr(name2codepoint[name]) if name in name2codepoint else match.group(0)

    xml_text = re.sub(r"<!DOCTYPE[^>]*>", "", xml_text)
    xml_text = re.sub(r"&([A-Za-z][A-Za-z0-9]*);", entity, xml_text)
    root = ET.fromstring(xml_text)

    records = []
    for wrapper in root.iter("r"):
        if len(wrapper) == 0:
            continue
        rec = wrapper[0]
        if rec.tag not in RECORD_TYPES or rec.get("publtype") == "withdrawn":
            continue
        title = text_of(rec.find("title")).rstrip(".")
        year = text_of(rec.find("year"))
        if not title or not year.isdigit():
            continue
        authors = ", ".join(abbreviate(text_of(a)) for a in rec.findall("author"))
        journal = text_of(rec.find("journal"))
        volume = text_of(rec.find("volume"))
        number = text_of(rec.find("number"))
        booktitle = text_of(rec.find("booktitle"))
        links = [text_of(e) for e in rec.findall("ee")]
        url = next((link for link in links if "doi.org" in link), links[0] if links else "")

        if rec.tag == "article" and (journal == "CoRR" or rec.get("publtype") == "informal"):
            kind = "preprint"
            arxiv_id = volume.replace("abs/", "")
            venue = ("arXiv " + arxiv_id).strip()
            if arxiv_id and not url:
                url = "https://arxiv.org/abs/" + arxiv_id
        elif rec.tag == "article":
            kind = "journal"
            venue = JOURNALS.get(journal, journal)
            if volume:
                venue += " " + volume + ("(" + number + ")" if number else "")
        elif rec.tag == "incollection":
            kind = "chapter"
            venue = booktitle
        else:
            kind = "workshop" if re.search(r"@|workshop", booktitle, re.I) else "conference"
            venue = (booktitle + " " + year).strip()

        records.append({"year": int(year), "type": kind, "title": title,
                        "authors": authors, "venue": venue, "url": url})
    return records


def quoted(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def to_yaml(record):
    lines = [
        "- year: %d" % record["year"],
        "  type: " + record["type"],
        "  title: " + quoted(record["title"]),
        "  authors: " + quoted(record["authors"]),
        "  venue: " + quoted(record["venue"]),
    ]
    if record["url"]:
        lines.append("  url: " + record["url"])
    return lines


def existing_entries(lines):
    """Return (normalized title -> type) for the entries already in the data file."""
    found = {}
    kind = ""
    for line in lines:
        match = re.match(r"\s+type:\s*(\S+)", line)
        if match:
            kind = match.group(1)
        match = re.match(r"""\s+title:\s*(["']?)(.*)\1\s*$""", line)
        if match:
            title = match.group(2).replace('\\"', '"').replace("\\\\", "\\")
            found[normalize(title)] = kind
        if line.startswith("- "):
            kind = ""
    return found


def insert(lines, record):
    """Insert a record before the first entry of the same or an earlier year."""
    block = to_yaml(record) + [""]
    for index, line in enumerate(lines):
        match = re.match(r"- year:\s*(\d{4})", line)
        if match and int(match.group(1)) <= record["year"]:
            lines[index:index] = block
            return
    if lines and lines[-1].strip():
        lines.append("")
    lines.extend(block)


def main():
    parser = argparse.ArgumentParser(description="Add new DBLP records to _data/publications.yml")
    parser.add_argument("--dry-run", action="store_true", help="show what would be added, change nothing")
    parser.add_argument("--file", help="read this saved DBLP XML file instead of fetching it")
    parser.add_argument("--pid", default=DBLP_PID, help="DBLP person id (default: %(default)s)")
    args = parser.parse_args()

    if args.file:
        xml_text = Path(args.file).read_text(encoding="utf-8")
    else:
        url = "https://dblp.org/pid/%s.xml" % args.pid
        request = urllib.request.Request(url, headers={"User-Agent": "publications-updater"})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                xml_text = response.read().decode("utf-8")
        except OSError as error:
            sys.exit("Could not fetch %s (%s).\nOpen it in a browser, save it, and run again with --file." % (url, error))
    if "<dblpperson" not in xml_text:
        sys.exit("The answer is not a DBLP person page (DBLP may be asking for a browser check).\n"
                 "Open the page in a browser, save it, and run again with --file.")

    lines = DATA_FILE.read_text(encoding="utf-8").split("\n")
    known = existing_entries(lines)

    # Published versions first, so a preprint with the same title is dropped.
    records = sorted(parse_dblp(xml_text), key=lambda r: r["type"] == "preprint")
    added = []
    for record in records:
        key = normalize(record["title"])
        if key in known:
            if known[key] == "preprint" and record["type"] != "preprint":
                print("Note: \"%s\" is in the file as a preprint and DBLP now has a published version (%s).\n"
                      "      Update that entry by hand." % (record["title"], record["venue"]))
            continue
        known[key] = record["type"]
        added.append(record)

    if not added:
        print("Nothing new: every DBLP record is already in %s." % DATA_FILE.name)
        return

    added.sort(key=lambda r: r["year"])
    for record in added:
        if not args.dry_run:
            insert(lines, record)
    print("%s %d entr%s:\n" % ("Would add" if args.dry_run else "Added", len(added), "y" if len(added) == 1 else "ies"))
    for record in sorted(added, key=lambda r: -r["year"]):
        print("\n".join(to_yaml(record)) + "\n")
    if not args.dry_run:
        DATA_FILE.write_text("\n".join(lines), encoding="utf-8")
        print("Check the type and venue of each new entry in %s, then commit." % DATA_FILE.name)


if __name__ == "__main__":
    main()
