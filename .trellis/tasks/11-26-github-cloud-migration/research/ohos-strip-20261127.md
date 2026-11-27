# OHOS native-byte mismatch investigation — 2026-11-27

Status: evidence gap recorded; bounded hosted diagnostics implemented in source.
No strip configuration change or package acceptance is claimed.

## Hosted failure and unchanged acceptance boundary

Application packages run `46003986164`, OHOS job `140522495020`, used Java
revision `ee89d2c18a5ec8f564f92ec49c430011f727658a`. The observed log reported
an unsigned 149.9 MB HAP, then inspection failed with
`The packaged native library differs: libasound.so`. Compilation is not
package acceptance. No signed installation or device execution is established.

The inspector now obtains JDK library and data identities from the saved
pre-build `native_inputs.files` map. It requires one matching platform/ABI
record and canonical/mirror consistency. It compares packaged runtime bytes
strictly with those saved hashes. Flutter and plugin ELF inventory is separate.
The earlier post-build `libapp.so` inventory contamination is therefore a
different defect from this `libasound.so` mismatch.

Neither this log nor the mismatch alone proves stripping. A native copy,
replacement or transformation elsewhere in packaging could also change bytes.
No hash exception, transform equivalence, fresh post-build expected hash or
weaker runtime acceptance is authorized by this investigation.

## Source observations and documentation limit

The current `ohos/entry/build-profile.json5` has `buildOption.nativeLib.filter`
excluding x86_64. It has no explicit `debugSymbol` setting or `buildOptionSet`.
The current application-package spec records earlier source inspection of
Hvigor `tasks/worker/native-strip.js`: it can invoke SDK
`llvm-strip --keep-section=.permission` into stripped output or copy instead.
That historical source observation does not identify the exact installed
toolchain, effective configuration or operation in job `140522495020`.

Earlier bounded official-source reads found the shape
`nativeLib.debugSymbol = { strip: true, exclude: [] }` under a release
`buildOptionSet` in this example:

- `openharmony/arkui_ace_engine` at
  `21b150e7bb1d5308846f8e5be8ef0482fb433315`,
  `examples/Dialog_C/entry/build-profile.json5`.

That example does not establish `strip: false` semantics, the effect of an
empty `exclude` array, or support at this project's existing `buildOption`
location in its actual Hvigor version.

Official documentation retrieval did not return usable primary text for those
questions. The Huawei documentation page returned a client-rendered shell;
document-service lookup did not resolve the requested article; web results
were empty. Proposed statements about defaults, false/exclude behavior and
version changes were withdrawn by both this worker and the coordinator.
They are not evidence and must not justify a configuration change.

## Finite hosted follow-up

The coordinator can add a bounded diagnostic step to the disposable GitHub
runner after its existing toolchain setup. Record the resolved Hvigor package
version and the relevant installed schema/configuration source for
`nativeLib.debugSymbol`, including supported placement, `strip` and `exclude`
semantics. Retain the exact relevant native-strip implementation and effective
release configuration as hosted text evidence. Do not install or download an
additional toolchain merely to inspect a different version.

For an actual package run, retain saved pre-build JDK digests and report the
corresponding canonical, project-mirror, intermediate and HAP member digests
with their paths. If available, record the toolchain's actual strip/copy task
and command. Keep all package payloads on GitHub. These observations can locate
the first mutation; they do not make a changed JDK digest acceptable.

Only after supported configuration semantics are established should a minimal
configuration change be reviewed. Acceptance then requires hosted source
checks and a real OHOS build whose packaged runtime/data bytes satisfy the
existing saved-hash comparison. Record the exact source SHA, run/job IDs,
native-input provenance, result and signing limits. No passing result is
claimed here.

## Approved diagnostic implementation

After the report-only checkpoint, the coordinator authorized two new files,
`tools/ci_ohos_diagnostics.py` and `tools/ci_ohos_diagnostics_tests.py`, plus a
narrow failure hook in `tools/ci_app_package.py` and one hosted test step in
`.github/workflows/cloud-checks.yml`. This is diagnostic source, not a remedy
or evidence that the diagnostic has executed.

The OHOS inspection exception calls `capture_failure` and then re-raises the
original exception. An inner exception guard prevents a diagnostic failure
from replacing that exception. Other platforms retain their inspection path.
The diagnostic also refuses non-GitHub calls and runs no subprocess or native
tool. It imports no installed toolchain source.

The helper reuses the existing native-provenance validator and redactor.
For each canonical JDK library name it records the saved restore hash and
the observed canonical copy, project mirror and HAP member size/hash. The
observations cannot replace expected values. Missing, duplicate, unreadable,
oversized or out-of-root inputs remain unavailable with reasons. Hashing is
limited to 128 libraries and 512 MiB per copy/member. Data ZIP/JSON validation
stays in the unchanged package inspector; this diagnostic reports libraries.
It does not discover intermediate copies or prove where a mutation occurred.

The toolchain investigation reads the existing `hvigor-version.log` and module
profile, plus named `@ohos/hvigor-ohos-plugin` package candidates under project
`ohos/node_modules` or the exact command-line-tools directory created by
`setup_ohos`. It checks the SDK environment path against that configured
runner-temp directory. It does not scan HOME, PATH, global caches or another
toolchain. A package search visits at most 1,024 entries and depth six, skips
links and nested dependencies, and reports at most 12 relevant source files.
Each source read is limited to 512 KiB; snippets have a 160-line/20,000-character
cap with explicit truncation. Package metadata contributes only name/version.
Discovery limits and unavailable candidates are included in the report.
Installed source and the module profile do not prove effective task execution.

The same sanitized report is retained as `reports/ohos-native-failure.json`
and printed between `QFLI_OHOS_DIAGNOSTICS_BEGIN/END` markers inside a random
GitHub stop-command block. Existing failed-package evidence upload includes
that reports directory. Report-write failure remains visible in the log when
logging works. No binary package payload is copied into diagnostics; only
bounded sanitized source excerpts are retained.

Hosted regression source covers saved-hash identity after both mutable copies
change, missing/duplicate/provenance rejection, out-of-root source refusal,
source-text redaction, stop-command boundaries, the actual collect failure
hook preserving its original exception, and the non-cloud guard. These tests
have not run locally or on GitHub for this candidate yet. The new workflow
step writes `ohos-diagnostics-contracts.log`, registered in the existing source
report upload. The coordinator owns the matching spec update.

## Scope and handoff

The five candidate paths are the two new helper/test files, this report,
`tools/ci_app_package.py` and `.github/workflows/cloud-checks.yml`. The existing
OHOS profile and strict inspector are unchanged. No local validation, helper
execution, Git write, artifact download, target edit, private/raw traversal,
WSL operation or native recipe change occurred. The coordinator owns source
review, publication, hosted execution and final migration status files.
Current package acceptance remains open.
