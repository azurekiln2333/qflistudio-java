# Java full-suite observer v3 independent review — 2026-10-26

## Scope and current decision

The repaired observer source and refreshed candidate metadata pass independent
review at the exact digests below. The author fixed all three initial findings.
The original 236-input readiness is preserved and rejected by the repaired
source. The replacement 3901-identity candidate matches current inputs. The C
owner's final tested checkpoint is still an external gate. No runtime grant is
inferred from this review or integration 715/721.

Reviewed files: `java-host-publication-v3/run_full.py`, `test_protocol.py`,
`README.md`, `readiness.json`, and `preparation-report.json`. The unchanged v2
observer, worker and Windows Job helper were read to follow the actual launch,
retained-handle and cleanup paths. The reviewer writes only this report.

## Findings (fixed)

- File: `java-host-publication-v3/dependency_inventory.py` and `run_full.py`.
  Issue: the initial inventory omitted effective package sources and real
  full-suite test assets/data. Fix: the author added actual package URI
  resolution, library/pubspec/asset/font inventories, Spring/test-fixture data,
  external-font presence/bytes and the new helper's own source digest.
- File: `java-host-publication-v3/test_protocol.py`.
  Issue: controls did not cover the missing dependency/data file sets.
  Fix: the author added modification/addition/removal controls, encoded relative
  URI/custom library and asset-only package cases, moved resolution, optional
  font presence and local-only/duplicate/escape rejection controls.
- File: `java-host-publication-v3/README.md`.
  Issue: the timing explanation described two clock origins as one.
  Fix: the author distinguished the worker's internal timer from the outer
  ACK-start limits and documented metadata identity counts.

The reviewer did not edit author files. Historical evidence follows.

## Original finding evidence

### F1 — the full-suite source inventory omits the effective editor dependency

`run_full.py:frozen_inputs()` inherits `worker.identities('full')`. That function
recursively includes Java Dart files and core `lib`, but excludes the resolved
`re_editor` dependency sources. Java's package configuration resolves that
dependency to `qfli_studio_core/vendor/re_editor`. All 36 files beneath its `lib`
directory are absent from the initial manifest.

The app and full-suite named-workspace tests import `package:re_editor`.
Binding the text of `package_config.json` identifies the dependency path but
does not bind the bytes at that path. A changed dependency can therefore be
accepted as the same frozen full-suite candidate.

Recommendation: extend only the v3 inventory to resolve effective local
dependencies from the actual Java package configuration. Bind the editor
package's source/configuration files and detect additions and removals. Preserve
the reviewed v2/worker/Job helper bytes. Add discriminating pure controls.

### F2 — full-suite test data and declared assets are missing

The initial manifest excludes these actual full-suite inputs:

- `test/spring_boot_bundle_test.dart:16–78` reads
  `tools/spring_boot.lock.json`, the Spring Boot asset manifest and JAR sizes.
- `test/java_content_render_test.dart:200` directly reads
  `qfli_studio_core/assets/fonts/roboto_mono/static/RobotoMono-Regular.ttf`.
  Its asset handler at lines 231–244 also reads sibling-package assets.
- The initial snapshot binds only three of core's 14 asset files. Core's
  pubspec declares tutorial/content directories and RobotoMono fonts. Java's
  pubspec declares the app icon and Spring Boot directory.

Recommendation: bind the real declared asset/data file sets required by the
selected suite, including optional JAR presence/absence. Detect additions,
deletions and changed bytes. An unchanged pubspec does not bind asset contents.

### F3 — the README describes two clock origins as one

The initial README says every duration uses the same ACK-start clock. The
210-second internal worker deadline starts in `HostWindow.__init__`, after ACK
and the second frozen-input check. The outer 229/232-second limits use the
observer's ACK-start clock.

The outer 229-second wait still bounds the retained worker, so this wording
issue does not establish an unsafe release. Recommendation: describe both
clock origins explicitly. Keep the exact outer 232 + root relay 8 = total 240
budget and its failure behavior.

## Verified source paths

- CLI, frozen input selection, readiness, worker report and release gate require
  `suite == 'full'`. Alternate suites are rejected. The unchanged full worker
  selects one serial `flutter test --no-pub --concurrency=1 --reporter=expanded`
  command for the Java app.
- The worker command carries neither formatting option. The observer has one
  channel command call for ACK. It contains no final RELEASE or automatic
  successor launch call.
- ACK publisher and worker each retain a private Job and process handle. The
  source checks actual root terminal state, creation identity, active-process
  count and CloseHandle results. It also requires the worker's exact internal
  Job cleanup evidence.
- The worker cannot certify its own outer exit. The outer report stays
  `PENDING_ACTUAL_OUTER_TOOL_TERMINAL`. The release gate additionally requires
  the root's actual tool result ID, terminal flag, exit code, matching outer
  PID/creation identity and observed elapsed time. A pending tool result is
  rejected.
- Safe handoff and successful tests are separate outputs. A cleanly terminated
  failed suite may release, while source drift, test failure, nonzero exits or
  an observation beyond 240 seconds cannot pass the bounded gate.
- Exact budgets are validated: worker 210, hard worker 229, outer 232, root
  relay 8, total 240 and ACK 4. Unsupported, boolean or non-finite values are
  rejected. The root must separately retain the final sender's terminal exit
  and complete elapsed time. These source checks are not live timeout proof.

## Initial verification

- Initial pure protocol suite: 15 methods PASS, zero failures/errors.
- Independent AST controls: PASS for one worker command, absent formatting
  flags, one ACK command call and absent final publication calls.
- AST parsing: PASS for `run_full.py` and `test_protocol.py`.
- Initial 236-input readiness compared equal to the actual current inventory
  during this review. It does not cover the omissions in F1/F2.
- Initial author files remained unchanged across pure control execution.
- SDK/JDK/JVM/WSL/build/device/channel/staging/commit actions: NOT RUN.
- Product lint, type-check and runtime tests: NOT RUN in this review.

The next freeze must use the C owner's final tested checkpoint. A matching
current-source digest proves byte identity, not that a later mutable core
checkpoint has passed the owner's tests. Retain the failed/retired preparation
identities and publish new readiness only after the owner finishes the repair
and independent review passes.

## Initial candidate identities

| Artifact | SHA-256 |
| --- | --- |
| `run_full.py` | `aa2d8dd9e599483613ab90f0cbf8753c4122768a3fe26c8bea0a5172b357acb3` |
| `test_protocol.py` | `05cc4f977d666f1222e6fa19035048f8408d98a822fb4b899ec8463edc7638a6` |
| `README.md` | `ee4e5519d815e9a8abdae137436e441fb10e74d26bfa140bbb3a9f4dea3bb41b` |
| `readiness.json` | `bb914cd31e14f6e5a00bdf7fba855503103902a3f86ccde178a2cdd7d117336a` |
| Canonical 236-input manifest | `8cd2509f59ae57fd51f2f68e118c5daf1b2d44475a21fd952be58aeb730e7411` |

These are historical initial-candidate identities, not a new READY or grant.

## Final source verification

- Repaired pure controls: 20 methods PASS, zero failures/errors, 0.688 seconds.
- AST parsing: PASS for `run_full.py`, `dependency_inventory.py` and
  `test_protocol.py`.
- Actual read-only inventory: 3901 identities, including 65 resolution/presence
  records. All 36 effective editor library files are now present. The actual
  RobotoMono font, Spring manifest and lock have their real SHA-256 identities.
- A fabricated changed digest for the real editor key is rejected by
  `verify_readiness`. Synthetic tests separately verify file modifications,
  additions, removals and optional-font changes through actual re-enumeration.
- The original 236-input on-disk readiness is rejected as expected.
- All six inspected author files stayed unchanged across this final check.
- Refreshed metadata check: PASS. The new readiness file matches all 3901 current
  identities and its canonical digest. Its actual-run/control/SDK/device flags
  stay false. The preparation report says not published READY, execution not
  authorized and core checkpoint refreeze still required. The retired 236-input
  readiness is byte-identical to its original SHA-256. All six v2/worker/helper
  pins remain unchanged.
- Once again, no SDK/JDK/JVM/WSL/build/device/channel process was launched.
  New inventory controls used disposable synthetic fixture files only.

Reviewer inventory captures took 3.801 and 3.546 seconds. A late worker finish or
timeout leaves less time for the final inventory and root relay. The source
records observer overrun and the actual root elapsed gate rejects an overrun
as a passing bounded gate. This review establishes neither live timeout timing
nor successful full-suite execution within 240 seconds.

| Repaired artifact | SHA-256 |
| --- | --- |
| `run_full.py` | `e935c651444ade9cfa666e79fa7eedeb5045f8ef8b798538b845143da0836b8e` |
| `dependency_inventory.py` | `54307936ce38888c5cb1b2d238f12691a6b7181c325d8a485b14e0d9ca1f074b` |
| `test_protocol.py` | `2abca988b0e25b4df224e67faca4b7fd23746946ea5c1aa10fa965bfc28024d8` |
| `README.md` | `1507e78d00a9799c97f34c44f40381b779513c543df027e69612c0367ece7fd2` |
| Refreshed `readiness.json` | `6bab1301d5aa9a6ed32353ec017904781f36ea7f71d5561d6e0b6186bd5267c9` |
| Refreshed `preparation-report.json` | `8f94f4295ee0868a5af3d2dda6956c9a7b83c87d14b6c6eaa1e53a911f055a1c` |
| Canonical 3901-identity manifest | `aeb3625abcdb875610513ace35cca1dad563876d73050ad9732da023bc027e91` |

## Findings (not fixed)

- No source fault remains open at the reviewed repaired digests. The refreshed
  artifacts are source-candidate evidence only and authorize no runtime launch.
- The C owner's final tested checkpoint remains unavailable after the reported
  focused timeout. A future READY must bind the final tested core bytes.
- Actual full app execution, live forced-timeout/publisher controls, exact-helper
  Java17, contextual exercises and changed installed OHOS acceptance remain
  outside this source-only review. Product lint/type-check were not run here.
