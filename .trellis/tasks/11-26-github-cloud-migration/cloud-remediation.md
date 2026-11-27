# Cloud remediation after source migration

Date: 2026-11-27. Coordinator: Herdr `w5W:p1`.

## Accepted migration checkpoint

The shared push gate accepted
`7c6cafd905e5f26acde3d37cdf576903e044ba16` at 19:26:05 +08:00.
Source, GitHub main and destination had tree
`8507da28df8d44f949f9deceba95410aab6b20f2`, 1,084 tracked entries and
714 Trellis entries. Both working trees were clean. Destination `w6P:p1`
independently acknowledged that commit and its GitHub-only origin. The
external `qflistudio-java.migrated.json` was written at 19:42 +08:00.
This checkpoint does not accept all cloud delivery gates. New commits require
another push gate, target fast-forward, parity check and destination ACK.

Core `476a30acee21dc486ee2849dd8064a7be665e4d5` remains the accepted
dependency. The final core bump is follow-up work under `core-last.md`.

## Observed cloud results at the checkpoint

| Workflow or job | Run / job | Observation |
| --- | --- | --- |
| Cloud checks | 45990448264 | Failed overall |
| Workflow and packaging contracts | 140476621849 | Passed, including inert recovery contracts |
| Flutter analysis | 140476622196 | Passed |
| Flutter tests | 140476622168 | Failed; source/environment classification remains explicit |
| Application packages | 45990448453 | Failed overall |
| Linux package | 140476835360 | Passed with package and intermediate artifacts |
| macOS package | 140476835060 | Passed with package and intermediate artifacts |
| iOS package | 140476835145 | Passed with package and intermediate artifacts |
| OHOS package | 140476835132 | Compiled unsigned HAP, then failed library comparison |
| Windows initial package | 140476835157 | Failed during qfli_git dependency checkout: Filename too long |
| Windows one permitted retry | 140489968442 | Failed with the same long-path error |
| Android package | 140476835137 | Explicit missing ARMv7 preflight failure |
| Cloud evidence | 45991753740 | Metadata collection passed; not a product test pass |

Linux, macOS and iOS artifacts expire on 2026-12-11 according to the API.
Their package IDs are respectively `15193877253`, `15194781234` and
`15195236166`. Their Flutter intermediate IDs are `15194171126`,
`15194197207` and `15194537717`. Artifact metadata is not a local payload
inspection. macOS is ad hoc signed. iOS is unsigned. Store/device acceptance
is not established.

Native run `45966775345` and OHOS verification `45968648636` passed at the
earlier `67a04f07b5bab18aa7d8be75d041cb1621a88cf5` revision. No native or
verifier run at the checkpoint revision was observed. Retain exact source-run
and recipe-compatibility evidence when reusing those unexpired inputs.

## Reviewed finite source corrections

- OHOS inspection used a post-build glob of project libraries as its JDK
  inventory. That included Flutter `libapp.so`, which is not a restored JDK
  library. The correction uses exactly one matching pre-build
  `native_inputs.files` record and saved runtime/data hashes. It preserves
  strict JDK equality, OHOS mirror identity, ABI coverage and unsigned-HAP
  checks. It records packaged Flutter/plugin ELF identity separately. No
  stripping or transform exception is accepted.
- Hosted regressions cover real collection wiring, synthetic changed Flutter
  bytes, missing/ambiguous provenance, runtime/data tampering and invalid ELF
  headers. P4 reviewed P5's three-file batch. The missing fixture output
  directory was corrected before publication. No local test pass is claimed.
- Windows setup now enables `core.longpaths` and a short runner-local
  `PUB_CACHE` before checkout and dependency resolution. The failing revision
  `697291a27818612ae9dc53d83d4f99fa5887908e` belongs to `qfli_git`, not core.
  The sole infrastructure retry was consumed before this configuration fix.
- The application lock is restored from successful analysis job
  `140476622196`. Its complete log declares SHA-256
  `4233225e9bf0abe6becca12c0d721c2c618ce0c7a9cc906c354d20b568a49f45`,
  18,203 UTF-8/LF bytes. It adds 17 missing package records, including the
  vendored xterm path and pinned qfli_git dependency. Existing records and
  manifest pins are unchanged. New hosted preparation must re-emit the lock
  digest; local byte equality has not been claimed.

P4 found no remaining blocking source issue in the finite OHOS, lock and
Windows batches. The baseline diagnostic harness is reviewed separately.
All corrected source still needs exact-candidate hosted results.

## Flutter baseline classification

P4 compared pre-migration main
`18b8c661c3681756a85bce8666fbcc280d033117` with the checkpoint. Their entire
`lib/` tree is identical, as are the named failing Dart tests. Equal source
does not establish an observed historical pass or failure.

Source explains old fixture/contract contradictions for test events
51, 284, 301, 302, 330 and 353: exception-type expectation, default classpath
entry, explicit root context argument, empty injected dependencies and `.zip`
fixtures that a `.jar` collector excludes. IDs 256 and 396 remain dependent
on runtime/filesystem or lazy widget behavior. Other failing events retain
their own evidence gaps. No production guard is weakened to hide a failure.

A manual hosted diagnostic compares current source with fixed old app source
under the same current harness, lock, accepted core and SDK. It must retain
both actual test exits and complete failure names/messages. This is an
old-source/current-environment comparison, not a pristine historical run.
Until its evidence is reviewed, unresolved failures cannot be called proven
baseline follow-ups.

The bounded diagnostic candidate is now frozen for coordinator publication:

- `.github/workflows/flutter-baseline.yml` blob
  `568a67502566be588103a4fb8aad0124af5a18fa`.
- `tools/ci_flutter_baseline.py` blob
  `b53cde056f15e8cc2bd4e291f87dfae42af687a4`.

P4's delta-only text review found no concrete issue in this pair. The helper
prints the complete redacted ordered transcript, including JSON `print` events,
inside stop-safe markers. Before source substitution it creates a disclosed
runner-only `qfli_studio_core` symlink to the single accepted
`qflistudio-core` checkout, verifies the resolved target and core SHA
`476a30acee21dc486ee2849dd8064a7be665e4d5`, and records the adapter in the
context. It does not rewrite old source or check out a second core. These are
compatibility adapters for current-environment evidence, not historical-main
reconstruction.

The hosted actionlint/source-contract result, the two full-suite arm results,
matching lock/core/SDK/JDK/runner identities and complete transcript markers
remain pending. A missing optional fixture is disclosed and supplies no pass.

Android ARMv7 is separately proven absent from the pre-migration Gradle ABI
filter and native recipe. It remains a follow-up and is never counted as
a successful three-ABI universal package.

## Preservation and next handoff

### Published checkpoint ee89d2c and finite diagnostics follow-up

The shared gate accepted `ee89d2c18a5ec8f564f92ec49c430011f727658a` at
21:04:41 +08:00 on 2026-11-27. Source, GitHub and target matched tree
`1505a5d408bb09d5efd6ab264628493809562544`, with 1,087 tracked entries and
715 Trellis entries. Both worktrees were clean. The target supplied a corrected
full-SHA acknowledgement. The external migrated marker records this checkpoint.

Cloud checks `46003986511` passed source contracts (`140522424199`) and analysis
(`140522423749`), while Flutter tests (`140522424100`) failed. Hosted preparation
re-emitted application lock digest `4233225e9bf0abe6becca12c0d721c2c618ce0c7a9cc906c354d20b568a49f45`
and 18,203 bytes, matching the reviewed source receipt.

Application packages `46003986164` passed Linux (`140522495092`) and macOS
(`140522495067`). iOS initially failed SDK host DNS; its sole infrastructure
retry (`140538892405`) passed. Android (`140522495116`) retains its documented
pre-migration ARMv7 gap. OHOS (`140522495020`) built an unsigned HAP, then failed
the strict saved-runtime comparison on `libasound.so`. Windows (`140522495071`)
passed checkout and compilation but its Inno installation returned exit `5`.
Neither failure is accepted as an infrastructure-only or baseline exception.

Manual full-suite comparison `46006598973` used this exact harness SHA. Current
job `140531210065` failed 53 tests. The old-source job first failed preparation
on Maven HTTP 429. Its sole retry (`140556550860`) completed the full suite
using fixed old source `18b8c661c3681756a85bce8666fbcc280d033117` and reported
the same 53 suite/name pairs. The recorded core, SDK, JDK, runner image and lock
identities match. Fifty-one reporter errors/stacks match exactly; two differ
only in temporary-directory names. This is an old-source/current-environment
reproduction, not a pristine historical environment or a successful suite.
The old and current test trees retain their historical sibling-path differences.
The disclosed runner-only alias supplies the old sibling name without rewriting
tests. No production guard or test expectation was changed to manufacture a pass.
The external `qflistudio-java.ci-ee89d2c.md` retains the complete failure sets,
identity comparison and artifact metadata. Cloud evidence collectors
`46004756329` and `46005733440` passed as metadata collectors only.

The next Windows change exposes complete sanitized Inno logs without changing
install arguments or acceptance. Its hosted regression sources received
independent text review; new source checks and actual Windows execution remain
pending. The exact exit-5 cause is still unknown. The OHOS investigation is
recorded in `research/ohos-strip-20261127.md`; unsupported documentation claims
were withdrawn and no strip configuration was changed. The library hash gate
remains strict. Further changes require toolchain evidence and hosted results.

The follow-up now includes a bounded OHOS diagnostic helper. When inspection
fails, it reports saved/canonical/project-mirror/HAP JDK hashes and finite
installed toolchain source excerpts. It uses the existing validator/redactor,
confines discovery to the known SDK/project roots, and records unavailable or
truncated evidence. It does not execute toolchain sources or change stripping.
The caller re-raises the original package failure even if diagnostics fail.
Separate hosted regressions cover observations, redaction, missing/duplicate
inputs, source confinement and exception preservation. Their source is reviewed
locally; only GitHub execution can provide validation evidence.

Independent text review found no concrete blocker in this diagnostic batch.
Before publication the coordinator inadvertently invoked `git diff --check`
locally. This violated the cloud-only rule, was stopped, and supplies no
acceptance evidence. No product build, test, analyzer, dependency operation
or artifact download occurred. All executable acceptance remains hosted.

Any new diagnostic commit is outside the clean ee89d2c parity receipt. It needs
its own gate, target fast-forward and ACK, followed by hosted evidence. Until
those complete, use the external blocked record rather than `done.json`.

All 27 generated roots remain KEEP. The observed 7,648,387,381 logical bytes
are not reclaimable disk capacity. Four OHOS totals remain unknown. Both
linked worktrees depend on the source Git directory. Keep stash/backup refs,
private originals, recovery receipts and all five core reuse holds.
No WSL storage was opened, started, moved or deleted in this continuation.

The destination stays frozen while the source coordinator prepares cloud
corrections. After gate publication, update target parity and ACK promptly,
independently of CI. Record final-SHA cloud evidence and section-3 failure
classification before `done.json`; otherwise record the remaining delivery
blocker explicitly. Do not delete the old source or archive this parent while
its cloud/device acceptance gates remain open.

## Final core wave and acceptance ruling (2026-11-28)

Pin-only commit `12ef51644d8813a6d82cc62122e7b16aa2fed9a8` selects authorized
core `1ae4674a4b153701b0c3b3ff04b1a1b77a318611`. Shared gate passed at
02:41:36 +08:00. A separate reviewed follow-up invokes core's required OHOS
preparation after SDK/active-lock verification, with a focused hosted regression.
The preparation hook and fixture received independent text review with no
blocking finding. No local executable validation establishes this result.

The Java ruling of 01:15 accepts the 53 failures reproduced by comparison run
`46006598973` as pre-existing follow-ups. At diagnostic checkpoint `996287b`,
run `46033376037` / test job `140622547068` has 52 failed suite/name pairs, all
within that accepted set; zero extras. This does not transfer a result to the
new core wave. Final consumer CI must compare its own failure set.

At pre-migration `18b8c661c3681756a85bce8666fbcc280d033117`, the application
packaging workflow and packaging helpers did not exist. The only workflows
were Native OpenJDK and Verify OHOS artifacts. The latter's success at run
`44169728170` / job `134345296762` verifies native archives, not HAP members or
Windows installation. Under ruling item 3, the current Windows rename failure
and OHOS saved-HAP-byte mismatch are follow-ups, with all strict checks retained.
Android ARMv7 remains the established baseline follow-up. None is a package pass.

External exact evidence is retained in `_orchestra/status/` under
`qflistudio-java.windows-baseline-disposition.md`,
`qflistudio-java.ohos-baseline-disposition.md`, and
`qflistudio-java.flutter-final-disposition.md`. Final-SHA hosted results, target
parity and renewed owner ACK remain required before the external done marker.
All recovery reuse, signing/device and cleanup holds remain unchanged.
