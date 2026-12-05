# Cloud-only validation process deviations

Recorded 2026-12-04 by the Java coordinator.

During the Manifest decoder integration, the root coordinator executed local
`git diff --check -- tools/ci_java_toolchain_apk.py
tools/ci_java_toolchain_apk_tests.py`. The command exited 0 with LF/CRLF
warnings. The native reviewer `/root/ohos_review` also reported running local
`git diff --check` in its completion message.

Both actions exceeded the repository's cloud-only validation rule. Neither
result is a validation gate or CI evidence. Subsequent whitespace, syntax,
lint, test, build and package checks must execute on GitHub-hosted runners.
Local source reads, edits and ordinary Git diffs remain the review mechanism.

Hosted results must be reported with exact source revision, run and job IDs.
The process deviations do not change product claims, contract authority,
native byte comparisons or the pending Core/Next implementation gates.
