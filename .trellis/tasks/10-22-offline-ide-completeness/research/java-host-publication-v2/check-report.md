# Independent publication protocol review

Reviewed on 2026-10-26 in the active offline IDE task. This review supersedes
the abandoned README review assignment. It did not inspect or alter the final
product READMEs.

## Findings fixed

- `run_integration.py`: a missing, negative, non-finite or non-numeric elapsed
  observation could still return `eligible: true`. The gate now requires an
  actual valid duration. A late, fully cleaned result can still hand off, but
  it reports `within110Seconds: false` and `passed: false`.
- The release gate checked worker self-release flags but omitted observer
  flags. It now requires pending-only observer status and explicit false
  self-terminal, final-release and automatic-successor flags.
- The gate did not bind the worker report to the retained worker Job PID and
  the named successor. Both now must match. Terminal Job records also require
  actual typed PID, creation time, handle, active count and exit status.
- `passed: true` could survive an inconsistent actual outer or retained worker
  exit status. Success now requires outer, retained worker and internal
  validation exit codes zero. Fully proven cleanup after failed tests may
  release with `passed: false`, as the coordinator confirmed.
- `test_protocol.py`: added malformed-observation, exact-identity,
  observer-claim and inconsistent-exit controls. Fake Job execution controls
  cover pre-ACK readiness drift, source drift during ACK, ACK failure, ACK then
  worker ordering, 85/99/102 budget arguments and owned timeout cleanup.
- Updated the protocol README to describe the stronger gate and distinguish
  fabricated execution controls from actual process validation.

## Preserved contracts

- The worker has no channel publisher and cannot claim its own terminal exit.
- The observer publishes only ACK. It requires frozen readiness before ACK
  and rechecks frozen inputs before launching the SDK worker.
- ACK has four seconds. Worker execution has 85 seconds. The observer waits
  until 99 seconds, reserves cleanup to 102 seconds, and leaves the final
  actual-tool observation and relay to root within 110 seconds.
- Missing/failed ACK, missing retained proof, live Jobs, absent actual outer
  terminal observation or invalid duration cannot release.
- Existing formatting path guards and Linux cleanup requirements are
  unchanged. The Windows Job helper was reviewed and left unchanged.
- Root must still inspect the final channel command's actual terminal result.
  These scripts do not publish final RELEASE or start a successor.

## Verification

- Pure/fabricated protocol controls: **29 passed**, no failures.
- Python AST: worker, Job helper, observer and controls all pass.
- UTF-8 reads and trailing-whitespace checks pass for the five reviewed files.
- Documented source-only freeze command completed.
- Independent frozen-manifest recheck passes for **233 inputs**.
- Readiness SHA-256:
  `65dfeae847595cbb91550073fe15584388ae87cb44198108664c58d1946bbedc`
- Source manifest SHA-256:
  `7d4cb4e65d53050bfd05ca10b2405e3f65e396117fb81ea15816b1892c708bb9`
- Observer SHA-256:
  `2e3ac59adbfb79c17a757f3baa4ea9e389aba7da59fe7e9ec27f4f7fe865402d`
- Controls SHA-256:
  `258a2754a7c3a2db40cfc3ae6f55f2bff9c7fcc338627ef8ea2c7b95a889b453`

## Findings not fixed / remaining gates

No additional source defect remains from this focused review. This is source
readiness only. Real Windows Job containment, timing, ACK delivery, outer tool
termination, final relay and SDK execution remain unrun. No subprocess was
created by the test code. No SDK/JDK/WSL/build/device, channel or grant action
was performed. Root requires a fresh explicit grant for the pinned readiness.
