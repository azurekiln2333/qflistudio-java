# Native CI review

Review date: 2026-11-17. Reviewer: native_ci_check.

## Result

The final quality gate passes. All four native targets completed GitHub
compilation and staging. Android artifacts passed independent local checks;
OHOS artifacts passed the independent cloud verifier against the exact API
digests. No confirmed code issue remains. Mobile device execution was not tested.

## Reviewed boundaries

- Matrix filtering, push/manual triggers, read-only permissions, pinned actions,
  independent target jobs, step pipefail behavior, timeout and artifact names.
- Verified input download through the existing recipe cache and package hashes.
- OHOS SDK checksum, Linux native component extraction and required resources.
- Dereferenced images, notice inclusion, existing staging validation and
  repository-relative Android/OHOS application inputs.
- Successful artifacts versus bounded failure diagnostics and provenance.
- README restore instructions and the new native-ci.md executable contract.

## Verification

- actionlint 1.7.12: passed.
- bash -n on all five new shell scripts: passed.
- Python compilation for notices.py and create-input-bundle.py: passed.
- No configured Python static type-check target applies to these standalone tools.
- git diff --check: passed.
- Both generated archive SHA-256 values matched inputs.lock.json.
- All 19 packaged dependency hashes matched the original platform lock files.
- Required ALSA/libiconv notices exist, including COPYING.LIB.
- Source bundle members match the recorded upstream and Termux archive hashes.
- Dependency archive members are relative regular files without traversal paths.
- The input implementation report records deterministic repeat generation and
  rejection of a corrupt cached package before downloads.
- Parent session verified OHOS staging against an existing real image. The old
  Android image failed the retained 16 KiB gate as expected from its known history.
- Parent session published the input release and downloaded both public assets
  again, verifying their SHA-256 values against the tracked manifest.

## Commit boundary

The new native-ci.md spec is ignored by the repository's broad spec ignore rule.
The parent was notified to add it explicitly so the tracked index link resolves.
No unrelated application edits or generated runtime assets belong in this commit.

## Xrender dependency check

The initial review found awt_p.h's Xrender.h guard and disabled configure
checks, but missed the unconditional include in X11SurfaceData.h. That
conclusion was incomplete: the headless library still compiles X11 sources
to retain JNI stubs. Both OHOS cloud targets exposed the missing header.
The correction below guards the include at its source without removing stubs.

## Remaining integration evidence

Observe all four GitHub jobs, inspect artifacts and validate the extracted OHOS
SDK component. Report failures with their logs if an external input is blocked.
Physical ARM64 and minimum-API runtime validation remain outside this task.

## Cloud Android artifact verification

The first run produced both Android artifacts from commit
`d5e4026049217ede68b803dff459268279fbeb37`. The downloaded ARM64 ZIP was
197,982,320 bytes; the x86_64 ZIP was 199,084,367 bytes.

Independent checks passed for both downloaded artifacts:

- Outer ZIP CRC and all SHA256SUMS entries.
- Image members are safe relative paths with no symbolic or hard links.
- All ELF files have the correct ABI and 16 KiB LOAD alignment/congruence.
- ARM64 image has 71 ELF files and 44 staged native files.
- x86_64 image has 72 ELF files and 45 staged native files.
- Every staged library and launcher matches its source image SHA-256.
- Staged JDK ZIP has valid CRC, modules, and a layout matching the JSON manifest.
- Every JDK data entry matches its image hash.
- All 337 image legal files survive staging, including ALSA, libiconv and spawn
  notices. The provenance explicitly leaves device_runtime_verified false.

## Cloud OHOS diagnostic evidence

The first OHOS run compiled ALSA and libffi but failed the OpenJDK C++
preprocessor sanity check. The original log collector missed source/config.log.
The implementation agent added root and nested configure log collection.
The diagnostic rerun identifies the exact failure: generic libc++ __config
cannot include __config_site from the public SDK. The implementation agent owns
the target-header fix. Independent review accepted the patch: it preserves the
generic libc++ include first, then appends the architecture-specific include
directory when present. A real limits.h/string preprocessing check now runs before
dependency compilation.

An independent command-capture fixture passed 16 combinations covering both
architectures, old and split SDK layouts, C/C++, and preprocessing/compilation/
linking. C remains free of libc++ flags, non-link invocations omit linker flags,
and linking retains lld and the target library path. Shell syntax and diff checks
passed. Real public-SDK compilation remains the next cloud-run gate.

## OHOS SDK archive correction

The first header-path fix was insufficient: its assumed target-specific directory
was absent from the actual SDK. The subsequent cloud preflight correctly rejected
the still-missing configuration. The implementation agent then downloaded the
official outer archive and retained only its native ZIP for inspection.

Independent inspection of `native-linux-x64-6.0.0.47-Beta1.zip` found:

- `llvm/include/libcxx-ohos/include/c++/v1/__config_site` is a regular file,
  declaring ABI namespace `__n1`. This is not a symlink extraction failure.
- The generic libc++ tree lacks its own configuration file.
- The separate x86_64 host configuration declares `__1` and is unsuitable.
- Both target libc++ shared libraries expose `__n1` symbols, matching the OHOS
  vendor configuration. Their libc++.so entries are normal linker scripts.

The corrected wrapper selects the complete OHOS vendor tree first, with a
complete generic tree as the old-SDK fallback. It uses one full tree only:
the implementation agent's real Clang 18 tests showed that combining trees breaks
libc++ include_next behavior. Actual SDK preprocessing and syntax checks passed
for both target architectures, including an assertion of `std::__n1`.

This reviewer independently passed 32 wrapper cases: vendor-only, both trees
with vendor priority, generic-only fallback, missing configurations, both ABIs,
C/C++ isolation, and preprocessing/link argument routing. Bash syntax and diff
checks passed. The corrected public-SDK build is ready for cloud retry.

## OHOS headless include correction

Run `43942616850` at `d136c72` passed C++ configuration for both targets,
then failed native compilation at the unconditional Xrender.h include in
X11SurfaceData.h. The new OHOS-only patch guards that include with !HEADLESS.
The header's Xrender-dependent declarations already use the same condition.
Non-headless behavior and the headless X11 JNI source list remain intact.
The patch is included in both recipe application and the prepared-source hash.
The matching native-ci.md contract is accurate.

The implementation agent verified preprocessing with the actual pinned source
and public SDK for both architectures. All three previously failing files pass,
retaining 3/14/14 distinct X11 JNI names. The original include reproduces the
missing-header failure; the original source with an empty unused Xrender fixture
produces identical preprocessed output on x86_64. This reviewer independently
re-ran the patched-source preprocessing and confirmed clean reverse dry-run
patch applicability. Generated JNI declarations are placeholders in this narrow
fixture, so it does not establish full native compilation or linking.

Review gate: ready for OHOS cloud retry. actionlint 1.7.12, bash -n, and
git diff --check pass. No configured static type checker applies to the changed
shell/patch files. Full-scope review also found README license declarations,
the GPL text comparison, documentation links, and controlled Chinese lint valid.
No confirmed issue remains beyond the pending real cloud integration result.

The read-only `verify-ohos-artifact.py` checker is prepared for downloaded OHOS
outputs. It checks CRC, checksums, archive paths/types, every ELF ABI, manifest
library bytes, all JDK data and legal files, OHOS mirrors, and provenance. It
has passed Python syntax compilation; artifact verification awaits a cloud output.

Parent committed and pushed the headless repair as `6759444` and started
run `43945972223`. This records the latest integration attempt, not a successful
OHOS build claim. Android artifact verification above remains valid for its
recorded source revision.

## Independent OHOS verification workflow review

Both OHOS cloud targets produced success artifacts in run `43945972223`:
ARM64 `14265448559` and x86_64 `14265627524`. The local connection to the artifact
storage endpoint failed during TLS negotiation, so independent content verification
will run on GitHub against those existing ZIPs without rebuilding the native JDK.

Reviewed `.github/workflows/verify-native-artifacts.yml` and
`scripts/verify-ohos-artifact.py`. The workflow grants only contents/actions read,
pins checkout, has a 15-minute bound, and triggers only on its own files. Neither
file matches the native-build push paths. The reader validates workflow/run identity,
successful completion, repository, commit and exact nonexpired artifact names.
It downloads the ZIP through a separate credential-free storage opener, validates
HTTPS redirects and API size/digest, and checks the independent archive inventory.

During promotion, review identified and implementation closed four coverage gaps:
duplicate outer ZIP members, image libraries omitted from both manifest/stage,
provenance release text differing from image/release, and provenance run differing
from the selected Actions run. Distinct image paths may still map to the same
identical staged library, as required for libjsig. Duplicate source paths fail.

The reviewer independently reran `build/test-ohos-verifier.py`: all three test
groups pass. They cover a valid synthetic artifact, wrong ABI, missing/duplicate
library records, bad OHOS copies, release/run mismatch, duplicate ZIP names,
branch and explicit run selection, failed-run/wrong-commit rejection, token
isolation, digest rejection, partial cleanup and HTTPS enforcement. actionlint,
Python compilation/CLI, and git diff --check pass. No configured Python static
type checker applies. Matching README/spec contracts were also reviewed.

Verifier pre-push gate passes. The actual GitHub artifact check remains pending;
synthetic fixtures do not establish the contents of the downloaded OHOS outputs.

## Final OHOS artifact evidence

The independent verifier completed successfully in run `43949447383` at
revision `796d5d0`, job `133587715255`. The parent separately read the GitHub API
annotations and confirmed both recorded success reports:

| ABI | Source artifact | Image ELF files | Staged native files | Legal files |
| --- | --- | ---: | ---: | ---: |
| arm64-v8a | 14265448559 | 66 | 40 | 235 |
| x86_64 | 14265627524 | 66 | 40 | 235 |

Both outputs come from source run `43945972223` at
`6759444f0cf57bed24166e87af84e0e6978c1ac8`. The verifier downloaded those existing
artifacts and checked their exact API sizes and SHA-256 digests before checking
their contents. ARM64's API size is 238,519,584 bytes and its digest is
`d93c3b07055016b0e3a945d053550c202fa683808a83593a1b5d303c15d397c8`.

The passing checks cover outer ZIP CRC, internal checksums, safe archive members,
every ELF architecture, complete image-to-staged library mappings, JDK data and
layout, all 235 legal files, the duplicate OHOS application paths, and provenance
including the exact source run and commit. The local artifact-storage TLS failure
was handled by downloading and verifying on GitHub; no claim is made that those
OHOS ZIPs were downloaded successfully on the local machine.

Final review outcome: all four compiled target outputs have independent artifact
verification evidence. No further code fix or test is required by this review.
Device execution remains explicitly unverified in provenance and outside scope.
