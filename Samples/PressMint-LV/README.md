## Initial TEI sample — 2026-12-04

PressMint-LV is the Latvian contribution to the CLARIN PressMint project, prepared by the National Library of Latvia (NLL; Latvijas Nacionālā bibliotēka). The Institute of Mathematics and Computer Science, University of Latvia (LUMII), contributed to the project's OCR infrastructure by providing a 192-core server for Tesseract processing. The corpus is based on the digitized historical daily newspaper *Jaunākās Ziņas* (1911–1940), available through the library's [Periodika portal](https://periodika.lndb.lv/#periodicalItem:1330).

This initial, unannotated TEI sample contains eleven newspaper issues from five representative years (1911, 1920, 1928, 1936 and 1937), covering different historical orthographies, typographic conventions and digitization workflows.

| Year | Issues | Selected OCR source |
| --- | ---: | --- |
| 1911 | 2 | Tesseract re-OCR, historical Latvian/Fraktur |
| 1920 | 2 | Tesseract re-OCR, historical Latvian/Fraktur |
| 1928 | 2 | Tesseract re-OCR, historical Latvian/Fraktur |
| 1936 | 3 | Tesseract 5 re-OCR |
| 1937 | 2 | Existing ABBYY FineReader OCR |
| **Total** | **11** | |

The corpus comprises 182 source pages, 3,689 TEI paragraphs and 330,237 whitespace-delimited words in paragraph and heading content (not a linguistic token count). It is distributed as a corpus-level TEI XML document and eleven issue-level TEI XML documents organized by publication year.

### 1. Source digitization and OCR

The newspaper was digitized by the National Library of Latvia. The historical digitization workflows included Tesseract 3.02, ABBYY FineReader and CCS docWorks. The source material consists of scanned page images, ALTO XML containing OCR text and layout information, METS XML describing document structure and file relationships, and descriptive bibliographic metadata.

For nine of the eleven sample issues, newer OCR witnesses produced by a line-level re-recognition workflow were selected instead of the earlier Tesseract 3 results. Representative re-OCR ALTO records document:

- Tesseract 5.3.4 with the custom historical Latvian OCR model `Frak_LV_280721_500k`, adapted to historical Latvian print and Fraktur typography.
- Re-recognition of text-line image regions using existing ALTO layout coordinates, rather than a new full-page layout analysis.
- Processing at a configured resolution of 300 dpi, with padded line crops, LSTM recognition (OEM 1), single-line segmentation (PSM 7) and a raw-line fallback (PSM 13) when the primary result is empty.
- Unicode NFC normalization and removal of XML-incompatible control characters during OCR output preparation.

The re-OCR processing information is recorded in the corresponding ALTO metadata. The two 1937 issues retain their existing ABBYY FineReader OCR. No fusion of competing OCR witnesses is used in this sample. Earlier OCR and original digitization files are retained separately; the TEI extraction and modernization pipeline does not modify its source XML.

### 2. Structural reconstruction and TEI conversion

A Python-based processing pipeline reconstructs the newspaper issues from the selected ALTO and METS XML files and accompanying descriptive metadata.

- ALTO supplies the recognized text and text-block identifiers.
- METS provides logical and physical document structure and references to ALTO blocks, allowing text to be grouped into articles, advertisements and other newspaper divisions, including divisions spanning multiple pages where supported by source references.
- Bibliographic metadata supplies the newspaper title, issue number, publication date, digital object identifier and other available source information.
- The extraction resolves source references, preserves source-defined reading order where available, and reports missing or incomplete content rather than treating it as successfully reconstructed.
- The resulting issue-level TEI documents use stable identifiers and are assembled into a corpus-level TEI document using XInclude references.

This sample follows the [PressMint encoding guidelines](https://clarin-eric.github.io/PressMint/). Structural reconstruction is still being refined, particularly where OCR text blocks are not assigned to logical divisions in METS.

### 3. Rules-based OCR cleanup and orthographic modernization

The initial TEI transcription is further processed using a deterministic, versioned Python text-modernization pipeline. Its rule set builds on earlier manually developed historical Latvian conversion rules and accumulated experience with recurring OCR errors in the library's digitized collections.

The objective is to make the texts more suitable for contemporary Latvian linguistic analysis while preserving the original meaning as far as possible. The result is a modernized reading text, not a diplomatic transcription.

The processing includes:

1. **Unicode and typographic normalization.** Canonical Unicode composition (NFC), normalization of selected dash combinations and correction of selected glyph confusions.
2. **OCR artifact correction.** Context-sensitive rules address recurring recognition errors, including duplicated uppercase letters, unintended repeated lowercase characters and malformed character combinations. Ambiguous cases may be flagged for review rather than automatically changed.
3. **Dehyphenation.** Existing ALTO substitution information is used during extraction where available. Subsequent text processing joins selected words split by line-break hyphenation, including historical equal-sign hyphenation patterns. Genuine lexical hyphens are not intentionally removed.
4. **Historical character and spelling conversion.** Contextual rules normalize historical long-s forms, obsolete letters such as `ŗ`, historical `w` and `z` conventions, vowel-length notation, selected historical `ee` spellings, consonant clusters and historical prefixes. Broad historical spelling rules are conditioned on evidence of historical orthography to reduce unwanted changes in modern text.
5. **Lexical refinements.** A limited set of established word-level and contextual replacements handles selected historical forms and recurring recognition errors. This is not unrestricted dictionary-based correction.
6. **Provenance and consistency checks.** The pipeline records rule identifiers, application counts and transformation spans in separate reports, together with input and output checksums. The modernization stage preserves the TEI structural hierarchy, identifiers and references; corpus statistics are recalculated after text processing.

Across the eleven issues, the modernization stage reduced the whitespace-delimited word count from 339,628 to 330,237 while preserving all 3,689 paragraphs. The difference reflects the combined transformations, including dehyphenation, and is not an OCR accuracy measure. The rules are reproducible but do not guarantee linguistic correctness.

### 4. Validation, availability and licensing

The sample was formally validated against the PressMint toolchain at upstream revision `ca834215b97127a37b0b5d91e5126c8492c79d04`: twelve Relax NG schema checks, twelve content checks, twelve reference checks and one expanded-corpus schema check (37 checks in total, with no reported errors).

Publication metadata includes institutional and personal attribution and CC BY 4.0 licensing. The XML documents are made available under the [Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/).

### 5. Limitations and future development

Residual OCR errors, historical spelling inconsistencies, occasional OCR coordinate/confidence data embedded in text and incomplete structural reconstruction remain. The rules-based approach may also introduce incorrect substitutions, particularly in ambiguous historical forms, proper names or unmarked non-Latvian passages. Formal XML validation does not establish transcription accuracy.

The wider newspaper collection comprises approximately 8,700 issues and 388,000 articles. Future work includes improving structural coverage, refining OCR correction and modernization, evaluating the use of alternative OCR witnesses, integrating facsimile links to the available scanned images, and adding linguistic annotation before scaling up the corpus. Available source metadata will be retained wherever possible.

### Earlier experiments

An earlier exploratory workflow used the multimodal Gemini 2.5 Flash model with page images and OCR text to investigate OCR correction and historical spelling modernization. The initial TEI sample described above does not use Gemini-generated corrections; it uses the selected OCR witnesses and the deterministic rules-based pipeline instead.
