# Packaging follow-up repair evidence: 2026-11-28

## Historical checkpoint

Java `2d69d3f04d4ec83224859193529bc4f1aea5e803`, tree
`8d668774790a7461bfa02d8dafb1ea753f957f48`, remains the accepted migration
checkpoint with follow-ups. Core stays
`8e031313ffc8d531c5a6b4d131f721f35da04c86`.

The target independently acknowledged matching main/tree, empty porcelain and
sole GitHub origin on takeover. It remains frozen pending a new gate-published
SHA. Source historical remotes, backup refs, stash, worktrees and cleanup holds
remain untouched. No build, test, analyzer, installation, dependency restore,
artifact download or WSL operation is authorized locally.

Cloud checks `46061107352` passed source contracts and Flutter analysis. Test
job `140715314663` failed with the 53 accepted suite/name pairs, extra 0 and
missing 0. They remain failures. Baseline comparison `46006598973` used old
source in a disclosed current environment, not a pristine historical runner.

Application packages `46061107265` passed Linux/macOS/iOS. Android, Windows and
OHOS failed. The migration ruling accepted those failures as follow-ups, not
successful packages. iOS remains unsigned; macOS ad hoc and not notarized.
Keep the dated external final report and done marker intact as historical
evidence while evaluating this follow-up.

## Windows path diagnosis

Pi p4 inspected job `140715395231`. Flutter release compilation and Inno Setup
`6.7.1` compilation succeeded. Silent installation failed at
`2026-11-27T20:09:51Z` with MoveFile code 3, then returned exit 5 after the
suppressed dialog selected Abort. Earlier shorter members installed.

The failing license basename was
`mybatis-spring-boot-autoconfigure__META-INF_maven_org.mybatis.spring.boot_mybatis-spring-boot-autoconfigure_pom.xml`.
Its destination under the checkout's `build/app-package/app-installer-*/installed`
was 274 characters long. Selecting observed runner scratch `D:/a/_temp` reduces
that destination to about 219 characters without changing the payload.

The remedy changes only the Windows temporary-directory parent in
`tools/ci_app_package.py`. The regression exercises actual work-path selection
for Windows and the unchanged non-Windows path. Installation, full payload
equality, uninstall and upload gates remain required. Real hosted execution
must confirm the diagnosis; no local check establishes success.

Diagnostic artifact `15229270646` has API envelope digest
`7506a407f567b3316adcca487d7bebc0ad17c2efffc5afdad11cac86789f0eae` and expiry
`2026-12-11T20:09:51Z`. That is not an installer checksum. Accepted package and
intermediate uploads were skipped.

## OHOS byte-mutation diagnosis

Pi p5 inspected job `140715395286`. Restore, SDK preparation and unsigned
release HAP assembly succeeded. Strict inspection rejected `libasound.so`.
The saved input, canonical source and project mirror agree:

| Copy | Bytes | SHA-256 |
| --- | --- | --- |
| Saved/canonical/mirror libasound | 3327784 | b35224de8ab7ee5bbe69b8026e11f24b438b1d7e049e466ca6ba76d3a83d90a0 |
| HAP libasound | 1007040 | 65bb8d338eb00be7b44f727fb7f37c8c7b1b7c65225a295129234171a62c5a6f |

Other source/mirror to HAP sizes include `libjvm.so` 9574328 to 7321440,
`libawt.so` 707960 to 643496, and `libattach.so` 12136 to 8952.
These observations support post-restore packaging transformation rather than
changed saved inputs or mirror drift for the observed libraries.

Installed Hvigor `6.26.4` schema describes `nativeLib.debugSymbol`: when strip
is true, listed exclude entries are not stripped; when false, only listed
entries are stripped. Current configuration had a filter and no override.
Pi p3 independently reread the hosted schema: SHA-256
`138c0c14b2869a107744b29d26092bd349ace85669141bf08a0fbe3b18c9e20d`,
line 537. The HAP hash above includes p3's correction of the initial report.
Its schema excerpt does not specify the default. The diagnostic discovery cap
captured an `AbstractNativeStrip` reference but not the executed task/command.
Do not promote the earlier installed-source note into exact-run execution proof.

The bounded remedy adds `debugSymbol: { strip: false, exclude: [] }` beneath
`buildOption.nativeLib` in `ohos/entry/build-profile.json5`. Keep the filter and
every strict saved-hash/ELF/ABI/data/unsigned check. The next hosted HAP must
preserve the saved JDK bytes. Otherwise the remedy has failed.

## Android baseline boundary

Pi p3 confirmed job `140715395280` deliberately fails before core checkout,
native restore or compilation. No APK exists. Old main
`18b8c661c3681756a85bce8666fbcc280d033117` and the accepted checkpoint share
the same Gradle ABI-filter and Android recipe/staging blobs. Both native
matrices support only arm64-v8a and x86_64. A reviewed ARMv7 JDK, ELF32 staging
and application integration is separate work. Keep the three-ABI preflight.

## Publication and remaining evidence

Main owns exact-path staging, commits and the existing shared gate request.
No direct push or scheduler restart is permitted. Pi p3 reviews source diffs;
Pi p2 is the sole hosted CI observer. Only a gate PASS for the full candidate
SHA permits a new target receive request.

No new hosted result is claimed in this pre-publication record. Record renewed
run/job conclusions and failure-pair comparison at their exact SHA. Historical
native input selection was UNKNOWN in retained bounded logs. Artifact envelope
digests do not establish package-member hashes. Device acceptance, production
signing, expired-artifact regeneration and cleanup release remain open.

## Bounded publication resumption: 2026-12-01

The dispatcher stopped the 2026-11-28 continuation after a scope correction.
All nine uncommitted paths were retained. The user has now explicitly authorized
their review, one conventional commit, exact-SHA gate publication and target
handoff. No broader source-side repair or new feature work is authorized.

**Hosted results at the new commit SHA are pending.** The historical run IDs
above do not validate this candidate. Local source review is not a test pass.
The new Windows regression and existing strict OHOS byte checks must run on
GitHub-hosted runners. No assertion, license member, native hash or ABI check
is waived. The accepted 53 failed Flutter pairs remain historical failures.

Pi p3 reviews the full diff, p4 reviews Windows, p5 reviews OHOS and p2 observes
the published SHA. Main alone stages the nine paths and requests gate operator
`w65:pD`. Only its exact-SHA PASS permits target `w6P:p1` to receive the commit.
P2 records actual hosted run IDs/statuses/conclusions in the external progress
file. Subsequent CI follow-up belongs to the target workspace.

This bounded job does not touch `qfli-java-build` or its VHDX, the source stash,
backup refs or either linked worktree. It performs no cleanup or deletion.
