# Bounded native PDF and OCR table candidates

Second approved improvement, developed on `codex/skill-complex-tables` from main `ad9d02f`. The [operational guide](../../research_pipeline/pdf-table-workflow.md) describes explicit physical regions and context; the controller constructs recipes, rather than requiring scientist-authored JSON.

## Behavior

Native Poppler readings retain font, coordinates and raw fragments. Excluding a significance marker requires its exact fragment and a separate source-note quote/rationale. Unit exponents remain in context. Numeric tokens are neutral `centre`/`error`; SD/SE/units/count scopes are separate attributed interpretations, not inferred or promoted. Explicit OCR retains page raster, TSV confidence and unknown/malformed tokens as estimates. No conversion, analysis adoption or automatic table discovery is provided.

Closed packages retain original PDF, raw reader results, page images, explicit recipe, cell crops and derived candidates. Retained replay needs no original paths or external tools. A separate full rerun verifies the complete required recorded tool identities against current trusted resolvers and executes only those resolved tools. Invalid page/tool/DPI receipts reject before any tool resolution. Source/geometry/output/process limits are enforced; POSIX is required for actively bounded child-process execution.

## Real format regression

The already exposed [silver-maple article](https://doi.org/10.7717/peerj.5958), physical PDF page7, was retrieved as the published version from the [current PMC Cloud service](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/). Metadata license is CC BY; its MD5 matched the downloaded PDF. PDF SHA256: `9e64c69dbfeeb5d30362b2289578b76952231e6add59f97708b42fe453161628`. Original source, acquisition receipt and code-generated page render remain local.

Ordinary flat text joins SD1.8 with its significance superscript1 into1.81. The native candidate retains all four fragments `62.7`, `±`, `1.8`, `1`, then excludes only the note-supported marker. All72 selected dry-mass cells parse; independent physical correspondence checks against the retained HTML original/first reading match72/72 cells and144 centre/SD values. Each check also binds actual arm, harvest section, dry header and organ. No biological n or analysis eligibility is inferred by this helper; count scope remains unknown.

The real OCR full72 selection rejects incomplete/ambiguous OCR geometry. An explicitly selected first-cell package retains tokens `62.7`, `1.8` with omitted± and `parsed=null`; no native/reference value repairs the OCR. Both the native package and this OCR package passed actual reader reruns against the original source SHA. This is one exposed-paper cross-format regression, not a new blind test or a robust scanned-paper accuracy result.

Editable pilot scripts, all72 comparison driver/receipt, initial failures and final `native-cells-v2`/`ocr-first-cell` packages remain under ignored `work/iteration-20261207/stage2-real/`. Earlier `native-cells` is preserved pre-review evidence with the old `mean` key; current outputs use neutral `centre`.

## Verification and review

- 15 PDF tests passed, including real external readers, annotation/geometry, unknowns, source changes, relocated replay, repinned row rejection, malicious recorded-tool paths, strict JSON, active output/deadline bounds, expansion failure without a successful seal, and malformed reader receipts.
- 7 new instruction compatibility checks and5 prior blind-epoch checks passed. Exact previous ad9 inventories/finite pairs remain supported; all prior registry bytes and9 authentication functions remain unchanged. The old blind-epoch assertion now binds its reviewed archive family instead of rejecting future separately reviewed families.
- 35 portable delivery checks passed, including the exact new resources and moved PDF candidate validation without originals/site packages/external tools. After final metadata changes, the two relevant PDF delivery/moved tests were independently rerun with the full current PDF/auth checks:29 passed.
- Independent SPEC and QUALITY passed after JSON/process bounds, full72 comparison and receipt-schema gaps were corrected. Root inspected the original full table page and actual cell crop.

These checks establish bounded software behavior and retained-source consistency. They do not authenticate arbitrary replacement archives, certify semantic interpretations, solve all scanned tables or establish scientific accuracy. No global installation, formal dataset modification or remote push was performed.
