# Incremental screening and local-source updates

Use `review_update.py` when a researcher has an explicitly selected, validated
native screening checkpoint and an explicitly selected new canonical screening
registry. The agent generates the JSON definition from those records and the
researcher's explicit report/source/protocol choices. The researcher does not
need to author JSON. This command performs no search or reading and supplies no
scientific decisions.

```sh
python3 -B -S research_pipeline/review_update.py build \
  --input /absolute/path/update-input.json --out /absolute/path/new-update
python3 -B -S research_pipeline/review_update.py validate \
  /absolute/path/new-update --expected-sha256 <returned-receipt-sha256>
```

The output directory must not exist. It must not overlap the definition, either
input checkpoint, or any supplied source file. Existing sources, native
checkpoints and decisions are read only. No latest modification-time selection,
network request, global installation or hidden source patch occurs.

The closed `screening-update-input/1` object has these fields:

| Field | Required value |
| --- | --- |
| `schema_version` | `screening-update-input/1` |
| `previous` | `{directory, receipt_sha256}` for a native `screening_decisions` checkpoint; the external SHA is required |
| `registry` | `{directory, receipt_sha256}` for the explicitly named new `screening_registry` checkpoint; the external SHA is required |
| `reports` | Complete native report mappings: `{report_id, members, local_sources, reason}`; include every prior report ID, and explicitly map each additional report |
| `sources` | Complete current local-source coverage: `{report_id, source_id, path, sha256, bytes}` for every entry in the reports' native `local_sources`; paths resolve relative to the definition |
| `protocol` | `null` to reuse the prior native protocol, or a complete explicitly revised native protocol |
| `reason` | Nonempty explanation of this explicitly selected update |

`members`, protocol and source declarations use the existing native screening
schema. The new registry must retain every previous capture, including its
original bytes. Reports and studies are not inferred from DOI/title matches.
Unassigned registry occurrences remain native unassigned occurrences; adding a
capture does not silently invent reports. Every additional report requires its
own explicit mapping. Existing report identities may be revised explicitly;
changes to members or their metadata invalidate that report's carried decisions.
Changing ownership of a member across reports also invalidates prior decisions.

Unchanged decisions retain their original IDs, actor, AI/human layer, declared
origin, supplied reading evidence and outcomes. Any protocol revision
conservatively invalidates all prior decisions. Source SHA/length/removal or
addition changes invalidate fulltext decisions. Metadata-based title/abstract
decisions can remain when only local bytes change; title/abstract decisions that
cite the changed local source are invalidated as well. No new decisions are
synthesized. Additional reports and invalidated decisions are absent from the
successor decision list, producing native `unassessed` where applicable. Missing
fulltext or access gaps never become an automatic exclusion.

The immutable `screening-update/1` closure retains:

- `previous/`: the entire selected native screening closure, preserving its
  reports, decisions and original registry/captures;
- `new_registry/`: the entire explicitly selected new canonical registry;
- `sources/0001.bin`, etc.: all actual current local-source bytes;
- `successor/`: an ordinary native screening checkpoint, with the prior views
  and the applicable carried decisions;
- `input.json`, `delta.json`, `receipt.json`: normalized portable definition,
  explicit carried/invalidated decision IDs and reasons, and exact file pins.

Validation checks the external receipt when supplied, closed inventory, hashes
and byte counts, invokes the existing native screening and registry validators,
recomputes the delta and successor, and rechecks observed inputs. The closure can
be moved outside Git and validated with `python3 -B -S` while the trusted package
code is available. Retained capture code is never executed as a replacement for
the trusted native validators.

The wrapper proves only its own explicit previous-closure relationship. The
successor's native `parent_check` remains `supplied_not_checked`; no broader
ancestry or freshness authority is claimed. Prior native `local_sources` were
supplied declarations. Comparing them with newly observed retained bytes does
not independently establish prior possession or reading. Current bytes are
bounded and retained; scientific validity, authorship, study independence and
human review are not authenticated.

Bounds are finite: 16 MiB definition, 64 MiB per current source, 1,000 current
sources, 10,000 closure files and 256 MiB total output (including duplicated
native closures). Inputs beyond a bound are refused without publishing a
checkpoint. Existing native bounds also apply. Split or intentionally select a
smaller update when these bounds are exceeded; do not silently truncate sources.

After actual rereading, create a separate new native checkpoint through the
existing `screening_decisions` workflow. This update command deliberately does
not author replacement judgments or infer a complete review workflow.
