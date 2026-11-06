# S2a registry and non-destructive duplicate hints

Current checkpoint2026-11-06: source020 frozen, both176-test modes, current rootCLI6, final SPEC001 and different fresh QUALITY001 passed. Root accepts this engineering scope; actual localcommit/FF/current-R smoke require the named final root receipt. Current implementation/evidence is summarized in ../../validation/2026-11-06-screening-registry.md. Earlier GO/HOLD/G0 statements below preserve chronological plan decisions, not a new stop or missing current implementation. Full S2b/c,Q0-Q2,B/C,D/F remains active; H external pending.

## Original promoted implementation plan candidate001

Actual accepted/integrated S1b PARENT=ba0d26ce39658bff898653002dfef7ab397487fe. G0 readiness PASS; first handwritten-RED GO is a separate root receipt, not this plan. Root final S1b local receipt and current-R smoke both PASS.
This narrows s2-plan-draft004/review002 to the next reviewable batch. Later
S2b decisions/counts, S2c source-verified B1/delivery, Q/B/C/D/F remain active;
H remains external pending. No code GO until actual parent, complete G0 and
independent G0/contract readiness review. Original drafts/reviews stay immutable.

## Scope and ownership

Owner creates ONLY skills/ecology-literature-search/scripts/screening_contract.py,
screening_registry.py, and tests/test_screening_registry.py. Root owns four
existing README/GOAL/development-log/general-plan files and two new S2a plan and
validation files. Expected parent464 -> future469 source, existing4/new5 =9
authorized paths; measure at G0. All accepted code/tests/fixtures/instructions,
runtime/creator/evaluator, builder and package resources stay byte exact. No
aliases, new screening decisions, report identities, B1 bridge or queue here.
The experimental registry CLI is repository-only until S2c delivery promotion;
the existing search SKILL keeps its current boundary and is not relabelled.

## Contract to freeze in first RED

Proposed public build_registry(input_definition,out,*,expected_parent_sha256=None)
and validate(directory,expected_sha256=None). CLI build --input FILE --out NEWDIR
[--expected-parent-sha256 SHA]; validate DIR [--expected-sha256 SHA]. Final names
and exact closed keys/types/enums are frozen by handwritten RED before production.

Input screening-registry-input/1: schema_version, captures, parent. captures is
an explicit nonempty list, maximum64, each {adapter,directory,receipt_sha256,
source_namespace}; adapter exactly csv/ris/epmc, path user-supplied, external SHA
required. source_namespace is null or an explicit bounded nonblank string;
CSV/RIS null disables literal-ID grouping, never infer namespace from filename,
provider, query, DOI or title. Retain the field in capture and provider-identity
projections. EPMC literal identity uses declared provider/database + raw.source/id,
with namespace retained separately. Field comparisons are exact documented recipe
comparisons, not unrequested Unicode normalization or presumed cross-provider ID.

parent is null or {receipt_sha256,reason}. Nonnull requires the same expected
external parent anchor; null rejects an expected-parent argument. Parent receipt
is a provenance declaration, not a mutable current-head pointer. A fresh registry
is a complete explicitly selected snapshot, not an implicit append/merge. No
copied ancestry/authority directory in S2a: parent replay is external_not_checked,
explicit in validation/output. Do not claim offline parent/branch authentication,
adjudication or auto choose competing heads. Preserve each earlier whole package;
selecting a parent means explicitly supplying its external receipt. This resolves
review002 A without accepting arbitrary extra files or silently dropping history.

Output EXACT registry.json, candidates.json, receipt.json and captures/NNNN/
containing each complete accepted original capture closure, indexed by sorted
receipt SHA. No saved code loaded, execution only current trusted adapters.
Receipt schema proposed screening-registry-receipt/1 pins recipe, registry,
candidates, all copied regular payloads, parent declaration and limitations.
Keep path/SHA/bytes and an externally returned receipt SHA. Decide receipt
inventory/self-exclusion consistently at RED. Canonical derived bytes required;
original capture/protocol/raw bytes never reformatted or repinned.

Adapter table (all public validate(directory,expected_sha256=None)):
csv search_records -> capture/occurrence_count; capture.json; search-records/1;
title=occ.raw.title, DOI=occ.doi.normalized; literal raw.record_id only namespace.
ris ris_import -> capture/occurrence_count; capture.json; search-ris-records/1;
title=occ.derived.title.value, DOI=occ.derived.doi.value; retain original entry
indexes/issues/segments and repeated singleton ambiguity.
epmc epmc_search -> search_run/status/normalized_occurrence_count; search-run.json;
epmc-records/1; title raw.title iff string else null+issue, DOI doi.normalized.
Raw/unconsumed/anomalous records and transport counts remain original declarations;
never reinterpret rejected raw records as normalized occurrences.

Read bounded strict JSON, lstat/closed finite regular closure before copying or
blocking reads; reject symlink/FIFO/device/unexpected trees. Public adapter
validation binds external receipt. Consume only the same pinned bytes, recheck
inputs before/after copies/derivation and validate copied closure with current
adapter; charge repeated validation and copy work. No TOCTOU immunity claim beyond
these observed identity checks. Direct CLI uses current sibling scripts; reject
already-loaded project modules from wrong origin. No cwd/PYTHONPATH/input-code
fallback for adapter selection; wrong-origin canaries are tested. No later S2c
package resolver or extraction imports are needed here.

Occurrence identity = {capture_sha256,occurrence_id}; reject repeated capture
receipt registrations, retain different receipts sharing raw occurrence IDs.
registry keeps adapter, receipt/protocol/query/provider/database/namespace/raw
identity/original counts/copied pins, plus occurrences' explicit refs/source
locators/title and DOI views/provider identity/original record. Preserve original
data, unknowns and issues; no eligibility, scientific correction or removals.

Raw identity is distinct from capture/imported_at: CSV/RIS recipe + raw export
SHA/bytes; EPMC europe-pmc-core/1 ordered attempts(sequence,body pin SHA/bytes,
body_complete,truncated,transport_error). Hash exact canonical recipe values;
retain all original attempts/times in copied captures. Same retained set is a
hint; only all-complete/nontruncated bodies get same_whole_input. No claimed query,
paper/study equivalence or completeness from shared bytes. Recipe/namespace exact
field shapes fixed at RED resolves review002 B.

Candidate groups use separate sorted rule/key/member/evidence lists: whole input,
scoped literal ID, nonnull accepted DOI key, exact title, title-key/1 (ASCII
whitespace collapse+A-Z lower). Empty keys ignored. Indexed groups use linear
member lists, no all-pairs/fuzzy matching, automatic merge/deletion or transitive
identity: A-DOI-B-title-C remains overlapping hints. Contradictions/unknowns visible.

## Bounds, publication and verification

Before code freeze exact caps:64 captures/100000 normalized occurrences, JSON
depth32/short4096UTF8 bytes/long1MiB/derived output256MiB/copied+repeated-read work
1GiB. Lower accepted adapter caps prevail. Charge input JSON/closure/files/records/
group edges/serializer allocation/work before exceeding; no truncated success or
prefix-as-whole SHA. No ancestry copying here. Limit raises closed diagnostic,
no successful receipt, original and preexisting output unchanged.

Derive/size-check before exclusive new-output ownership where possible; inject
caught partial failure at EACH actual payload/receipt/copy write, short write,
reservation race and cleanup failure. Cleanup only new owned root, never old
capture/parent/sentinel. Retain residual failure path/reason and no success.
No crash/power-loss/fsync/recovery claim. Single writer, explicit parent argument,
no lock TTL takeover; no scheduler/automatic source access.

G0: root binds actual S1b commit/integration/smoke, complete source/inert Git blobs,
all current authority/runtime/creator/evaluator/instruction inventories and exact
74-file parent bundle. Prior immutable receipts may be cited with verified hashes
rather than executed or rewritten. Capture selected current positive/negative
CSV/RIS/EPMC and historical local/B1/evaluator replay before any W mutation;
complete protected inventory (expected460) covers every old byte except root4.
Independent G0 checks parent/pins/contract/moves/source scope, then root GO.

G1 RED: handwritten8-occurrence CSV/RIS/EPMC fixtures with independently expected
refs/counts/groups; repeated receipt rejects, distinct receipt same rawID survives;
namespace null/different scope, repeated RIS title/DOI ambiguity, raw-byte match,
DOI/title contradiction and A-B-C overlap. EPMC anomalous/unconsumed preserved,
sealed failure/unsealed behavior explicit. Do not generate expected values by
calling the new projection logic.

G2 GREEN: forged repinned source/protocol/records/count/locator/normalization,
wrong anchor/type/schema/duplicate JSON, missing/extra/symlink/FIFO/device, input
change during validation/copy, wrong-origin module, budgets and each IO fault.
Compare parent/source/sentinel bytes, exact closed membership, deterministic
derived bytes on fresh-directory rerun, no arbitrary fake clock.

G3 root actual repository-only CLI build/anchored validation, genuine whole
capture/registry move outside both checkouts with original/former paths/network
denied and unrelated cwd/-B -S. Preserve real source vs synthetic wrappers and
unknown counts. Current accepted full bundle remains74 bytes-identical whole
files; new registry deliberately excluded until S2c. No saved artifact software.
AI raw/source check sealed before assisted comparison where an interpretation
is evaluated, never human gold/accuracy or full C behavior/1000-task evidence.

G4 acceptance: frozen new registry suite normal/-S plus unchanged CSV24/RIS25/
EPMC39/router12/bundle10 targeted regressions; exact protected460 source check
and current historical positive/negative routes. This pure additive source batch
does not modify/import extraction/B1/evaluator, so do not repeat919 broad tests
without a failure/new concern. Broad normal/-S matrix is required again at S2c
integration or any earlier changed seam. This is the explicit narrow testing
change from draft004's EACH-full default, preserving meaningful checks while
avoiding repeated unchanged-runtime work. Independent SPEC then fresh QUALITY,
root docs/local commit/guarded FF/current-R smoke. Each later S2b/c needs its own
accepted parent/G0/GO; continuous goal stays active and H external pending.

No push/release/global installation/config/accounts/network change or original
data/first-failure deletion. Root GO is internal execution coordination within
the user's standing authorization, not another user permission request.


## Actual-parent promotion appendix

Current source464/protected460/parent whole bundle74(payload73), complete
literal authority1284rows/180pairs/10creators/13extraction instructions and37
evaluator definitions are captured under s2a-implementation-001/prechange-001.
Separate accepted-search inventory16 resources/6module AST/API signatures is
parent-search-api-resources-v001.json. These are data captures, not module imports.
Selected positive/negative actual replay and independent G0 remain required.
Source/test owner will receive root GO only after independent readiness PASS.

Exact existing ROOT4: README.md, GOAL.md, docs/development-log.md,
docs/superpowers/plans/2026-11-05-research-scale.md.
Exact new ROOT2: docs/superpowers/plans/2026-11-06-screening-registry.md,
docs/validation/2026-11-06-screening-registry.md.
Exact new owner3: skills/ecology-literature-search/scripts/screening_contract.py,
skills/ecology-literature-search/scripts/screening_registry.py,
tests/test_screening_registry.py.
No other W path is authorized. Builder/tests/instructions/examples/old adapters
remain protected. ROOT may promote only after complete prechange capture; owner
cannot treat future schemas/proposed functions as implemented before RED.


G0 first-RED clarification: RIS literal source-ID view is occ.derived.source_id.value, with entry_indexes/original ID entries retained. Repeated/empty singleton IDs remain null/ambiguous, never pick a nonblank/first ID. CSV uses raw.record_id; EPMC uses raw.source/raw.id only where both are literal strings, otherwise retain unknown/issue rather than coercing types. These hints never establish report/study identity.


## Root G1 design-revision directive001 (production still NOT authorized)

Independent contract review001 HOLD (9770B/SHA7ad82748c1d568ba43dd568a00f9bbc713fc3d10371158dca0854b0bc3e5859e) found four concrete gaps in proposed v002; first/refined REDs and contracts remain immutable. Revise test/contract only before any production. Root chooses a private fresh-interpreter validation design, not mutations of accepted parent-process modules. Internal validator processes are bounded technical helpers, not AI/Q job dispatch.

New modules may propose a finite internal process call to the exact current interpreter/current verified sibling sources. Parent search/stdlib/module bindings and shared sys.modules remain unchanged throughout, including success/failure/reentrant/overlap cases. Standard canonical imports and guards may occur only in a fresh private child; never artifact-provided code or unreviewed history/profile/runtime aliases. Freeze exact child entrypoint, bounded control/reply/diagnostic sizes, remaining-budget transfer/accounting, process count/deadline, origin/closed-path/network restrictions and failure/reap behavior in numbered contract before root production GO. No public CLI expansion or additional file/old-source seam is authorized by this directive.

Generic JSON resource preflight must count containers/scalars/keys and incrementally decoded UTF8 value/key bytes BEFORE decoder allocation; enforce at least LONG values/SHORT keys and node/depth/numeric bounds before json.loads. Keep typed/schema-path short checks too. Distinguish new closed shapes from arbitrary preserved original EPMC raw subtrees; resource-only wire scanning must preserve opaque/invalid/non-JSON failure/anomaly classification under current public replay, not silently reject or normalize original bodies for semantic reasons.

Close ALL accepted-helper cost accounting before each affected operation: data reads alone are insufficient. Numbered design may use source-audited conservative prepayment for bounded materialization/helper work and/or private-child instrumentation for actual hashing/serialization/scans. Cover CSV json_bytes comparisons, RIS expected-record bounded_json, EPMC json_bytes/_json_digest/_entry_bytes and helper materialization, not a post-call charge. State upper-bound vs observed reservation precisely; mixed work units are not wall-time/peak-memory/CPU-complexity proof. No huge allocations in budget tests.

Bound private accepted-validator inventory traversal too: old CSV/EPMC os.walk executes before reader guards. Freeze a closed lazy entry seam/private snapshot policy that rejects first unexpected entry/cap overflow before storing/descent, with mutation-before-inventory tests. Do not patch public/shared os.walk or solve by changing protected source. Keep originals/parent/ROOT9 ownership and ordinary external-receipt semantics unchanged.

Owner revises only the new test and E/g1-contract-001 numbered proposals/RED evidence; production2 remain absent until revised independent review and root G1 GO. No need whole919 reruns or old code changes for a design-only correction. Test counts are not promises: current refined RED14=3fixturepass/1absencefail/10dependent skip per mode, first11 preserved. Actual remaining tests and final counts will be measured.


## Root G1 design-revision directive002 - separate data bytes and work units

Production remains HOLD; owner may revise only the NEW test and numbered external
contract/RED/pins. Independent review002 (11571B/SHA2132f1aa95bf0a5337a44f03a7da22e565f86fa98a286205478a6c2519c37530) closes the earlier four structural designs but finds inherited query_id text omitted from V/D. Define Q=exact scanned inherited query_id UTF8 bytes, add it to V and corresponding pre-entry text reservations for CSV/RIS/EPMC, retaining original long metadata. Do not introduce an unnecessary identifier restriction or call an underestimate a proven upper bound. Add the tiny opaque-failure/long-Q numerical witness to tests. Existing serializers failing closed is not proof the stated D envelope was true.

A separate source-independent arithmetic check proves old default admission is
inadequate for this user's common scale: CSV1000 rows imply U>=64064,
V>=4100096,D>=41000960,P>=82001920 and one G>=738017280; build needs two,
>=1476034560>old1073741824 even with ZERO raw/meta/BOOT/control cost. Verified
in admission-headroom-supplement.json. This is ordinary1000 metadata, not a
capacity maximum or a completed Q1000 extraction queue.

Root explicitly promotes v004 policy separation BEFORE production:
DATA_IO_MAX_BYTES=1073741824 requested data-I/O bytes per public call;
WORK_MAX_UNITS=68719476736 conservative mixed work units per public call.
Replace the misleading unreleased WORK_MAX_BYTES name; no alias/automatic unit
conversion or borrowing/refund. Work units do NOT mean64GiB RAM/disk/actual CPU.
Data I/O counts requested capacities including overflow sentinels and proposed
writes for input definitions, original/copied/derived payloads, the eight pinned
current module-source reads, and BOTH endpoints of private control/reply pipes.
Interpreter/stdlib startup reads are outside this artifact/control I/O scope,
covered only by the finite launch/time/source caps and declared BOOT work fee;
this is not a whole-process disk/memory accounting claim. Every such I/O operation
also consumes work units; scans/hashes/objects/codec/loop reservations consume
work units only. Other caps remain:64captures/100000occurrences/1Mnodes/depth32/
SHORT4096/LONG1MiB/output256MiB/source-file/process/deadline limits.

Parent prepays separate deterministic child I/O and work grants before Popen,
counts own endpoints separately, never refunds either grant after any launch/
replay/timeout failure. Child enforces BOTH balances before each operation and
replies with exact noninterchangeable accounting; reported unused credit never
buys parent work. Freeze all revised units/fields/formulas, module/control/reply
scope and no-double-charge transfer in v004. Control serialization sizing must
not depend on an uncharged recursive grant calculation. Data grant derivation
may use the reviewed exact stable source-read formula plus finite pinned-module/
control/reply bounds; repeated/unexpected extra reads still fail before opening.

Require a meaningful default-cap admission check:1000 synthetic canonical CSV
records with about2KiB abstract per record, explicit synthetic origin and old
protocol permitting1000, expected1000 preserved occurrences and replay. At contract
stage show whole-path upper-bound arithmetic for BOTH ledgers; after GREEN run
actual public source+copy replay and build/validate using defaults. This is a
metadata admission sanity gate, not scientific accuracy, actual1000 papers or
Q1000-job capacity. Keep source/retention/hints semantics unchanged; do not solve
by truncating data, silently splitting snapshot identity or dropping source rows.

Near-exhaustion errors must either use an earmarked bounded reply allowance
reserved BEFORE replay or explicitly surface the already-defined bounded
missing/invalid-reply transport failure; no off-ledger error encoding or fake
observed counters. Bootstrap/OS-kill/reap failure may lack a canonical reply,
parent still fails closed with bounded diagnostics/no success/no refund. Keep
_RuntimeError replay-abort separate from legacy anomaly handling.

This preproduction policy correction aligns default admission with the actual
1000-record user target while retaining an independent1GiB data cap; it is not
an arbitrary threshold update to pass a failing test. The frozen old v001-v003
contracts/REDs and reviewer counterexamples remain immutable. Root RegistryError
identity addendum remains approved. Revised independent review/root G1 GO still
required before production2 exist; no old code/authority/CLI expansion.


## S2a root G1 implementation GO - 2026-11-06

Independent v004 delta review003 PASS11703B/SHAf4c89bac320f339b483aefe50d16441ad9bf62f8ae9019af47fd663d8691c482. Root read complete report and verified seal/probes, all66 handoff-v004 artifacts, current protected460/latestROOT6 and newtest63633B/SHAf423e1b8829cf669457011147e2173f03e46082dc4905390f96c966b74c82aba. Frozen v004 contractJSON38600B/SHA7d966e58ae9e02e2c22eb0c597ba664136c01f6335104c2dabd5d9cc9b0b475f andMD23996B/SHAbe46d994ebc49ded09dd8743e8a75b923a2266a696193bb2747b5a08f6df8b4a now authorized for implementation by exclusive source owner. PriorHOLDs and witnesses remain preserved. Approval is design readiness, not implemented correctness.

Current RED26 eachnormal/-S:5old-sourcefixturepasses,1explicitfeatureabsencefailure,20dependent skips/0errors. Actual1000syntheticmetadata oldCSVproducer+anchoredvalidation and whole-path dual-ledger arithmetic passed; NEW registry API/CLI/helper behavior has not run yet. Expected build upperIO142333744/work25308572384 andvalidateIO68277581/work19852950253 are planned upper reservations, not observations. Actual defaults/admission/fault/lifecycle/copy/inventory/cost/1000 tests remain mandatory before functional acceptance. DataIO1GiB andwork64Gi-units are nonexchangeable/no-refund; work is notRAM/CPU. Private fresh-current-code helpers must preserve parent bindings and old source bytes, withRuntimeAbort outsidelegacyanomaly catches. Root finalG1 GO receipt is root-go-G1-implementation-v001.json under s2a-implementation-001.

Owner only adds screening_contract.py/screening_registry.py and evolves its newtest; ROOT6 docs stay root-owned, old460/builder/examples/instructions/oldtests/source APIs untouched. First source-first oracle is sealed before implementation, root hash-only receipt/noanswerexposure; actual metadata output seal precedes later assisted source comparison. Targetednew+unchanged110 tests per mode, rootactual source/registry true moves, currenthistorical checks, final SPEC/freshQUALITY/localcommit/guardedFF remain. S2a-only experimentalrepository CLI, S2b/c,Q/B/C/D/F continue; Hexternalpending/no scientificaccuracy orQ1000jobclaim. No push/release/install/config/cleanup.


## S2a implementation checkpoint and ROOT6 epoch002 - 2026-11-06

The two additive modules exist; incremental actual first26 returned25pass/1old-API fixture expectation failure (corrected using old source/API, not new projection). First newAPI1000 synthetic metadata build/validation passed; separate6fix/8fault groups passed. Further closure/transport/default-envelope checks plus final new+unchanged110 normal/no-site remain. No functional acceptance or newS2a commit. Root current builder74whole exact and current historical6CLI (4positive/2negative,3guarded current children) passed with protected460 unchanged. Historical routes run protected OLD code independently of the new-file writer; complete460 will be checked again at finalfreeze, so no duplicate unchanged route run is required. Python guards are instrumentation, not OSsandbox. Source/registry real moves and independent newCLI1000 remain mandatory.

Source owner explicitly acknowledged ROOT6-only epoch update while private-closure-v009 live (no doc consumers/checks); root preserved all6 previous bytes/pins under s2a-implementation-001/root-doc-epoch-v002.before, corrected stale current README S0 no-skill/no-bundle wording contradicted by acceptedS1b, and synchronized current primary status. New epoch pins root-doc-epoch-v002.json supersede only ROOT6 pins from root-G1-GO, not owner3/source contract/protected460. No test restarted or runtime source changed by root. Future S2b external draft001 is static preparation only with UNKNOWN acceptedS2a parent; no S2b GO. Full S2a/b/c,Q0-Q2,B/C/D/F goal active; Hpending. No push/release/globalinstall/config/account/network changes or original/firstfailure deletion.


## S2a frozen020 engineering checks complete; final reviews pending - 2026-11-06

Actual parent ba0d26ce39658bff898653002dfef7ab397487fe; source3 frozen020, old460 bytes exact, exact9path scope/future469. Owner handoffv021 pins78 artifacts plus norm2, no live runtime; root independently verified both raw suites. Ordinary176/211.719s and-S176/210.803s each have0failures/errors/skips (66new+110old), separateTMPDIR/actualargv/PIDs/UTC/streams, no source edits. First171 no-opnegative remains with actual null->null byteequal proof; meaningful labelled correction passed. Independent interimSPEC malformed-key/deadlineP2s retained, REDv018/GREENv0198tests and original-witness replay020 confirm both concrete fixes, with source/opaque semantics and defaultcaps unchanged.

Revised current rootCLI6/39Python helpers passed:6captures38occurrences, two whole external moves/denied original+former inputs, deterministicrepeat and complete payload+receipt equality with original015. Independent synthetic1000CLI build55.139s/validate53.133s/zero groups; local concurrent timing, not1000PDF/Qjobs/scientific accuracy. Original source-firstAI witness and firstpre-exposureseal unchanged; separate assisted87checks/30selectedwirepositions reused through completebyteequality. Owner/tests received no oracleanswers. Earlier root builder74/historicalCLI6 remain valid with completeold460 reverified.

All actual root outcomes are pinned in root-G3-results-v002.json/root-G4-matrix-verification-v001.json and owner implementation-handoff-v021.json under work/research-scale-20261105/s2a-implementation-001. ROOT6 epoch003 archives previous6bytes and syncs README/currentGOAL/finalvalidation+plans/log without runtime changes. Current final modes match Git entries; baseline has no full prechangePOSIXmode/inode snapshot, so no universal modehistory claim. First failures/earlier reports remain intact. FinalSPEC and differentfreshQUALITY must finish before root localcommit/guardedFF/currentR2CLI; those outcomes are not claimed now. FullgoalS2b/c,Q/B/C/D/F active,Hpending; no push/release/install/config/originalcleanup.


## S2a root engineering acceptance after final independent reviews - 2026-11-06

Final SPEC001 PASS13986B/SHAfbb8ddcfb1dfccf8fd5aa2ad9ed6381690887916c4ef5eb5fb67b4b3c83ed509 by /root/s2a_final_spec; differentfreshQUALITY001 PASS15663B/SHA591bc6e96836f45b17e7112397f8a7a2e54c92e4623ca246e5d584ce911f33ce by /root/s2a_final_quality, no actionableP0/P1/P2. Root readbothcomplete and verified SPEC51E+17bindings/QUALITY47E+17bindings, source020/current8/ROOT6epoch003. QUALITY's fresh10inventedrecordprojectionprobe passed, no producthelpers/no source-oracleanswers. Firstinterim and bothP2failure/fix witnesses remain retained. Root manifest-inspection prefix/descriptive-decision errors are preserved separately as rooterrors, not product/report mismatches; allbindings latercheckedexact.

Both176normal/no-site runs and revisedcurrentCLI6/default1000/roottruewholemoves/determinism/sourceproof are complete as recorded above. Root finalepoch004 changes only current status/outcome references in sixrootdocuments, archives all6 priorreviewedbytes, and adds this acceptance record; source3/tests/operationalinstructions/examples remain exact, so no repeated runtime suite is warranted. Git/local integration is a separate actual action: root-final-local-record-v001.json under work/research-scale-20261105/s2a-implementation-001 plus its command/PID/terminal receipts establish actual commit/guardedFF/currentR2CLI outcomes. This paragraph written beforeGit does not invent those outcomes or a self-referential commit hash.

S2a closes ONLY its engineering scope (9paths,469source,460protected), experimentalrepositoryCLI untilS2c. Alloriginals/firstfailures/reports/worktrees/branches remain, no push/release/globalinstall/cleanup. FullgoalACTIVE: nextS2b actualaccepted-parentG0/reportassociation/screening/counts, thenS2c sourceverifiedB1/delivery;Q0-Q2 persistentboundedqueues/recovery/1000syntheticjobs+boundedrealhost,B/C progressiveentry/examples/behavior,D/F actualcandidate/export/finalaudit remain. H researcherapproval/labels/adjudication/experimentalindependence remain externalpending; no humanaccuracy or1000realPDF/Qjob claim.
