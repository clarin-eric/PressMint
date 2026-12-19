# /// script
# requires-python = ">=3.9,<3.11"
# dependencies = [
#   "alto-pipe @ git+https://gitlab.inf.unibz.it/commul/all4ling/alto-pipe.git@547f44d1e3e8d30095dc69c355e66d268051dff1",
#   "de-core-news-lg @ https://github.com/explosion/spacy-models/releases/download/de_core_news_lg-3.3.0/de_core_news_lg-3.3.0-py3-none-any.whl",
#   "spacy==3.3.1", "thinc==8.0.17", "numpy==1.23.1", "typing-extensions==4.3.0",
#   "setuptools==63.2.0", "click>=8.1,<8.2", "lxml>=4.9,<6",
# ]
# ///
"""Generate the annotated PressMint issue from the plain, one-paragraph-per-page sample."""
import argparse
import csv
from itertools import groupby
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import spacy
from alto_pipe.alto_pipe import _init_nlp, alto_ner, nes_cleanup
from lxml import etree as ET

TEI = "{http://www.tei-c.org/ns/1.0}"
ID = "{http://www.w3.org/XML/1998/namespace}id"
NE_TYPES = {"PER", "LOC", "ORG", "MISC"}
LABEL_PREFIX = "#PressMint-IT-zeitshift."
# These punctuation tokens split a candidate in alto-pipe's nes_cleanup.
SPLITTERS = set(',:()"„?')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def accepted_spans(doc, candidates, archive):
    """Keep the original token positions while applying the upstream lemma and type filters."""
    spans = {}
    recovered = set()
    for candidate in candidates:
        for delimiter, group in groupby(candidate, lambda t: t.text in SPLITTERS):
            if delimiter:
                continue
            tokens = list(group)
            keys = nes_cleanup([tokens])
            if not keys:
                continue
            key, = keys
            recovered.add(key)
            if key not in archive:
                continue
            start = tokens[0].i + (tokens[0].pos_ == "DET")
            end = tokens[-1].i + 1 - (tokens[-1].pos_ == "DET")
            indices = [t.i for t in tokens]
            require(indices == list(range(indices[0], indices[-1] + 1)), "Discontinuous entity")
            kind = key.split("\t")[0]
            require(kind in NE_TYPES and start < end and start not in spans, f"Invalid entity {key}")
            require(doc[start].sent.start == doc[end - 1].sent.start, f"Entity crosses a sentence: {key}")
            spans[start] = (end, kind)
    require(recovered == nes_cleanup(candidates), "Token groups disagree with alto-pipe cleanup")
    require(archive <= recovered, f"Unrecovered archived entities: {sorted(archive - recovered)}")
    return spans


def write_tokens(paragraph, doc, spans):
    paragraph.text = None
    wrapped = 0
    for sent_no, sentence in enumerate(doc.sents, 1):
        sent = ET.SubElement(paragraph, TEI + "s", {ID: f"{paragraph.get(ID)}.s{sent_no}"})
        parent, name_end = sent, sentence.start
        for t in sentence:
            if t.i == name_end:
                parent = sent
            if t.i in spans:
                require(parent is sent, f"Overlapping entity at token {t.i}")
                name_end, kind = spans[t.i]
                parent = ET.SubElement(sent, TEI + "name", type=kind)
                wrapped += 1
            require(not t.is_space and t.whitespace_ in ("", " "), f"Unsupported spacing at token {t.i}")
            require(t.pos_, f"Missing part of speech at token {t.i}")
            punct = t.pos_ == "PUNCT"
            word = ET.SubElement(parent, TEI + ("pc" if punct else "w"))
            word.text = t.text
            if not punct:
                require(t.lemma_, f"Missing lemma at token {t.i}")
                word.set("lemma", t.lemma_)
            word.set("msd", "|".join(filter(None, ("UPosTag=" + t.pos_, str(t.morph)))))
            if not t.whitespace_ and t.i + 1 < len(doc):
                word.set("join", "right")
    require(wrapped == len(spans), "Incomplete entity markup")


def annotate_page(paragraph, surface, alto_path, patterns):
    alto = ET.parse(str(alto_path))
    text = Path(str(alto_path) + ".txt").read_bytes().decode("utf-8")
    require(len(paragraph) == 0 and (paragraph.text or "") == text, "Plain TEI differs from page text")
    archive = set(Path(str(alto_path) + ".nes").read_text(encoding="utf-8").splitlines())
    tags = {e.get("LABEL") + "\t" + e.get("DESCRIPTION") for e in alto.findall(".//{*}NamedEntityTag")}
    require(tags == archive, "ALTO entity list differs from .nes")
    labels = Path(str(alto_path) + ".labels").read_text(encoding="utf-8").splitlines()
    alto_labels = [e.get("DESCRIPTION") for e in alto.findall('.//{*}OtherTag[@LABEL="Topic"]')]
    require(set(labels) == set(alto_labels), "ALTO page classification differs from .labels")
    other = [ref for ref in surface.get("ana", "").split() if not ref.startswith(LABEL_PREFIX)]
    refs = other + [LABEL_PREFIX + label for label in dict.fromkeys(labels)]
    if refs:
        surface.set("ana", " ".join(refs))
    else:
        surface.attrib.pop("ana", None)
    doc, candidates = alto_ner(text, patterns)
    spans = accepted_spans(doc, candidates, archive)
    write_tokens(paragraph, doc, spans)
    words = paragraph.xpath('.//t:w | .//t:pc', namespaces={"t": TEI[1:-1]})
    restored = "".join(w.text + (" " if w.get("join") != "right" and i + 1 < len(words) else "")
                       for i, w in enumerate(words))
    require(restored == text, "Token markup does not reproduce the page text")
    return len(words), len(spans)


def annotate_issue(issue, source, manifest, gazetteer):
    parser = ET.XMLParser(remove_blank_text=True)
    tree = ET.parse(str(issue), parser)
    root = tree.getroot()
    plain_id = root.get(ID)
    require(root.tag == TEI + "TEI" and plain_id == issue.stem and not plain_id.endswith(".ana"),
            "Expected a plain PressMint issue with an ID matching its filename")
    annotated_id = plain_id + ".ana"
    # The sample uses component-local IDs for its page breaks, paragraphs and surfaces.
    for el in root.iter():
        identifier = el.get(ID)
        if identifier == plain_id or (identifier and identifier.startswith(plain_id + ".")):
            el.set(ID, annotated_id + identifier[len(plain_id):])
        for attr, value in list(el.attrib.items()):
            if "#" + plain_id + "." in value:
                el.set(attr, " ".join(ref.replace("#" + plain_id + ".", "#" + annotated_id + ".", 1)
                                      if ref.startswith("#" + plain_id + ".") else ref
                                      for ref in value.split()))
    for title in root.findall(".//" + TEI + "titleStmt/" + TEI + "title"):
        if title.text:
            title.text = title.text.replace("[PressMint ", "[PressMint.ana ").replace("[PressMint]", "[PressMint.ana]")
    surfaces = {e.get(ID): e for e in root.findall("./" + TEI + "facsimile/" + TEI + "surface")}
    body = root.find("./" + TEI + "text/" + TEI + "body")
    with manifest.open(encoding="utf-8", newline="") as stream:
        pages = list(csv.DictReader(stream, delimiter="\t"))
    require(pages and body is not None and len(body) == 2 * len(pages),
            "Expected one page break and one paragraph per manifest row")
    patterns = [{"label": "LOC", "pattern": [{"TEXT": word} for word in line.split()]}
                for line in gazetteer.read_text(encoding="utf-8").splitlines() if line.strip()]
    require(patterns, "Empty location gazetteer")
    # alto-pipe caches its first EntityRuler. Each invocation owns its model and gazetteer.
    _init_nlp(spacy.load("de_core_news_lg"))
    seen_surfaces, seen_files = set(), set()
    for i, page in enumerate(pages):
        pb, paragraph = body[2 * i:2 * i + 2]
        require(pb.tag == TEI + "pb" and paragraph.tag == TEI + "p" and paragraph.get(ID)
                and str(i + 1) == page["physical_order"] == pb.get("n"), "Inconsistent physical page order")
        surface = surfaces[pb.attrib["facs"][1:]]
        graphic = surface.find(TEI + "graphic")
        require(graphic is not None and Path(graphic.get("url")).name == page["download_filename"],
                f"Unexpected facsimile for page {i + 1}")
        alto = source / page["alto"]
        require(surface.get(ID) not in seen_surfaces and alto not in seen_files, "Repeated page in manifest")
        seen_surfaces.add(surface.get(ID))
        seen_files.add(alto)
        try:
            tokens, names = annotate_page(paragraph, surface, alto, patterns if i == 0 else None)
        except ValueError as exc:
            raise ValueError(f"{alto.name}: {exc}") from exc
        print(f"{alto.name}: {tokens} tokens, {names} mentions", flush=True)
    require(set(surfaces) == seen_surfaces, "Unreferenced page surface")
    out = issue.with_name(annotated_id + ".xml")
    with NamedTemporaryFile(dir=out.parent, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        tree.write(str(tmp), encoding="UTF-8", xml_declaration=True, pretty_print=True)
        if not out.exists() or out.read_bytes() != tmp.read_bytes():
            tmp.chmod(out.stat().st_mode & 0o777 if out.exists() else 0o644)
            os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("issue", type=Path, help="Plain issue TEI")
    cli.add_argument("source", type=Path, help="Zeit.shift issue directory containing alto/")
    cli.add_argument("manifest", type=Path, help="Page-level PNG manifest TSV for the issue")
    cli.add_argument("--gazetteer", type=Path, required=True, help="Zeit.shift flurnamen-filtered.txt")
    args = cli.parse_args()
    print(annotate_issue(args.issue, args.source, args.manifest, args.gazetteer))
