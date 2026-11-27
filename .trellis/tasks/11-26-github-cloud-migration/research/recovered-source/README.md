# Inert recovered authored snapshots

These are historical source snapshots, not a package, application input,
feature branch, runnable tool collection or current acceptance evidence.
**Do not run, import, apply, compile, install or replay these files.**
The parent task's `AGENTS.md` and cloud-only policy govern this tree.

Recovery owner: Herdr `w5W:p5`. Coordinator: `w5W:p1`.
Date: 2026-11-27. The user authorized this bounded preservation work.

## Scope

The input receipt contains exactly 124 authored/helper backups. It is
`authored-source-hold-manifest-20261127.csv` at the external private migration
backup named in [the review](../recovered-source-review.md). This recovery
uses only the receipt's exact authored backup paths. It does not traverse
original build/raw directories or recover surrounding generated data.
Original source and private backup copies remain unchanged.

`disposition.csv` is the complete 124-row ledger. `candidate-paths.txt` lists
the finite repository candidate set, including the review outside this tree.
`provenance.md` records core dispositions and curated intent from withheld
private/expired coordination material. Those records do not certify CI.

## Path mapping

Every published payload keeps its original basename and extension. Destinations
are relative to this directory:

| Receipt source prefix | Recovery prefix |
| --- | --- |
| `build/core-work/` | `core-work/` |
| `build/host-tools/` | `host-tools/` |
| `build/termux-openjdk17-patches/` | `termux-openjdk17-patches/` |
| `build/spring_boot_probe/` | `spring_boot_probe/` |
| Other exact authored files directly under `build/` | `direct/` |
| `tools/power-report/captures/scratch/` | `power-report/scratch/` |
| `tools/power-report/captures/invalid-unverified/` | `power-report/invalid-unverified/` |

There is deliberately no recovered `build/` directory or raw capture tree.
Do not force-add ignored originals. A source-looking extension does not make
surrounding logs, screenshots, runtime reports or credentials publishable.

## Preservation and privacy contract

- `verbatim-inert` means a reviewed backup was copied without source edits.
  Path/byte-length receipts are not cryptographic equivalence proof.
  Original CRLF/LF, mixed layout, whitespace and EOF formatting are intentional
  historical bytes. Do not format or normalize verbatim snapshots. Apply any
  reviewed source-gate exception only to exact historical snapshot paths.
- `privacy-derivative-inert` means historical workstation paths or device
  defaults were removed before the new snapshot was written. Two old acceptance
  notes are curated historical summaries. The ledger names each transformation.
  Original exact bytes remain only in the unchanged source/private backup.
- `private-original-curated` means no original payload was copied into Git's
  candidate tree. Its durable authored intent is summarized in `provenance.md`.
  Private deployment bodies and expired worker prompts/ready notices stay out.
- Public upstream patch author attribution, commit IDs and issue URLs remain.
  They are source provenance, not private credentials. They do not prove that
  the held bytes match upstream locks; that comparison belongs on GitHub.

All 21 core Dart variants are retained, including the duplicate fixture and
five unresolved holds. They must not replace newer shared-core source.
`apply_editor.py` copies files in its loop at lines 6–9 before its anchor
assertions at lines 32 and 35. That ordering is not attributed to the other
two Python helpers. All three path-redacted integration helpers remain
**inert, non-executable provenance**. Do not run or replay any of them.
Native helpers still describe obsolete host layouts. Device helpers retain
historical sampling weaknesses and are not approved capture procedures.
The fragment is an authored comment, not a complete missing test suite.

## Publication review and finite re-freeze

Herdr `w5W:p4` reviewed the frozen 116-path / 108-payload / 124-disposition
batch. The coordinator accepted its inert-archive publication recommendation
with all limits. Reviewed text yielded no confirmed privacy, credential,
device-identifier or raw-binary publication blocker. Hosted exact-tree checks
remain required. This is not security, hash, license or runtime clearance.

The reviewer disclosed local read-only inventory/regex/EOF probes as a policy
deviation and stopped them. Invalid probe results are withdrawn and supply no
acceptance or EOF finding. See [the review](../recovered-source-review.md).

The coordinator reopened only this README and that review for this finite
amendment. Payloads, receipts, dispositions and the 116-path list are unchanged.
Both documents are frozen again at handoff. Herdr `w5W:p2` owns cloud recovery
validation. No recovered-code execution or local validation is authorized.

## Follow-up boundaries

The accepted migration core pin is
`476a30acee21dc486ee2849dd8064a7be665e4d5`. A bump after final core publication
is follow-up, not a migration blocker. It does not resolve the five UI/source
holds. Core-owner decisions and any newly approved implementation belong in
separate active source, with normal review and GitHub-hosted checks.

No recovered file is wired into source, dependencies, native recipes, workflows
or tests by this work. Relative imports are intentionally not repaired. Historical
local/WSL/SDK/device instructions inside snapshots do not grant permission to run
anything. Future reuse requires separate review and adaptation on GitHub-hosted
runners. Do not infer device behavior or current test success from old reports.

## Git text-conversion scope

Root `.gitattributes` adds `-text` only for the 87 paths in
`verbatim-copy-receipts.csv`. These exact-path rules preserve the recovered
snapshots' committed bytes against Git text conversion. The path/length receipts
do not establish equality with source or backup bytes. No wildcard covers other
files. This root-file change is outside the frozen 116-path candidate list and
does not alter that list or any recovery payload.

The other 21 derivatives use ordinary Git text conversion. Their receipts
describe pre-Git copy sizes. Hosted checks record committed representation
sizes and digests separately without claiming equality with those receipts.
