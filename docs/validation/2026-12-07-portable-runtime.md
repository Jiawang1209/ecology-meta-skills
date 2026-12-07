# Runtime capability inventory and portable value-only Excel

Third approved improvement, branch `codex/skill-portable-runtime`, based on main `44a3b20`. [Operational commands](../../research_pipeline/portable-runtime-workflow.md) are shipped in the complete bundle.

## Delivered behavior

The doctor is a read-only, bounded version/package inventory. Explicit/canonical R arguments take precedence over the intended `/usr/local/bin/Rscript`, then PATH; selected-library packages do not silently fall back elsewhere. Missing optional tools and unknown library/host dispatch remain distinct. Native PDF/OCR report their actual POSIX/Poppler/Tesseract prerequisites. Host independent-reader availability is only a declaration, and artifact-tool availability is only version inventory, not a rendering test.

The existing eight-sheet evidence projection now exports typed, value-only XLSX without Node. Explicit artifact runtime requests/configuration preserve errors; they do not silently fall back. New `@2` manifests record backend, value-only, actual rendered/recalculated states; basic records both false. Original records, source copies, relative links, nulls/zeros/bools/text/Unicode and formula-looking strings retain their meaning. The basic writer preserves the existing Arial10/A1 audit layout; this is not an automatic primary research-table mapper.

Legacy `@1` files retain their original raw string-readback semantics, including the former raw inline serialization of OOXML-looking tokens. New `@2` remains strict one-pass decoded OOXML; treating raw legacy syntax as a new file is rejected. Both versions still check canonical projection, source identity, file pins and exact closure before workbook values. Legacy validation is not a certificate of native Excel display behavior.

## Actual checks and discovered failures

The first basic file passed every Python cell/link check but the installed host reader rejected prefixed OPC content-type tags. An isolated diagnostic changed only that ZIP member and imported all8 tabs successfully. The writer now emits interoperable default OPC namespaces; the original failed file and diagnostic copies remain retained.

Independent v2 QA matched all1193 cells (968 strings,21 numbers,6 booleans,198 blanks),161 native links and26 source/package pins. The installed optional host renderer imported the saved workbook directly;32 windows across all8 tabs and long-table tails were visually inspected without material clipping. Formula-looking `=1+1` remained literal text.

The final v3 uses the same sealed selection. Only `xl/workbook.xml` changes to store prescribed `calcPr` preferences (`autoNoTable`, iteration enabled,100/0.001). Removing that element restores the prior XML bytes; projection, worksheets, styles and relationships remain byte-identical, so unchanged renders were reused. Both bundled saved-file checks passed; v3 again matched all1193 typed cells and161 links after import. Its SHA256 stayed `ff6fc2ceebeb5b244ea9520c5b6657f7e35ef4bab937ded1c9933e5d08a9304f` before/after QA. Preferences do not imply that basic export executed recalculation.

Actual R testing exposed and fixed a second issue: `Rscript -e` already handles trailing arguments, so an extra `--args` became the library name. The corrected probe, using the explicitly selected existing library without installation, found jsonlite2.0.0 and correctly reported metafor absent. Mocked version checks alone had not established this behavior.

## Verification

- 59 current doctor/basic/export/instruction compatibility checks passed, including actual R and optional host import, old serializer bytes, strict new-version rejection, protected source records and finite old instruction authority.
- 37 complete portable-delivery checks passed. A moved bundle with no site packages, no PATH tools/Node configuration exported the basic8-tab package; original selection removal and another package move did not break validation. Doctor and the source-pinned blind evaluator resources are included explicitly.
- Independent SPEC and QUALITY passed after the legacy escape-token gap was fixed. Prior registry bytes and all9 authentication function bodies remain unchanged; only finite44-era profiles/pairs and the two reviewed instruction pins were appended.

Runtime probes, source-bound synthetic pilot, failure versions, editable verification scripts, all PNGs and independent receipts remain in ignored `work/iteration-20261207/stage3-real/` and `stage3-visual/`. No native Excel application was opened. The optional PNG renderer displays booleans as1/0 and normalizes explicit empty strings to null; authoritative saved OOXML distinguishes these types. No workbook was rewritten by QA, no global configuration/dependency changed, and no scientific accuracy or analysis readiness was established.
