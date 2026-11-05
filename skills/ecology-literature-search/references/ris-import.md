# Bounded RIS import

Use this recipe for UTF8 RIS bibliographic exports. A source may contain an
optional initial UTF8 BOM and LF,CRLF or CR lines. Preserve the original file;
the supported grammar is deliberately narrower than every vendor dialect.

The rules were reconciled with the
[pinned official Zotero translator](https://github.com/zotero/translators/blob/c7551c1a4d5b9623273119c7fbadf8735731dc92/RIS.js).
Its embedded regression input is development evidence, not an application-created
export or a normative/exhaustive format standard. Real export dialect coverage
must be reported separately.

## Run an import

The [synthetic RIS input](../../../examples/search-ris/export.ris) demonstrates
multiline values, repeats and uncertainty.

Use an existing `search-protocol/1` or prepare one through
[search workflow](search-workflow.md). Protocol approval stays as supplied;
the import does not apply scientific eligibility or search restrictions.

```sh
mkdir -p work/ris-demo
python3 skills/ecology-literature-search/scripts/ris_import.py import --protocol examples/search-ris/protocol.json --query-id q1 --source examples/search-ris/export.ris --out work/ris-demo/capture
python3 skills/ecology-literature-search/scripts/ris_import.py validate work/ris-demo/capture
```

The [RIS CLI](../scripts/ris_import.py) returns an external capture SHA. Keep that
receipt and the entire output directory; after relocation use
`validate NEW_ROOT --expected-sha256 EXTERNAL_SHA`. Absolute script/input/output
paths work from another directory. The examples are explicitly synthetic, not
a real search or application export. Choose a fresh output for every attempt.

Omit `--searched-at` and `--reported-hits` unless their actual declarations are
available. `imported_at` is sampled import UTC, not search/export time. The recipe
is manual intake even if its protocol query declares Europe PMC. URL fields are
retained as literals; no URL or full text is fetched by RIS import.

## Supported framing and preservation

A left-margin header has an uppercase first letter, uppercase letter/digit
second character, one or two spaces, a hyphen and an optional space+value.
Explicit TY opens a record and empty ER closes it. Missing/nested TY/ER,
nonempty ER, orphan data and damaged/ambiguous tag-like lines reject the import.
For example an indented tag-looking line or a line starting `we - ...` is
unsupported rather than silently repaired into prose. This is an intentional
strictness boundary; preserve the failed original and diagnostic.

Ordinary values may continue on indented or unindented lines, including blank
lines. They retain exact content and newline projection, not guessed spaces;
literal backslash-n remains literal. Blank padding and separators remain
located. Original byte spans, physical line numbers, prefixes/terminators,
controls, repeated tags and uninterpreted entries remain traceable to raw bytes.
A BOM has its own source prefix span; semantic TY-through-ER spans start after
it, while a first physical line includes it. Unicode character indexes do not
substitute for byte offsets.

Every occurrence remains separate. Singleton aliases count all entries,
including empty/whitespace-only values; repeats yield null plus issues rather
than selecting a nonempty/first/last value. Ordered authors and keywords are
not split or deduplicated. DOI helpers retain every original result; repeated
DO fields do not become one asserted DOI. Unknown tags/types, languages and
invalid dates stay data/issues, not scientific exclusions.

Dates retain distinct PY/Y1/DA/Y2 roles. Valid fixed-width dates may have year,
month or day precision: `2020/` is year, `2020/03/` is month, and a nonempty day
without a month is invalid. A fourth slash part remains literal and unclassified;
there is no date precedence, season interpretation or search-time inference.
Whitespace classification uses the recipe's fixed set without trimming stored
values; a zero-width space remains a nonblank literal.

## Package, budgets and errors

A successful `search-ris-capture/1` package contains exactly protocol.json,
raw/export.ris,records.json,capture.json and the raw directory. Original protocol
and RIS bytes remain verbatim. Derived `search-ris-records/1` records.json must
retain the exact canonical producer encoding; reformatting/re-pinning it is not
a supported correction. Current trusted replay rederives its bounded bytes from
raw/protocol/query, rather than trusting capture-provided derivations or scripts.

Hard ceilings are16MiB source,10000occurrences,1Mi characters per joined field,
1MiB per physical line,200000physical lines,100000ordinary entries total,
4096per record and256MiB derived JSON. The protocol's lower source/record/field
budgets prevail. Controls, padding and continuations count toward applicable
limits. A limit is not permission to silently truncate a source or claim its
prefix hash as a whole-file identity.

Malformed syntax/UTF8/budget/input or validation failures exit2 with a bounded
diagnostic. Do not count them as successful/partial captures or modify the
original to hide a failure. Derivation/size checks precede exclusive output
reservation. A caught payload-write failure cleans only the newly owned output;
cleanup failure retains residual evidence and reports failure. Refusing an
existing output never grants permission to clean it. This is not a claim of
power-loss/crash atomicity or automatic recovery.

Report actual occurrence count, metadata issues and unknown search time/hits.
Imports preserve duplicates and uncertainty; screening, eligibility, experiment
identity, human reference and analysis readiness remain separate decisions.


For recipe-level diagnostics, inspect the current trusted [parser](../scripts/ris_parser.py)
and [capture contract](../scripts/ris_contract.py).
