"""Rebuild one plain TEI component using its curated header and Zeit.shift page manifest."""
import argparse
import csv
import os
from pathlib import Path
from lxml import etree as ET

TEI = "{http://www.tei-c.org/ns/1.0}"
ID = "{http://www.w3.org/XML/1998/namespace}id"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def build(issue, source):
    tree = ET.parse(str(issue), ET.XMLParser(remove_blank_text=True))
    root = tree.getroot()
    if root.tag != TEI + "TEI" or root.get(ID) != issue.stem or issue.stem.endswith(".ana"):
        raise ValueError(f"Expected a plain issue header in {issue}")
    header = root.find(TEI + "teiHeader")
    if header is None:
        raise ValueError(f"Missing issue header in {issue}")
    for child in list(root):
        if child is not header:
            root.remove(child)
    facsimile = ET.SubElement(root, TEI + "facsimile")
    body = ET.SubElement(ET.SubElement(root, TEI + "text", {LANG: root.attrib[LANG]}), TEI + "body")
    with (source / "png-manifest.tsv").open(encoding="utf-8", newline="") as stream:
        pages = list(csv.DictReader(stream, delimiter="\t"))
    if not pages:
        raise ValueError(f"Empty manifest in {source}")
    for n, page in enumerate(pages, 1):
        if page["physical_order"] != str(n):
            raise ValueError(f"Unexpected manifest order on page {n}")
        alto = source / page["alto"]
        surface_id = f"{issue.stem}.page{n}"
        surface = ET.SubElement(facsimile, TEI + "surface", {ID: surface_id})
        labels = Path(str(alto) + ".labels").read_text(encoding="utf-8").splitlines()
        if labels:
            surface.set("ana", " ".join("#PressMint-IT-zeitshift." + label for label in dict.fromkeys(labels)))
        graphic = os.path.relpath(source / page["local_png"], issue.parent)
        ET.SubElement(surface, TEI + "graphic", url=graphic, mimeType="image/png")
        ET.SubElement(body, TEI + "pb", {"n": str(n), ID: f"{issue.stem}.pb{n}", "facs": "#" + surface_id})
        paragraph = ET.SubElement(body, TEI + "p", {ID: f"{issue.stem}.p{n}"})
        paragraph.text = Path(str(alto) + ".txt").read_bytes().decode("utf-8")
    ET.indent(tree, space="   ")
    tree.write(str(issue), xml_declaration=True, pretty_print=True, encoding="UTF-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("issue", type=Path)
    cli.add_argument("source", type=Path)
    args = cli.parse_args()
    build(args.issue, args.source)
