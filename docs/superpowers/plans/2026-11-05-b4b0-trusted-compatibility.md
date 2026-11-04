# B4B0 collector boundaries and finite artifact compatibility

This batch precedes context/evaluator/metrics/annotation work. All new regression data are generated synthetic software fixtures; no corpus predictions or human reference are used.

External collector arguments share `batch_jobs._external_path` / `_collector_paths`. Raw absolute spelling is checked for endpoint/ancestor symlinks before lexical normalization. Source/output containment is checked in both directions, using existing directory identities for case/leading-slash aliases, before locks or staging. No-replace publication remains mandatory. This is not an OS sandbox or a protection against adversarial concurrent filesystem changes.

Trusted legacy inventories come only from immutable source objects:

- A0 producer/runtime and distinct B3 outer collection: `a0d7eef1bbe65275a84d939028538c2927e133b3`.
- Final B4A008 runtime/prediction archive: `59aff8348e5d534a01ea388bd7fb2269c74e93a0`.
- Final008 evaluator SHA-256: `b0d1859a6d86a4b88b7af7f9247a3fc5831b4b83ef7b7cc03d738084eaadd16e`.

Each runtime owns the entire 41-member `.py/.md/.json` skill closure plus its exact 28-member Python tool/reader subset. Their Python subsets coincide but their instruction inventories differ. The B4A outer archive owns 29 Python members, including the evaluator; the B3 outer collection owns 28. Complete inventories and explicit producer/archive/policy/derivation tuples are required. Mixed individual members, caller receipts, fake versions, and user-provided hashes cannot confer code trust.

Current installed code is measured dynamically. Its non-Python instruction closure must equal the reviewed final008 `CURRENT_INSTRUCTION_PINS`; the portable flat trusted CLI measures its own Python and uses that same checked-in instruction inventory. Future instruction changes require a reviewed update of this constant. Nothing is sourced from supplied run instructions to establish current trust. No hash of the profile module is embedded within itself.

Admission occurs at B1 `_validated_state` and before outer validators launch a child. Fixed current trusted modules replay saved artifacts; saved modules remain hash-verified historical evidence and are never automatically imported to authenticate themselves. Producer claim/reuse still requires the exact producer runtime. An external `PredictionReceipt` remains mandatory and unchanged. Archived contract names, limitations, policy, pins and canonical derived views remain unchanged. Profiles disclose compatibility and current dependency evidence only in returned validation reports; they do not imply model regeneration equivalence.

B3 head generation is an exact nonnegative integer with an exact key set and SHA shape. Canonical JSON comparison preserves the integer/bool/float distinction. Pin byte counts retain their existing exact integer rule.

Regression evidence covers pre-mutation containment, raw/broken/ancestor/link-`..` spellings, legitimate outside aliases, both legacy producers, genuine old public freeze/receipt generation, true moves without original inputs, current and unchanged old isolated CLIs, current child import paths, repinned unknown/mixed code, disallowed known profile pairs, strict head/pins, and unused versus required external reader absence. The historical CLI is executed explicitly as a separate test, never selected automatically by the new validator. Temporary synthetic readers and checkout directories are fixture-owned and do not install anything.
