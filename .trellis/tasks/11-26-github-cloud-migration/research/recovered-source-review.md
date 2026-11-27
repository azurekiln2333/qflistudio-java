# Recovered authored-source review — 2026-11-27

Active task: `.trellis/tasks/11-26-github-cloud-migration`.
Assigned recovery peer: Herdr `w5W:p5`. Coordinator: `w5W:p1`.
Status: completed candidate batch, frozen again after the coordinator-authorized
README/review amendment and separate exact-path `.gitattributes` addition. The
coordinator accepted p4's inert-archive publication recommendation with all
limits. Hosted checks and publication remain pending. This is not current cloud
acceptance, security clearance or cleanup approval.

## Authority and change boundary

The user approved implementation and lifted the publication pause. This peer
owns only `research/recovered-source/` and this report in the parent task.
Only the coordinator stages, commits, requests the push gate or updates the
clone. Other writers' files remain untouched.

The preservation gap was that private backup receipts did not make ignored
authored source available in a fresh clone. Recovery now preserves reviewed
safe snapshots under the inert `recovered-source/` research tree. It does not
install old source into application/core targets, enable features, replay
helpers, resolve UI choices, or claim historical checks as current acceptance.
Original filenames and extensions remain. Original source and private
backup copies remain untouched.

The input is the exact authored-only CSV at
`D:/MyNewProjects/_migration-backup/qflistudio-java-20261127/authored-source-hold-manifest-20261127.csv`.
It contains 124 data rows. Read only those exact authored backup paths, not
original `build/`, raw capture roots, surrounding backups or WSL storage.
No recursive build/raw traversal is authorized.

## Loaded context and supersession

Read parent `prd.md`, `design.md`, `implement.md`, `implement.jsonl`,
`check.jsonl`, the referenced cloud/native/audit guidance, task-tree rules,
existing preservation/publication receipts and authoritative core report:

`D:/MyNewProjects/qfli_studio_core/.trellis/tasks/11-26-github-cloud-workspace-migration/research/java-core-work-review.md`.

The core ledger classifies 21 Dart variants as 15 covered candidates, one
duplicate and five unresolved holds. Preserve every variant. Covered behavior
is not whole-file byte equivalence or an executed test result.

The ruling in `D:/MyNewProjects/_orchestra/decisions/core-last.md` accepts
`476a30acee21dc486ee2849dd8064a7be665e4d5` as the migration core pin. This
supersedes older receipt/audit wording that made a final core revision a
migration blocker. The final core-reference bump is follow-up, not a blocker.
It does not clear the five source/intent holds or any cloud/clone gate.

## Recovery method

- Review exact authored backup text before copying.
- Preserve safe source as verbatim inert snapshots where possible.
- Record privacy-only derivatives separately from verbatim copies.
- Keep private deployment/coordination bodies outside Git.
- Give all 124 receipt paths an explicit disposition and destination or hold.
- Preserve provenance and unresolved decisions without activating old code.
- Reject overwrite and reparse-point traversal during bounded copying.
- Inspect copy receipts using path/length metadata only.

No local builds, tests, analyzers, formatters, syntax/content checks,
dependency operations, artifact downloads, WSL/device startup, Git writes or
target/core writes ran. Source search and manual text review are not a
cloud security or validation pass. Final exact-tree checks remain on GitHub.
The session task pointer was absent on the read-only `task.py current` query.
The assigned parent was already `in_progress` and implementation-authorized.
This peer created no task and changed no task pointer or status.

## Completed finite candidate batch

Batch freeze: **2026-11-27T10:01:37.9483977Z** for payload/ledger creation.
The coordinator subsequently authorized a finite amendment to
`recovered-source/README.md` and this report, plus a separate exact-path
`.gitattributes` addition for the 87 verbatim snapshots. The recovery documents
and attribute change are frozen at handoff. No payload, receipt, provenance,
disposition or candidate-list path was changed. The 116-path / 108-payload /
124-disposition batch remains the same finite set. No payload addition is
planned. Notify the reviewer and coordinator before any further frozen-path
change.

The complete inventory is
`recovered-source/candidate-paths.txt`: **116 exact repository paths**.
It includes **108 payload snapshots**, seven supporting files within the tree,
and this report. It is a candidate list, not a bulk-stage or publish command.
The supporting files are:

- `recovered-source/README.md`
- `recovered-source/provenance.md`
- `recovered-source/verbatim-copy-receipts.csv`
- `recovered-source/privacy-derivative-receipts.csv`
- `recovered-source/curated-note-receipts.csv`
- `recovered-source/disposition.csv`
- `recovered-source/candidate-paths.txt`

`disposition.csv` accounts for **all 124 input rows**, with no unclassified row:

| Disposition | Input paths | Clone candidate payloads |
| --- | ---: | ---: |
| `verbatim-inert` | 87 | 87 |
| `privacy-derivative-inert` | 21 | 21 |
| `private-original-curated` | 16 | 0 |
| **Total** | **124** | **108** |

The 108 payloads total **681,594 bytes** before any coordinator Git
line-ending treatment. They keep original basenames/extensions. Verbatim
snapshots intentionally keep historical CRLF/LF, mixed whitespace and EOF layout.
No original or verbatim copy was formatted for current source gates. The
coordinator owns any narrow historical-format exception on GitHub. New README,
provenance and review text each ends with one LF and no extra blank EOF line.
Relative imports/old host layouts are not repaired and no active consumer is
added. There is no recovered `build/` directory or raw capture root.

| Authored input category | Input paths | Payloads | Private original with curated intent |
| --- | ---: | ---: | ---: |
| Core Dart variants | 21 | 21 | 0 |
| Core integration helpers | 3 | 3 | 0 |
| Core authored provenance | 32 | 16 | 16 |
| Core fragment | 1 | 1 | 0 |
| Direct authored files | 5 | 5 | 0 |
| Host source/helpers | 12 | 12 | 0 |
| Termux source patches | 42 | 42 | 0 |
| Spring probe source | 4 | 4 | 0 |
| Authored capture exceptions | 4 | 4 | 0 |
| **Total** | **124** | **108** | **16** |

## Privacy dispositions and provenance

All 21 Dart variants are verbatim inert snapshots. The authoritative core
ledger is carried forward in `provenance.md` and each Dart row in
`disposition.csv`: **15 covered candidates, one duplicate, five holds**.
Covered does not mean byte-identical, newly tested or safe to replay. The five
unresolved original paths are exactly:

1. `build/core-work/animation/lib/editor/retained_editor_host.dart`
2. `build/core-work/content/lib/pages/local_content_pages.dart`
3. `build/core-work/content/test/home_content_repository_test.dart`
4. `build/core-work/filters/lib/pages/home_page.dart`
5. `build/core-work/restore-layout/lib/editor/retained_editor_host.dart`

Twenty-one derivatives comprise three core Python integration helpers, four
core provenance notes, eight host helpers, one Spring launch helper, three
power helpers and two curated historical acceptance notes. The first 16 have
only workstation/SDK roots replaced by non-runnable placeholders. The three
power helpers remove the private device default and add non-execution notices.
The two acceptance notes preserve authored intent, attributed historical
counts and runtime limits while omitting host/emulator/output inventories.
No original private bytes were overwritten or published to justify a receipt.

The pre-anchor overwrite ordering applies specifically to
`recovered-source/core-work/apply_editor.py`: its copy loop is at lines 6–9,
before its first and second anchor assertions at lines 32 and 35. This corrects
the README's earlier generalization to all three Python integration helpers.
No such ordering is asserted for the other two helpers. All three remain inert,
non-executable provenance. No helper payload was changed or replayed.

Sixteen withheld originals are individually listed in `disposition.csv` and
`provenance.md`. They contain expired worker/ready authority, private deployment
identities or device scheduling. Their safe durable design/acceptance intent is
curated in provenance. Original exact bytes stay private. This is an explicit
per-path disposition, not permission to discard them or an unexplained omission.

The 42 upstream Termux patch texts retain public author/mail/issue attribution.
The current source lock cites Termux revision
`d0f94da1e578a0c9550a84d408bc8ed0003882ec`. Recovery does not claim those held
bytes were freshly checked against that lock or clear licensing obligations.
Generic loopback/device-temp paths in authored code are not copied raw evidence.
The invalid/unverified-page README explicitly rejects scenario pass claims.

## Copy receipts and inspection limits

The 87 verbatim copies used exact manifest backup paths, no-overwrite
`FileMode.CreateNew`, `FileShare.Read` source handles and source/target ancestor
reparse-point guards. Copy window:
**2026-11-27T09:55:15.7695520Z–09:55:16.4410994Z**. Their recorded payload
subtotal is **625,144 bytes**. Originals were neither moved nor changed.

Nineteen privacy derivatives used create-new UTF-8 files after the same exact
source-bound and reparse-point checks, with reviewed targeted replacements.
Window: **2026-11-27T09:58:01.3021728Z–09:58:01.4149954Z**. Their payload
subtotal is **52,620 bytes**. The two newly authored curated acceptance notes
and their separate receipts account for the remaining **3,830 bytes**.

The three receipts preserve original relative path, original/backup/recovered
byte lengths, original source time, recovery time and transformation. They
omit absolute private input filenames from the public ledger except the
already documented backup-root/manifest identity in this report. Path/length
inspection is not a hash match, byte-for-byte verification or cloud pass.
No raw payload, binary, screenshot, installer or generated run output was copied.

Only the exact authored backup paths were read. Original `build/`, `build/wsl`,
raw roots, Git objects/index/refs and target/core source were not written or
traversed. The only recursive file listing was within the newly owned inert
`recovered-source/` output tree. Another agent's files were not edited.

## p4 publication review and disclosed policy deviation

Herdr `w5W:p4` sent its final read-only review to `w5W:p1`, bound only to the
frozen **116-path / 108-payload / 124-disposition** batch. The coordinator
accepted the inert-archive publication recommendation with all stated limits.
This amendment records that result. It does not extend the reviewed scope.

The reviewer found no confirmed privacy, credential, device-identifier or
raw-binary publication blocker in the reviewed text. The recommendation is
inert-archive publication consideration only, contingent on hosted exact-tree
checks. It is **not a security, hash, license or runtime pass**. It does not
establish signing, device behavior, byte equivalence or cleanup clearance.
The five feature-reuse holds remain distinct from the accepted migration pin.

The reviewer disclosed erroneous local read-only inventory, regex and EOF
probes as a policy deviation. Those probes stopped. Invalid probe results,
including the invalid EOF output, are withdrawn entirely and are not relied
on here. They support no acceptance claim or reliable authored-document EOF
finding. Hosted whitespace checks remain required, with only reviewed narrow
exceptions for intentionally preserved historical formatting. This disclosure
does not authorize repeating local probes.

The reviewer reported no edits, recovered-code execution, or access to
original/private/raw/build roots. This two-document amendment performs no
local execution or validation and does not change any payload or inventory.

## Handoff and remaining gaps

The coordinator alone owns staging/commits, publication and the shared push
gate. Herdr `w5W:p2` owns cloud recovery validation. The README and this report
are frozen again at handoff. Payloads and the 116-path candidate list remain
unchanged. Do not use partial inventories or withdrawn probe output.

Remaining gates are explicit:

- Exact-tree GitHub-hosted security/content, whitespace and applicable syntax
  checks. The p4 review is recorded, not a substitute for these gates. No new
  cloud result is claimed by this recovery peer.
- Core-owner intent/equivalence decisions for the five holds before feature reuse.
  The accepted migration pin is already available. Final core bump is follow-up.
- The 16 withheld original bodies and all private/generated/raw surroundings
  remain held. Their exclusion is not clearance for deletion or history removal.
- Git publication and fresh-clone availability remain pending coordinator commit,
  shared push approval and source/GitHub/destination parity/handoff evidence.
- No runtime, visual, device, signing, upstream-patch equivalence or license
  acceptance follows from these snapshots or old success labels.

No authored receipt row lacks a disposition and no payload copy is still pending.
The broader migration and cleanup are not declared complete by this recovery.
