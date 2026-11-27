# Windows installer failure boundary — 2026-11-27

The final migration revision `ee89d2c18a5ec8f564f92ec49c430011f727658a`
reached the Windows package job `140522495071` in Application packages run
`46003986164`. Git long-path setup succeeded. The application bundle and Inno
Setup installer compiled. The silent install command returned exit code `5`.

The available job evidence does not identify the installer cause. The detailed
`inno-install.log` remains in the GitHub diagnostic artifact and was not
downloaded. Exit code `5` alone is insufficient to select a product fix.

The official Inno Setup documentation describes exit `5` as cancellation or
an Abort choice during installation. Its command-line documentation says
`/SUPPRESSMSGBOXES` chooses Abort in an Abort/Retry situation. A silent runner
can therefore return `5` without a person clicking Cancel. Those descriptions
do not establish which operation failed in this job. The documented `/LOG`
output is diagnostic text whose format can change, not a stable parser API.

Sources read on 2026-11-27:

- `https://jrsoftware.org/ishelp/topic_setupexitcodes.htm`
- `https://jrsoftware.org/ishelp/topic_setupcmdline.htm`

The bounded correction in `tools/ci_app_installers.py` reads only
`inno-run.log` and `inno-install.log` when the silent install raises. It decodes
UTF-16 BOM or UTF-8 BOM/plain text, with a Windows-1252 fallback, then applies
the existing application helper's redactor. The sidecar comes directly from
Inno and is not already sanitized by the command runner. The code replaces
each retained report with its sanitized UTF-8 text and emits the complete text
inside random Actions stop/resume markers. It does not tail or parse the log.
Missing files are named explicitly. A diagnostic error cannot replace the
original installer exception.

The only application-helper change passes `redact=redact` to
`installers.create`; the coordinator authorized this interface wiring. The
installer still uses the same compile/install arguments, fails on any nonzero
exit, and requires payload comparison and uninstall cleanup after success.
It does not reinterpret exit `5` as success or claim a corrected root cause.

Added hosted regression source: a mocked install failure writes a
UTF-16 sidecar with a detailed error, a sensitive line and an Actions command
line. The assertions require the complete sanitized text, absence of the
sensitive value, stop/resume marker ordering and the original exception.
Other cases cover a missing sidecar and a diagnostic read failure without
losing the install error. The tests call `installers.create` with a mocked compiler
and command runner, and assert that payload comparison and uninstall are not
reached after the failed install. No test was executed locally.

This change needs hosted source checks and a real Windows package retry at a
new published SHA. A successful retry still requires the existing installer
payload comparison and uninstall cleanup. No local executable validation,
artifact download, dependency operation or Git write was performed. Candidate
paths are the two helper files, `tools/ci_contract_tests.py` and this report.
The coordinator separately added the matching diagnostic contract to
`.trellis/spec/backend/app-package-ci.md`. The five-path combined Windows batch
received independent text review with no blocking source finding. Hosted
validation remains pending. All other edits belong to their respective owners.
