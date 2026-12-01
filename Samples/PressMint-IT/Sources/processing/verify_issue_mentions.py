"""Check serialized PressMint entities against the independent Zeit.shift mention table."""
import argparse
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

TEI = "{http://www.tei-c.org/ns/1.0}"
ID = "{http://www.w3.org/XML/1998/namespace}id"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify(issue, source, manifest, reference):
    with reference.open(newline="", encoding="utf-8") as f:
        by_page = defaultdict(list)
        for row in csv.DictReader(f, delimiter="\t"):
            by_page[row["page_text_file"]].append(row)
    with manifest.open(newline="", encoding="utf-8") as f:
        pages = list(csv.DictReader(f, delimiter="\t"))

    root = ET.parse(issue)
    paragraphs = root.findall(f"./{TEI}text/{TEI}body/{TEI}p")
    check(len(paragraphs) == len(pages) > 0, "Inconsistent page count")
    for paragraph, page in zip(paragraphs, pages):
        alto = source / page["alto"]
        raw = Path(str(alto) + ".txt").read_bytes()
        text = raw.decode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        tags = {t.attrib["ID"]: (t.attrib["LABEL"], t.attrib["DESCRIPTION"])
                for t in ET.parse(alto).findall(".//{*}NamedEntityTag")}
        archived = set(Path(str(alto) + ".nes").read_text(encoding="utf-8").splitlines())
        check({kind + "\t" + form for kind, form in tags.values()} == archived,
              f"ALTO and .nes differ on {alto.name}")
        rows = by_page.pop(alto.name + ".txt", [])
        check({row["alto_tag_id"] for row in rows} == set(tags), f"Incomplete ALTO coverage on {alto.name}")
        expected = Counter()
        for row in rows:
            check(row["tei_paragraph_id"] == paragraph.get(ID).replace(".ana.", ".", 1)
                  and row["page_text_sha256"] == digest,
                  f"Stale mention reference for {alto.name}")
            check(tags[row["alto_tag_id"]] == (row["type"], row["zeitshift_form"]), "Incorrect ALTO reference")
            expected[(int(row["start_token"]), int(row["end_token"]), int(row["start_char"]),
                      int(row["end_char"]), row["type"], row["surface"])] += 1
        actual = Counter()
        # Reconstruct the text using only the tokens and joins persisted in XML.
        words = [e for e in paragraph.iter() if e.tag in (TEI + "w", TEI + "pc")]
        positions = {}
        pieces = []
        offset = 0
        for i, word in enumerate(words):
            form = word.text
            check(form and word.get("msd", "").startswith("UPosTag="), "Invalid token")
            positions[word] = (i, offset, offset + len(form))
            gap = "" if word.get("join") == "right" or i == len(words) - 1 else " "
            pieces.append(form + gap)
            offset += len(form) + len(gap)
        check("".join(pieces) == text, f"Token text differs from {alto.name}.txt")
        names = paragraph.findall(f"./{TEI}s/{TEI}name")
        check(len(names) == len(paragraph.findall(f".//{TEI}name")), "Entity outside sentence or nested entity")
        for name in names:
            members = list(name)
            check(members and all(m in positions for m in members), "Expected only tokens inside name")
            first, start, _ = positions[members[0]]
            last, _, end = positions[members[-1]]
            check(members == words[first:last + 1], "Noncontiguous entity")
            actual[(first, last + 1, start, end, name.attrib["type"], text[start:end])] += 1
        check(actual == expected, f"{alto.name}: missing {expected - actual}, extra {actual - expected}")
        print(f"{alto.name}: verified {len(words)} tokens and {sum(actual.values())} entity mentions")
    check(not by_page, f"Reference contains unprocessed pages: {list(by_page)}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("issue", "source", "manifest", "reference"):
        cli.add_argument(name, type=Path)
    verify(**vars(cli.parse_args()))
