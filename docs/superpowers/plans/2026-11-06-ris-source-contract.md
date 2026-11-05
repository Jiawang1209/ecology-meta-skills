# S1b RIS source reconciliation and product contract 003

Required planning companion to s1b-plan-draft003.md, not an official format specification or implementation GO. RP is `/Users/liuyue/Desktop/Github_repos/meta-skills/work/research-scale-20261105`. This append-only version resolves review001's singleton/date conditions; companion002 remains unchanged. Executable gates remain in the plan; future parent is pending accepted L2b. No source code, parser, test or network was executed for these contract clarifications.

Root's primary prep receipt: RP/s1b-primary-preparation-001/source-receipt.json. Official Zotero translators commit `c7551c1a4d5b9623273119c7fbadf8735731dc92`, RIS.js 245227 bytes, SHA256 `1011694cf9459553ae019fe09c4bbb0b27ad57d739f22bd25cba0ca64d624554`; [pinned implementation](https://github.com/zotero/translators/blob/c7551c1a4d5b9623273119c7fbadf8735731dc92/RIS.js). It is **authoritative implementation evidence, not a normative/exhaustive RIS specification**. Root reports Zotero data-formats documentation acknowledging dialect differences; original RefMan access403 and Clarivate CSS error do not establish a verified full formal standard. No external source was fetched by this author.

Static reconciliation: RISReader lines655–790 recognizes first tag character A–Z/second A–Z or digit, one/two separator spaces, unindented continuation and forgiving record boundaries. addTag2017–2029 writes embedded value newlines without adding indentation; first embedded regression fixture around2200 actually wraps title text unindented. doExport's date branch2160ff emits YYYY/MM/DD/part and ends each record with empty ER plus blank separator. Therefore ordinary unindented multiline exports must be supported. Our strict explicit TY/ER framing and lossless newline projection below intentionally differ from Zotero's forgiving import/heuristic whitespace folding.

**Fixture provenance:** distinguish upstream embedded regression input from an actual application-created Zotero export, and both from our synthetic examples. Before Gate1, root retains a bounded exact upstream input fixture with source commit/line-or-byte locator, original JS string-literal SHA, decoded RIS SHA/bytes and extraction method. Decode only that verified quoted data literal with current trusted inert-data handling; never evaluate/import/execute RIS.js. Do not label that fixture “exported by Zotero.” An actual authorized application export, if available, gets its own original file/source declaration, not an invented export history. Missing vendor-export evidence remains a reported coverage limit, not reason to exclude ordinary wrapped data.

## 3. Versioned product grammar and raw provenance

Use explicit `search-ris-records/1` and `search-ris-capture/1` recipes; claim only the bounded rules below, not all RIS dialects. Unknown valid tags/types/metadata remain occurrences/issues, never silently dropped or scientifically excluded.

**Bytes:** selected regular source, strict UTF8; optional BOM at byte0 only; retain raw bytes unchanged, including LF/CRLF/CR. Scan bounded byte lines first, then decode. Track 1-based line and original zero-based `[start,end)` byte spans, including BOM offset and actual terminators. Unicode code-point indexes cannot substitute for bytes; no replacement/transcoding/entity or compatibility normalization.

**Header precedence:** a left-margin whole line matching `^([A-Z][A-Z0-9]) {1,2}-(?: (.*))?$` is a tag, including empty values. First-letter digits/lowercase, three spaces/tab separators, nonempty control delimiters and missing value separator are unsupported. Valid header recognition happens before continuation; no first-tag/filename guess.

**Malformed tag-like ambiguity:** before treating a non-header as continuation, reject any line whose left-trimmed ASCII space/tab form starts with two ASCII alphanumerics followed by zero-or-more spaces/tabs and `-`; the whole line is already byte-bounded. Also reject a bare or space/tab-followed TY/ER token, case-insensitively, when it failed valid-header recognition. This catches lower-case/digit-leading codes, arbitrarily damaged whitespace separators, missing post-hyphen space, indented tag-looking lines and malformed control lines without a hyphen. Retain original input and exact diagnostic. It deliberately rejects ambiguous prose such as a line starting `we - ...` or `ER discussion`; it must never silently turn such a damaged header into value text. A real fixture with that ambiguity is reported unsupported, not rewritten. Test this exact finite rule and its intentional false-positive boundary; it does not claim to detect every conceivable typo or perform fuzzy recovery.

**Framing:** explicit TY opens, empty ER closes. Nested/repeated TY, missing TY/ER, ER outside a record, nonempty ER or nonblank data outside records rejects the whole import. This strictness is a documented divergence from forgiving Zotero import. Empty type stays as a missing-type issue. EOF after ER is fine; empty intake rejects. Blank/space-tab-only outside-record lines stay retained separator spans.

**Multiline:** inside a record, every non-header/non-tag-like physical line continues the active ordinary field, with or without indentation. Preserve the **entire content**, prefix/whitespace, blank lines, separators and byte coordinates; do not trim, insert guessed spaces or join words. Plain unindented title/abstract/unknown-tag continuations therefore work. Blank lines in AB/N1/N2/RN/KW/any ordinary active field remain empty/whitespace segments, never record boundaries or dropped text. Blank padding after TY before the first ordinary tag is retained as record padding; nonblank continuation there rejects (TY/ER never acquire continuation). After ER, blanks are separators. The finite decoded projection is header value followed by `\n` + each continuation's exact content, explicitly distinct from Zotero heuristic presentation. Literal backslash-n remains literal.

**Occurrence record:** source SHA + RIS ordinal; TY…ER whole-record byte/line span/control proofs; ordered `{tag,segments,joined_value}` entries; each segment's physical line, whole-line/content/value spans and original prefix/terminator; padding/separator spans; derived fields with original entry indexes and issues. Validator resolves every span back to retained raw; record spans/order cover every nonseparator byte. Separate `ris-occ-` IDs derive from whole raw SHA+ordinal; duplicate IDs/DOIs/records remain separate. Same raw/protocol/query yields deterministic records; BOM/newline changes alter source identity. Never infer study/report identity or deduplicate.

## 4. Finite metadata interpretation

Retain every tag occurrence, including uninterpreted values. **Singleton cardinality counts all entries**, including empty/whitespace-only aliases. Zero entries yields null+missing_singleton; exactly one blank entry yields null+empty_singleton; exactly one nonblank entry yields its exact joined literal (no trimming); two or more entries yields null+repeated_singleton regardless of blankness/equality, retaining indexes and per-entry empty issues. No first/last/nonblank precedence. Author/keyword lists are not singletons: retain their empty entries with issues rather than dropping them.

For issue classification only, product blank-set B is the fixed code points U+0009–000D,0020,0085,00A0,1680,2000–200A,2028,2029,202F,205F,3000. Empty means zero code points; whitespace-only means nonempty and every code point belongs to B. Both are blank for singleton eligibility, but distinguish empty_value from whitespace_only_value issues. Preserve every code point/raw byte; do not use dynamic Unicode normalization/strip/isspace for this decision. U+200B is **not** B and stays nonblank literal. B is this recipe's explicit classification, not an asserted official RIS/Unicode standard.

Handwritten expected alias cases: TI=`''`,T1=`Real` → title=null/repeated_singleton; TI=` \t`,T1=`Real` → same plus whitespace_only_value; a sole TI=` \t` or NBSP → null/empty_singleton; sole TI=` Real ` → exact literal including spaces; sole TI=U+200B → exact literal. DO=`''`,DO=`10.1234/abc` → scalar DOI=null/repeated_singleton, with both unchanged per-entry normalize_doi results; a sole valid DO may supply its helper-derived key. Compare these explicit expectations, not values computed by the parser under test.

| Tags | Derived view and preserved uncertainty |
|---|---|
| TY | Literal type; JOUR/BOOK/CHAP/CONF/THES/RPRT/ELEC/GEN labels only. Other/empty type gets unsupported/missing issue, not record deletion |
| ID | Source identifier only; not global paper/study ID |
| TI/T1; JO/JF/T2; AB/N2 | Title/container/abstract alias families; exact newline projection and all source entries retained; no guessing a journal from a container label |
| AU/A1 | Ordered author strings/tag indexes, including wrapped values; no comma/semicolon name split, merge or dedup. A2/A3 remain separate contributor entries |
| KW | Ordered keyword strings/segments, no splitting or eligibility filter |
| DO | Every joined string uses unchanged existing normalize_doi, even empty entries. Scalar key requires exactly one total DO entry, nonblank by B and a valid helper-derived normalized key. Repeats/invalid/multiple IDs retain all raw results/issues; never mine UR for a DOI |
| PY/Y1/DA/Y2 | Separate tag-role date declarations, never assumed interchangeable publication/search/export dates; see precision rules below |
| LA | Exact ordered values; unmapped_language_declaration/empty_language issues. No ISO-code guessing, translation or language filter; multiple languages are not automatically conflicting |
| UR | Literal URL/provenance only, no fetch/download/access/fulltext claim |
| All others | Ordered complete entries + uninterpreted_tag issue. N1/RN/L1/L2/L3 multiline bytes remain data; no source instructions/scripts are executed |

**Dates:** whole literal only: four ASCII year digits (0001–9999), month/day exactly two zero-padded digits and Gregorian-valid. ISO YYYY-MM-DD is supported. Slash form has one to four components; split at most three times, retaining the fourth component verbatim, including further slashes. Empty trailing month/day components reduce precision; a nonempty day without month is invalid. No trimming around calendar components. Return `{year,month|null,day|null,precision}` or null; fourth-component part is separately retained, never interpreted as a season/range/timezone or canonical full date. Invalid metadata yields raw+issue, not record rejection.

| Literal examples | Parsed prefix | Date issue |
|---|---|---|
| `2020`, `2020/`, `2020//`, `2020///` | year2020/month=null/day=null/precision=year | none |
| `2020/03`, `2020/03/`, `2020/03//` | year2020/month3/day=null/precision=month | none |
| `2020/03/04`, `2020/03/04/`, `2020-03-04` | year2020/month3/day4/precision=day | none |
| `2020//04/` | null | day_without_month |
| `2020/3/04/`, `20/03/04/`, ` 2020`, `2020/03/04 ` | null | invalid_date_shape |
| `0000/01/01/`, `2020/00/01/`, `2019/02/29/` | null | invalid_calendar_date |
| `2020/02/29/` | year2020/month2/day29/precision=day | none |
| `2020/03/04/ ` or fourth part containing only B | same valid day prefix; part exact, blank=true | whitespace_date_part |
| `2020/03/04/Spring`, `2020/03/04/early/late` | same valid day prefix; exact respective part | uninterpreted_date_part |
| `2020///Spring` | year2020/month=null/day=null/precision=year; exact part | uninterpreted_date_part |

Absent/zero-length part gives no part issue; nonempty B-only part gets whitespace_date_part; other nonempty part gets uninterpreted_date_part. A nonblank part never repairs an invalid prefix. Repeated date tags stay independent without preferred/“corrected” dates or Y2 publication inference. These dates never supply searched_at or apply query restrictions. Tests use independently written literal expected prefixes/issues and verify unchanged joined text/segment bytes; do not generate expected dates through the parser's own classification logic.
