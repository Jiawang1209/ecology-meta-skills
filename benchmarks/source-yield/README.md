# A01/A02 actual numerical-yield observation

[Results](latest-results.json) contain only counts/method metadata, not original papers or scientific measurements. See [validation and limitations](../../docs/validation/2026-11-07-source-yield-a01-a02.md) and [workflow](../../research_pipeline/source-yield-workflow.md).

Protocol: pin the original source inputs and old sealed outputs; give separate clean-context workers only their own original materials/target and a frozen complete bundle; seal first attempts before comparison; independently reread original sources/recompute raw XLSX memberships; keep corrections in separate sealed versions. Count raw cells, author summaries, derived summaries, graphs, related-only outcomes and overlaps separately. Withdraw unsupported earlier labels rather than maximize yield.

Case A01 adds18unique numerical target combinations, not36new independent experiments. Its36derived summaries contain18existing author/graph combinations. Case A02 adds0supplementary targets despite4visible DOC recoveries;6old graph-mean labels are withdrawn because centre identity remains unknown. Missing package contents remain unknown without being attributed to every target field.

Public engineering checks:

```sh
python3 -B -m unittest discover -s tests -p test_raw_summaries.py
python3 -B -S -m unittest discover -s tests -p test_raw_summaries.py
python3 -B -m unittest discover -s tests -p test_legacy_assets.py
python3 -B -S -m unittest discover -s tests -p test_legacy_assets.py
python3 -B -m unittest discover -s tests -p test_skill_bundle.py
python3 -B -m unittest discover -s tests
```

DOC conversion/PDF replay requires existing soffice/pdfinfo; tests retain explicit missing-reader routes. Raw summaries/static DOCX do not require Office. Actual scientific reruns require the original licensed input materials and the retained private recipes/seals, which are not distributed here. Local campaign scripts, four CSVs, Excel and immutable first/corrected drafts are retained under ignored work/a01-a02-yield-20261107. All human/analysis flags remain false; no remote CI, human accuracy or thousand-paper generalization claim.
