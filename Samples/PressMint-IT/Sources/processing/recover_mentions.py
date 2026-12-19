# /// script
# requires-python = ">=3.9,<3.11"
# dependencies = [
#   "alto-pipe @ git+https://gitlab.inf.unibz.it/commul/all4ling/alto-pipe.git@592b35e1f8185a382983e6175582b3eb57ebb2b9",
#   "de-core-news-lg @ https://github.com/explosion/spacy-models/releases/download/de_core_news_lg-3.3.0/de_core_news_lg-3.3.0-py3-none-any.whl",
#   "spacy==3.3.1", "thinc==8.0.17", "numpy==1.23.1", "typing-extensions==4.3.0",
#   "setuptools==63.2.0", "click>=8.1,<8.2", "lxml>=4.9,<6",
# ]
# ///
"""Recover occurrence offsets using the historical Zeit.shift extractor (alto-pipe 1.1.2)."""
import argparse
import csv
import hashlib
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

from alto_pipe import alto_pipe as pipe

FIELDS = ("page_text_file", "page_text_sha256", "tei_paragraph_id", "alto_tag_id", "type",
          "zeitshift_form", "surface", "start_token", "end_token", "start_char", "end_char")


def observe_cleanup(candidates):
    """Observe the original set.add operation before repeated mentions collapse into one key."""
    occurrences = []

    def observe(frame, event, function):
        if (event == "c_call" and function.__name__ == "add"
                and frame.f_code.co_name == "_add_ner_to_ners"):
            state = frame.f_locals
            if function.__self__ is state["ners"]:
                occurrences.append((state["ner_type"], state["ner_str"], tuple(state["ner"])))

    previous = sys.getprofile()
    try:
        sys.setprofile(observe)
        keys = pipe.nes_cleanup(candidates)
    finally:
        sys.setprofile(previous)
    if {kind + "\t" + form for kind, form, _ in occurrences} != keys:
        raise ValueError("Observed occurrences differ from historical extractor output")
    return occurrences


def recover(issue, source, gazetteer, output):
    patterns = [{"label": "LOC", "pattern": [{"TEXT": word} for word in line.split()]}
                for line in gazetteer.read_text(encoding="utf-8").splitlines() if line.strip()]
    with (source / "png-manifest.tsv").open(encoding="utf-8", newline="") as stream:
        pages = list(csv.DictReader(stream, delimiter="\t"))
    rows = []
    for index, page in enumerate(pages):
        alto = source / page["alto"]
        raw = Path(str(alto) + ".txt").read_bytes()
        text = raw.decode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        tags = {(el.attrib["LABEL"], el.attrib["DESCRIPTION"]): el.attrib["ID"]
                for el in ET.parse(alto).findall(".//{*}NamedEntityTag")}
        archive = set(Path(str(alto) + ".nes").read_text(encoding="utf-8").splitlines())
        if {kind + "\t" + form for kind, form in tags} != archive:
            raise ValueError(f"{alto}: ALTO and .nes disagree")
        candidates = pipe.alto_ner(text, patterns if index == 0 else None)
        recovered = set()
        for kind, form, tokens in observe_cleanup(candidates):
            key = (kind, form)
            if key not in tags:
                continue
            recovered.add(key)
            start, end = tokens[0].i, tokens[-1].i + 1
            if [t.i for t in tokens] != list(range(start, end)):
                raise ValueError(f"{alto}: discontinuous occurrence of {form}")
            span = tokens[0].doc[start:end]
            rows.append((alto.name + ".txt", digest, f"{issue.stem}.p{index + 1}", tags[key],
                         kind, form, span.text, start, end, span.start_char, span.end_char))
        if recovered != set(tags):
            raise ValueError(f"{alto}: missing mentions for {set(tags) - recovered}")
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("issue", "source", "gazetteer", "output"):
        cli.add_argument(name, type=Path)
    recover(**vars(cli.parse_args()))
