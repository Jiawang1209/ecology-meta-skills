# Horizontal and neutral figure digitization

From the complete repository or portable bundle:

```sh
python3 -B -m research_pipeline.figure_geometry_io prepare /data/paper.pdf --page 5 --dpi 300 --out /results/prep
python3 -B -m research_pipeline.figure_geometry_io convert /results/prep/geometry.json --out /results/estimate
python3 -B -m research_pipeline.figure_geometry_io validate /results/estimate/manifest.json
```

Use a rendered image without `--page` if a PDF renderer is unavailable. Image
operations require Pillow; PDF preparation also uses existing `pdftoppm`. Move
the whole estimate package, including its source/page/crop copies. Replaying
its numbers uses retained files, not a PDF renderer. Keep source-only picks
and original figures separately. The original V2 mean-only workflow is unchanged.

Inspect the physical page and the actual crop before filling the recipe.
Coordinates are [x,y] relative to panel.png's top left; `--crop` is left,
top, right, bottom in page pixels. Calibrate on two labelled axis ticks and
verify at least one distinct tick on that same axis. Set `value_axis.orientation`
to horizontal for x-valued plots, vertical for y-valued plots. Only linear
axis-aligned scales are supported. Reversed axes are permitted; lower/upper
refer to numeric value, regardless of which direction the endpoint appears.
Record the bar tip on the value scale, not the bar's length from an assumed zero.

Set `centre_statistic.type` to unknown unless a scoped source says mean or
median; retain a note and evidence with locator, quote and optional physical
page. Error identity is separate: SE, SD or CI needs its own source evidence.
CI level is percentage-scaled, with a matching explicit percent quote, or null.
An author-defined SE does not identify the bar centre. When both a centre and
one endpoint are visible, its distance is available even with unknown centre
identity. The SE/SD estimate fields are filled only when the source identifies
that error type. CI retains absolute endpoints, without deriving SE. Never
average two sides or reconstruct a hidden endpoint.

One synthetic point example for the prepared recipe:

```json
{
  "group_id": "control-harvest",
  "group_label": "Control at harvest",
  "outcome": "Synthetic outcome",
  "scope": "target",
  "centre": {"pixel": [130, 80], "status": "visible", "basis": "bar_tip", "note": "Visible bar tip."},
  "lower": {"pixel": [114, 80], "status": "visible", "basis": "cap", "note": "Lower endpoint cap."},
  "upper": {"pixel": null, "status": "obscured", "basis": null, "note": "Upper cap hidden by another mark."}
}
```

Use `marker` for a visible centre symbol. A visible uncapped end needs
`basis: "uncapped_endpoint"` and `style_evidence` explaining how you know
the line really ends there. For missing marks use null pixel and basis and an
explicit status/reason. If no errors are shown, set error type none and both
ends not_applicable. If the centre is missing but an endpoint is visible, keep
its absolute estimate; the corresponding distance stays null.

For a visible bar tip or capped error endpoint that has already been roughly
selected, ask for a local position suggestion:

```sh
python3 -B -m research_pipeline.figure_pick_assist /results/prep/geometry.json --out /results/pick-review
```

Use the PNG overlay (blue original, orange proposal) and CSV alongside the
complete source page. The default search extends 6 px on each side along the
value axis; `--radius` accepts 2–12 px. The other coordinate stays fixed. The
tool requires supporting dark strokes on both arms, and leaves conflicting,
weak, clipped, unsupported or invisible marks unchanged. Movements below 1 px
are suppressed. Overlapping marks and neighboring lines can still make a
proposal wrong; inspect it before adopting. The tool never assigns a panel,
treatment, centre statistic, error identity or missing endpoint.

For a narrow filled bar, the tool may check inner support 2–3 pixels from the
selected centre line when the wider support is weak. Both inner arms must show
the same filled edge and agree with any supported wide edge; ambiguous wide
strokes cannot be overridden. This excludes the central error shaft but is still
a local advisory position, not full figure recognition. Caps keep their existing
rule. Outlined/very faint bars and unresolved nearby marks can remain without a
proposal; keep the original page, first picks and review evidence.

Proposals are saved separately, with source, crop and recipe hashes. After
review, copy accepted positions into a **new** recipe with valid asset paths,
then run `convert`. Do not change the archived recipe or treat the advisory
sidecar as a scientific result. There is no automatic apply step.

For a checked per-mark review, build from one or more validated geometry
packages. Each label is a local short panel key, not a new scientific group.

```sh
python3 -B -m research_pipeline.figure_pick_review build --figure A=/results/estimate/manifest.json --out /results/point-review
python3 -B -m research_pipeline.figure_pick_review apply /results/point-review/workspace.json --answers /results/returned.xlsx --reviewer "Researcher name" --actor-kind human --out /results/figure-revision
python3 -B -m research_pipeline.figure_pick_review validate /results/figure-revision/result.json
```

Use the editable `review.csv` or the matching XLSX with its `点位复核` tab.
Only change action and note. Each row means one original centre, lower or upper
mark. **采用** uses its pinned visible suggestion, **保留** confirms the original,
and **待定** or blank leaves that point pending. No candidate means adoption
is unavailable. At least one adopt/keep decision is required to export.
Review all original pages/overlays as needed; use `--actor-kind human` only
for actual researcher decisions (AI and test receipts are separate).

The returned table can be sorted or filtered, but keep every row and the
original fixed cells. The result contains the retained review evidence, the
submitted file, per-mark decisions and new figure packages. Missing positions,
units and statistic roles are preserved. Coordinate confirmation does not
authenticate the actor, resolve scientific eligibility or mark a whole figure
analysis-ready. The original packages remain available unchanged.

Read the CSV with the overlay and review notes. Keep panel, treatment, time,
outcome and original denominator linked to the actual source. Use related scope
for a different assay or a contrast/ratio that is outside the target. Pixel
allowances are picking bounds, not confidence intervals or total digitization
error. Unknown values stay blank. An independent source check must verify the
axes, labels, mark visibility and citation scope. Numerical replay does not
verify that the marks were selected correctly or that a declared PDF render
corresponds to that original page. Do not import these geometry results as
author statistics or as legacy mean-only figure records.
