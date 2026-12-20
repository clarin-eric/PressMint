"""Verify every included issue against the source METS, ALTO, page scans and entity references."""
import argparse
import csv
import hashlib
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image
from build_manifest import mets_pages
from verify_issue_mentions import TEI, ID, check, verify

XI = "{http://www.w3.org/2001/XInclude}"
LABEL = "#PressMint-IT-zeitshift."


def verify_component(issue, source, rows, categories):
    tree = ET.parse(issue)
    check(tree.getroot().get(ID) == issue.stem, f"Component ID differs from filename: {issue}")
    surfaces = tree.findall(f"./{TEI}facsimile/{TEI}surface")
    body = list(tree.find(f"./{TEI}text/{TEI}body"))
    check(len(surfaces) == len(rows) and len(body) == 2 * len(rows), f"Page count in {issue}")
    for n, (surface, row) in enumerate(zip(surfaces, rows), 1):
        pb, paragraph = body[2 * n - 2:2 * n]
        check(pb.tag == TEI + "pb" and pb.get("n") == row["physical_order"] == str(n)
              and pb.get("facs") == "#" + surface.attrib[ID] and paragraph.tag == TEI + "p",
              f"{issue.name}, page {n}: page break or ordering")
        graphic, = surface.findall(TEI + "graphic")
        png = source / row["local_png"]
        check(graphic.get("mimeType") == "image/png" and
              (issue.parent / graphic.attrib["url"]).resolve() == png.resolve(),
              f"{issue.name}, page {n}: image link")
        alto = source / row["alto"]
        if not issue.stem.endswith(".ana"):
            check(not len(paragraph) and paragraph.text == Path(str(alto) + ".txt").read_bytes().decode("utf-8"),
                  f"{issue.name}, page {n}: page transcription")
        labels = set(Path(str(alto) + ".labels").read_text(encoding="utf-8").splitlines())
        alto_labels = {el.attrib["DESCRIPTION"] for el in ET.parse(alto).findall('.//{*}OtherTag[@LABEL="Topic"]')}
        refs = set(surface.get("ana", "").split())
        check(labels == alto_labels and refs == {LABEL + label for label in labels}
              and refs <= categories, f"{issue.name}, page {n}: page classification")
    for element in tree.iter():
        if element.tag != TEI + "surface":
            check(all(not ref.startswith(LABEL) for ref in element.get("ana", "").split()),
                  f"Page classification attached to {element.tag}")


def verify_images(source, rows):
    parts = list(dict.fromkeys(row["source_mets"] for row in rows))
    check(set(parts) == {m.relative_to(source).as_posix() for m in source.rglob("*_mets.xml")},
          f"Missing or unlisted source METS in {source}")
    expected = {(part, str(n)): (master, alto) for part in parts
                for n, master, alto in mets_pages(source, Path(part))}
    keys = [(r["source_mets"], r["source_page"]) for r in rows]
    check(list(expected) == keys, f"Incomplete, duplicated or misordered METS pages in {source}")
    used = set()
    for key, row in zip(keys, rows):
        check(expected[key] == (row["original_mets_tiff"], row["alto"]), f"Wrong METS files for {key}")
        alto = source / row["alto"]
        page, = ET.parse(alto).findall(".//{*}Page")
        dims = (int(page.attrib["WIDTH"]), int(page.attrib["HEIGHT"]))
        png = source / row["local_png"]
        check(png.parent == source / "Facsimile" and png.name == row["download_filename"]
              and png.name.endswith("_object_" + row["tessmann_object_id"] + ".png")
              and png not in used, f"PNG identity mismatch for {alto.name}")
        used.add(png)
        with Image.open(png) as im:
            check(im.format == "PNG" and im.size == dims == (int(row["width_px"]), int(row["height_px"])),
                  f"{png.name}: dimensions differ from ALTO or manifest")
            im.verify()
        with Image.open(png) as im:
            im.load()
        check(hashlib.sha256(png.read_bytes()).hexdigest() == row["png_sha256"], f"Checksum for {png}")
    check(used == set((source / "Facsimile").iterdir()), f"Unlisted image in {source}")


def verify_sample(sample):
    root = sample.name
    plain, annotated = [ET.parse(sample / (root + ext + ".xml")) for ext in ("", ".ana")]
    issues = [el.attrib["href"] for el in plain.findall(XI + "include")]
    ana = [el.attrib["href"] for el in annotated.findall(XI + "include")]
    check(issues and len(set(issues)) == len(issues)
          and ana == [p[:-4] + ".ana.xml" for p in issues], "Plain/annotated corpus inclusions differ")
    taxonomy = ET.parse(sample / (root + "-taxonomy-zeitshift.xml"))
    categories = {"#" + el.attrib[ID] for el in taxonomy.findall(".//" + TEI + "category")}
    sources = set()
    for href, annotated_href in zip(issues, ana):
        issue = sample / href
        date, title = issue.stem.split("_")[1].rsplit("-", 1)
        source = sample / "Sources" / (title + "_" + date.replace("-", ""))
        sources.add(source)
        manifest = source / "png-manifest.tsv"
        with manifest.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        verify_images(source, rows)
        for file in [issue, sample / annotated_href]:
            verify_component(file, source, rows, categories)
        verify(sample / annotated_href, source, manifest, source / "entity-mentions.tsv")
        print(f"{issue.name}: verified all {len(rows)} scans, page labels and references")
    check(sources == {f.parent for f in (sample / "Sources").glob("*/png-manifest.tsv")},
          "Unincluded source issue")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sample", type=Path)
    verify_sample(cli.parse_args().sample)
