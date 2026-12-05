# Core capability producer: source-only handoff

Current receipt, 2026-12-04: accepted external Core implementation and producer
evidence is recorded in [core-accepted-receipt.md](core-accepted-receipt.md).
Java pin-wave authorization and integration remain open. The source review
and frozen responses below retain their original observation cutoffs.

Date: 2026-12-03. Task: `12-03-cross-app-toolchains`.

**SOURCE REVIEW ONLY. This note establishes no accepted Core dependency pin,
merged-green receipt, runtime readiness or release approval.** Main must receive
Core owner `w6A:p1`'s accepted S3/producer receipt before wiring or advancing a
pin. Java assets remain owned by main/p3. This handoff changes no source assets,
capability declarations, workflow or dependency.

## 1. Exact reviewed source

| Record | Identity |
| --- | --- |
| Reviewed Core candidate | `250f6326d0224f7a7b89a3002860571ff2d51d39` |
| Producer contribution | `03fc46d09481cb5003e9447cc251a56507ab5046`, `feat(interop): add shared capability resource producer` |
| Invocation documentation | `250f6326d0224f7a7b89a3002860571ff2d51d39`, `docs(interop): describe shared capability producer invocation` |
| Producer source | `tool/interop/canonicalize_capabilities.dart:1-228` |
| Invocation contract | `docs/interop-toolchains.md:55-79` |
| Production codec | `lib/interop/interop_capabilities.dart:78-200` |
| Producer Git blob at both revisions | `a9f3e0142a5f57e4af02c98962518e3eb7b9d5dd` |

The completed review read committed objects from
`E:/MyNewProjects/Temp/qflistudio-core-toolchains-20261203` using read-only
`git show <full-SHA>:<path>`. Producer bytes are identical at the contribution
and candidate revisions. Core path/line references below refer to the reviewed
candidate, not mutable worktree files. No additional source review or local
execution was performed to persist this note.

Core's own document labels these revisions as source receipts, not approved
consumer pins (`docs/interop-toolchains.md:3-16,268-279`). The existing Java
integration map and its older missing-producer observation retain their dated
cutoff. This note supplies the newly reviewed producer contract, not acceptance.

## 2. Hosted runtime and actual CLI

Run from the Core repository root in an already-prepared GitHub-hosted job.
Core declares Dart `^3.11.5`, Flutter SDK dependencies, `path` and `crypto`
(`pubspec.yaml:6-26`). The entry point imports the actual Core package codec and
`package:path/path.dart`; copying the script alone does not supply its package
context. Prepare the compatible SDK/dependencies only on the hosted runner.

Both generation and check mode require runner-provided values:

- `GITHUB_ACTIONS=true`
- `RUNNER_ENVIRONMENT=github-hosted`

The guard runs before argument parsing or filesystem access
(`canonicalize_capabilities.dart:45-54,115-127`). Do not invoke locally or set
these variables locally to bypass the guard. All builds, tests, formatters,
analyzers, installations and dependency resolution remain cloud-only.

The exact documented invocation is:

```sh
# GitHub-hosted runner only, working directory: exact Core checkout root.
dart run tool/interop/canonicalize_capabilities.dart \
  --input "$CAPABILITIES_INPUT" \
  --output "$CANONICAL_OUTPUT" \
  --digest-output "$DIGEST_OUTPUT"

# Exact byte check; never creates or repairs outputs.
dart run tool/interop/canonicalize_capabilities.dart \
  --input "$CAPABILITIES_INPUT" \
  --output "$CANONICAL_OUTPUT" \
  --digest-output "$DIGEST_OUTPUT" --check
```

All three path options are required. `--check` is optional and may occur in any
argument order. Unknown or duplicate options, missing/empty path arguments and
NUL in a path are errors (`canonicalize_capabilities.dart:70-109`). There is no
`--core-ref`, platform selector, runtime-manifest output, JSON envelope or stdin
input option. The checked-out Core revision supplies the implementation. Main
must bind that checkout to the accepted immutable SHA in future hosted wiring.
Use absolute Java input/output paths when invoking from the Core root.

## 3. Outputs and failure behavior

| Surface | Exact contract |
| --- | --- |
| `--input` | Existing regular file containing the original complete capability input bytes. The CLI reads bytes and passes them directly to the production codec. |
| `--output` | The codec's exact canonical UTF-8 capability bytes, with **no trailing LF**. |
| `--digest-output` | Exactly **64 lowercase hexadecimal ASCII bytes**, with **no trailing LF**. SHA-256 covers the canonical output bytes, not the raw input. |
| Generation success | Exit `0`; creates missing output parents and writes only missing/changed outputs. |
| `--check` success | Exit `0`; both existing output files match byte-for-byte. |
| Drift or error | Exit `1`; human-readable diagnostics on stderr, not a structured JSON error schema. |

`CapabilityOutputs` copies `ToolchainCapabilities.canonicalUtf8` and ASCII
encodes `ToolchainCapabilities.sha256`
(`canonicalize_capabilities.dart:7-19`). No stdout result document or separate
platform projection is emitted. The CLI entry point passes stderr as the
diagnostic sink and assigns the returned exit code (`:222-228`).

Before writing either output, the CLI validates every input/output leaf and
parent, validates the complete document and reads both existing outputs
(`:120-129,166-220`). It rejects symlinks, special files, non-directory parents,
aliased paths including existing hard links, and ancestor relationships among
the three paths. Input must exist. Outputs must be absent or regular files.

Check mode treats a missing file, changed whitespace, digest casing or a final
LF as drift. It reports `Capability output drift (...)` plus missing/modified
output diagnostics and never creates directories or repairs files
(`:21-35,130-143`). Exceptions produce `Capability generation failed: ...` and
exit `1` (`:155-158`). Outputs are written sequentially, not as a transactional
pair. The adapter must reject a nonzero invocation and must not consume a
partial or stale pair.

## 4. Core authority and returned schema

`canonicalizeCapabilities(List<int>)` delegates to
`ToolchainCapabilities.decode(source)`. Core owns strict parsing, complete
schema validation, cross-field rules, canonicalization and digest identity.
The producer has no second canonicalizer and does not infer product support
(`canonicalize_capabilities.dart:17-19`; `docs/interop-toolchains.md:37-57`).

The canonical file is the full capability document, not a Java manifest or a
new wrapper:

- Root fields are `schema`, `protocol`, `revision`, `language`, `languages` and
  `platforms`. The codec accepts schema `1` and protocol `qfli-toolchain/1`.
- `platforms` contains separate `android` and `ohos` profiles. Each contains
  `actions`, `commands`, `delivery`, `presentation` and `nestedPath`.
- Action descriptors require `action`, `languages`, `engine`, `mode`, `inputs`
  and `outputs`. Core owns optional-field and cross-field validation.
- Command entries contain `file` and `kind`; the reviewed command kind is
  `pie`. Core owns command-name and native-basename validation.

These observations identify fields for projection, not permission to duplicate
Core's token grammar, allowlists or canonical serializer in Java. Core enforces
the 16 KiB **canonical-output** ceiling, not a 16 KiB raw-input ceiling
(`interop_capabilities.dart:98-174`; `test/capability_generator_test.dart:209-225`).
Pass original input bytes to Core before any Python JSON decoding. That retains
duplicate-key and numeric-lexeme evidence for Core's strict parser. Do not
rewrite the authored input or normalize its Unicode/whitespace first.

After successful production, Java may decode the canonical output solely to
project `language`, `languages` and `platforms.android` into its existing
packaging manifest. This is data extraction, not independent capability
admission. The producer emits no typed-profile sidecar. In Dart the production
API also exposes `profile('android')`, `profile('ohos')` and `action(name)`
(`interop_capabilities.dart:186-225`; `docs/interop-toolchains.md:41-51`).

The reviewed Java input declares Android `compile`/`run`. Its OHOS profile
remains actions `[]`, commands `{}`, delivery `none` and nestedPath `false`.
Neither the producer nor the identity catalog authorizes adding support.

## 5. Adapter sequence after acceptance

This is a proposed handoff for main, not authorization to edit frozen assets.
Java paths/line ranges identify seams observed in the completed source review.
Peers may change those files independently.

1. Obtain owner `w6A:p1`'s accepted immutable merged S3/producer SHA, exact
   hosted run/job receipts, API contract and provenance. Verify the merged
   revision's required Core/consumer gates before main authorizes wiring or a
   pin advance. Do not substitute the reviewed candidate or a single green job.
2. In hosted CI, check out that accepted Core revision and prepare its compatible
   runtime/package context. Invoke the actual CLI on the untouched
   `toolchain/capabilities.json` bytes. Keep producer outputs outside the frozen
   packaged-asset allowlist unless main explicitly approves a layout change.
3. Replace `_load_capabilities`' Python parse/validate/re-encode authority with
   consumption of the producer's successful output pair. Carry raw canonical
   bytes, their digest and a decoded projection together. Confirm the digest
   matches those exact bytes; never fall back to Python generation on failure
   (`tools/ci_java_toolchain_assets.py:628-637,984-1043`).
4. Stage the producer's canonical bytes unchanged as
   `assets/qfli-toolchain/capabilities.json`. Use its digest for capability
   identity and reporting. Do not append LF, reserialize the capability file or
   conflate its digest with the separate Java manifest hash.
5. Remove independent capability admission from `validate_capabilities` and
   `build_manifest`. Project Android actions/commands and declared languages
   from the already Core-validated output. Preserve JDK/ELF/archive checks,
   two-ABI PIE inventory correlation, Java manifest/inventory serialization and
   package checks (`assets.py:217-331,903-925`).
6. Coordinate APK-inspector changes with its owner. Remove capability-specific
   Python schema/canonical revalidation. Compare prepared/embedded capability
   bytes with the captured Core output, compare digest identity, and retain
   manifest-projection and APK byte-integrity checks
   (`tools/ci_java_toolchain_apk.py:502-513,754-765`). Do not leave a second
   capability authority hidden in inspection.
7. Replace Python capability-grammar/canonicalizer coverage with hosted adapter
   checks for producer failures, missing/mismatched output pairs, exact staging,
   digest propagation and projection consistency. Core owns its schema/vector
   tests. Preserve unrelated native inventory and packaging regressions.

Keep original input bytes and produced canonical bytes distinct: the first is
unchanged evidence delivered to Core; the second is Core's authoritative
packaging representation and must be preserved byte-for-byte thereafter.

## 6. Receipt still required from Core owner

Request the accepted merged S3/producer revision and source-to-merge mapping,
whole-Core and consumer run/job IDs with conclusions at the exact revision,
genuine ArkTS result, exported API/producer contract, and receiver source /
manifest provenance. A source candidate or Node-only receipt cannot replace
that handoff. Source review establishes interfaces only. Platform execution,
cleanup, device, signing and release acceptance remain separate gates.

## 7. Frozen Core owner response

The Core owner response is frozen for this handoff:

- Accepted merged-green S3 / producer receipt: **NOT AVAILABLE**.
- Latest receiver source identifier supplied: `b8c1de9`.
- Documentation identifier supplied: `080ba8b`.
- Older identifier supplied: `46ae733`; its format and ArkTS checks failed.

These are the short identifiers supplied by the owner. This note does not
expand or independently verify them. No accepted merged SHA, green producer
receipt, run/API/provenance bundle or permission to advance a Core pin is
available. Keep `250f6326d0224f7a7b89a3002860571ff2d51d39` and
`03fc46d09481cb5003e9447cc251a56507ab5046` source-only. Do not wire Core/OHOS
or advance the Core pin. A future owner receipt must replace this pending gate
with an immutable merged-green source and exact hosted evidence.

## 8. Frozen Java implementation unit

The approved disjoint unit is limited to these files:

- `tools/ci_java_toolchain_assets.py`
- `tools/ci_java_toolchain_assets_tests.py`

The unit follows Next amendment 4 contract commit
`bd9a9e5fd29ed2fbdaef3309efb719ea43fcbfcd` and design object
`9ea3fe76c25afe3e007d338c06b15d4dd84892fc`. It broadens only the developmental
Python `engine` validator to require a full match of decoded plain ASCII characters U+0021 through U+007E, with length 1..64, and adds meaningful A45 engine vectors. It does not invent a shared producer, change Core pinning, canonical
bytes, schema, paths or type-token rules. The Python capability code remains
developmental until a green Core producer replaces it.

Archive IDs remain generated as fixed `jdk-{abi}` values and the exact package
inventory remains unchanged. No production Core/OHOS wiring is included.
