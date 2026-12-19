# PressMint-IT review sample

The Institute for Applied Linguistics at Eurac Research, Bolzano/Bozen, prepared these three German-language issues from the Zeit.shift collection supplied by the Landesbibliothek Dr. Friedrich Teßmann. Egon W. Stemle coordinates the contribution. The plain and linguistically annotated corpus roots include the same issues in chronological order.

| Newspaper | Date | Issue | Physical pages | Named-entity mentions |
|---|---|---|---:|---:|
| Tiroler Sonntags-Bote | 1886-01-03 | No. 1, Bozen | 8 | 533 |
| Der Tiroler Wastl | 1901-01-20 | No. 47, with supplement no. 7 | 12 | 358 |
| Der Tiroler Wastl | 1905-01-01 | No. 255, Innsbruck | 12 | 356 |

The 1901 supplement, *Tirol’s Kunst- & Geistesleben*, identifies itself as the supplement to no. 47. Pages 1–8 follow the main METS record and pages 9–12 follow the supplement’s record. Both records have the same METS object identifier. The nested bibliography, separate source directories and per-page manifest preserve the distinction. [Main issue](https://digital.tessmann.it/tessmannDigital/Zeitungsarchiv/Tagesausgabe/Zeitung/62992/20.01.1901/targetMediaPage-1.html) · [Supplement](https://digital.tessmann.it/tessmannDigital/Zeitungsarchiv/Tagesausgabe/Zeitung/62993/20.01.1901/targetMediaPage-1.html)

## Sources and facsimiles

Each issue directory in `Sources/` contains the original METS, ALTO, page text, entity inventories and classification files. Each `png-manifest.tsv` links the original TIFF reference and ALTO to a full-page PNG, Teßmann viewer URL, archive object number, pixel dimensions and SHA-256 digest. The relative path to the single packaged PNG serves both TEI versions. METS preserves the original TIFF references. The PNGs were downloaded through **Hohe Auflösung → Downloaden / Drucken → Gesamte Ansicht → PNG**. Their dimensions can be checked against ALTO. The original TIFF pixels were unavailable for comparison. [TIRSO source revision](https://gitlab.inf.unibz.it/commul/zeitshift/data/tirso/-/tree/895b7589892408d03181363f11b19f16a4d1922b) · [TIWAS source revision](https://gitlab.inf.unibz.it/commul/zeitshift/data/tiwas/-/tree/e5846dc3cf4c5d116b20a24b8d1d7cff820a0f8d)

The Zeit.shift text dataset uses CC BY 4.0. Credit the Landesbibliothek Dr. Friedrich Teßmann for the scans and Zeit.shift for the processed data. Zeit.shift lists the Teßmann scans under CC BY-NC 4.0. Teßmann separately authorised their inclusion in PressMint. Confirm the wording for facsimile reuse with the contributor before the full release. [Dataset licence](https://gitlab.inf.unibz.it/commul/zeitshift/data/bundle/-/blob/0d3f9e722be70e124b772a9c35cda2a446c188e6/LICENSE.txt) · [Zeit.shift image licensing](https://commul.github.io/all4ling/projects/zeitshift/about/#licensing)

## Encoding for review

Each page break points to one facsimile surface. A single TEI paragraph reproduces the supplied page string, including OCR errors and its extraction order. On page 4 of the *Sonntags-Bote*, for example, the extracted text starts with the imprint at the foot of the page. We invite review of this segmentation and of the 1901 supplement before processing the rest of the collection.

The `.labels` classifications apply to whole pages through `surface/@ana` in both editions. The local taxonomy supplies their German labels and English descriptions. In the annotated edition, each `name/@type` encloses the recognised `w` and `pc` tokens of one PER, LOC, ORG or MISC occurrence. The per-issue `entity-mentions.tsv` maps each occurrence to the archived ALTO tag and the exact OCR span using zero-based, end-exclusive token and character offsets. Repeated occurrences have separate rows.

## Reproducing the checks

From the repository root, install the PressMint prerequisites and use Python 3 with Pillow for the image checks. The upstream Makefile includes the national code `IT`.

```bash
sample=Samples/PressMint-IT
make validate-IT validate-content-IT uniqIdsTaxonomies-IT
python3 "$sample/Sources/processing/verify_sample.py" "$sample"
```

All three issues passed the submission branch’s schema, link, character, content and taxonomy checks. The independent checks cover 32 PNGs, 28,886 tokens and 1,247 entity occurrences. The PressMint CoNLL-U export preserves every token’s OCR form and entity boundary. All six TEI components reproduce byte-for-byte from their curated headers and source files.

To rebuild a component, start with its curated issue header and manifest. Set `gazetteer` to the pinned Zeit.shift location list (SHA-256 `582513114ade57ff5770dcf428bac0244cdb37925d1e1360232d960e020ff14b`). The example below regenerates the plain text from the source pages and annotates it with the original German model. [Gazetteer](https://gitlab.inf.unibz.it/commul/all4ling/data/ner/-/blob/f0825fa7bc5dd6c59eb12d62b38a873c663b10a3/flurnamen-filtered.txt) · [Zeit.shift extractor](https://gitlab.inf.unibz.it/commul/all4ling/alto-pipe/-/tree/547f44d1e3e8d30095dc69c355e66d268051dff1)

```bash
tools="$sample/Sources/processing"
issue="$sample/1901/PressMint-IT_1901-01-20-TIWAS.xml"
source_issue="$sample/Sources/TIWAS_19010120"
python3 "$tools/build_issue.py" "$issue" "$source_issue"  # requires lxml
uv run --python 3.9 "$tools/annotate_issue.py" "$issue" "$source_issue" \
  "$source_issue/png-manifest.tsv" --gazetteer "$gazetteer"
```

The independent reference can also be regenerated. The script loads the pinned historical extractor (version 1.1.2) and records the occurrences before its cleanup function deduplicates them. [Historical extractor](https://gitlab.inf.unibz.it/commul/all4ling/alto-pipe/-/blob/592b35e1f8185a382983e6175582b3eb57ebb2b9/alto_pipe/alto_pipe.py)

```bash
uv run --python 3.9 "$tools/recover_mentions.py" "$issue" "$source_issue" "$gazetteer" \
  /tmp/pressmint-mentions.tsv
cmp "$source_issue/entity-mentions.tsv" /tmp/pressmint-mentions.tsv
```

For a new issue, put the downloaded PNGs in its `Facsimile/` directory under the archive filenames. Supply each source METS and the corresponding first individual page URL in the desired reading order. The 1901 issue uses two parts.

```bash
viewer=https://digital.tessmann.it/tessmannDigital/Zeitungsarchiv/Seite/Zeitung
python3 "$tools/build_manifest.py" "$source_issue" \
  --part main/19010120_mets.xml "$viewer/62992/1/20.01.1901/355491/1" \
  --part supplement/19010120_mets.xml "$viewer/62993/1/20.01.1901/356949/1"
```

## Contribution code and distribution

Eurac Research submits these German-language newspapers on behalf of CLARIN-IT. The corpus code is `IT`. Both corpus roots and the newspaper texts declare German (`de`). The upstream `data` branch renamed its empty Italian sample directory to `PressMint-IT-BZ` on 26 May 2026. Please confirm the national code during review. [Upstream directory change](https://github.com/clarin-eric/PressMint/commit/a9daa4d262df472c117829b1a2a382422381bc76)

The unmodified `make test-build-IT` completed with an empty build error log. The build issued warnings for the sample title and edition metadata, two OCR underscore lemmas and the missing vertical-corpus registry. The German Universal Dependencies level 1 validator passed all three CoNLL-U files.

The stock builder associates `IT` with Italian. Its CoNLL-U export preserves German text and `# lang = de`, but its distribution copies of the shared topic and named-entity taxonomies contain Italian and English descriptions. The submitted taxonomies contain German and English. Please retain German descriptions for this collection when assembling the release.

For a standalone export, package the page images at the paths used in the component XML. The following commands also restore the submitted German and English descriptions for the shared taxonomies used in that export. Set `export_dir` to its absolute path.

```bash
(cd "$sample" && rsync -aR Sources/*/Facsimile/ "$export_dir/")
for taxonomy in "$sample"/PressMint-taxonomy-*.xml; do
  name=$(basename "$taxonomy")
  if test -f "$export_dir/$name"; then cp "$taxonomy" "$export_dir/$name"; fi
done
```
