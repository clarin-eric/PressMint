"""Map Zeit.shift physical METS pages to full-resolution PNGs from the Teßmann issue viewer."""
import argparse
import csv
import hashlib
import re
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from PIL import Image

FIELDS = ("physical_order", "original_mets_tiff", "alto", "local_png", "tessmann_object_id",
          "download_filename", "viewer_url", "width_px", "height_px", "png_sha256", "source_mets", "source_page")
XLINK = "{http://www.w3.org/1999/xlink}"


def mets_pages(source, mets):
    """Read master and ALTO paths through the physical structMap's FILEID pointers."""
    tree = ET.parse(source / mets)
    locations = {}
    for file in tree.findall(".//{*}file"):
        href = file.find("{*}FLocat").attrib[XLINK + "href"]
        prefix = "file:///./"
        if not href.startswith(prefix):
            raise ValueError(f"Unexpected METS href: {href}")
        locations[file.attrib["ID"]] = (mets.parent / href[len(prefix):]).as_posix()
    pages = tree.findall('.//{*}structMap[@TYPE="PHYSICAL"]//{*}div[@TYPE="page"]')
    if not pages:
        raise ValueError(f"No physical pages in {mets}")
    for n, page in enumerate(pages, 1):
        if page.get("ORDER") != str(n):
            raise ValueError(f"{mets}, page {n}: invalid METS order")
        paths = [locations[f.attrib["FILEID"]] for f in page.findall("{*}fptr")]
        master, = (p for p in paths if p.endswith(".tif"))
        alto, = (p for p in paths if p.endswith(".xml"))
        yield n, master, alto


def manifest(source, parts):
    rows = []
    for mets_name, viewer in parts:
        url = urlsplit(viewer)
        if url.hostname != "digital.tessmann.it" or url.scheme != "https" or not url.path.endswith("/1"):
            raise ValueError(f"Expected the first individual page viewer URL, got {viewer}")
        for page, master, alto in mets_pages(source, Path(mets_name)):
            title, date, number = Path(alto).stem.rsplit("_", 2)
            if int(number) != page or Path(master).stem != Path(alto).stem:
                raise ValueError(f"Unexpected master/ALTO page identity in {mets_name}: {alto}")
            prefix = f"{title}_{date[:4]}_{date[4:6]}_{date[6:]}_{page}_object_"
            png, = (source / "Facsimile").glob(prefix + "*.png")
            obj = png.stem[len(prefix):]
            if not re.fullmatch(r"[0-9]+", obj):
                raise ValueError(f"Invalid archive object ID in {png}")
            desc, = ET.parse(source / alto).findall(".//{*}Page")
            with Image.open(png) as im:
                width, height = im.size
                if im.format != "PNG" or im.size != (int(desc.attrib["WIDTH"]), int(desc.attrib["HEIGHT"])):
                    raise ValueError(f"{png}: expected full-resolution PNG matching {alto}")
            rows.append((len(rows) + 1, master, alto, png.relative_to(source).as_posix(), obj, png.name,
                         viewer.rsplit("/", 1)[0] + "/" + str(page), width, height,
                         hashlib.sha256(png.read_bytes()).hexdigest(), mets_name, page))
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--part", nargs=2, metavar=("METS", "FIRST_PAGE_VIEWER_URL"), action="append", required=True)
    args = cli.parse_args()
    rows = manifest(args.source, args.part)
    with (args.source / "png-manifest.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
