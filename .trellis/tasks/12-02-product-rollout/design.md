# Design

Extend the existing package workflow and Python inspector to assemble and
inspect an OHOS APP beside its HAP. Upload both in the manifest-selected
artifact. Determine Android native ABI feasibility before changing its contract.
Keep applicationId and bundleName unchanged.

Read failure logs at exact SHAs. Fix behavior or demonstrably stale fixtures,
not test selection. Retain native hashes, licenses, ELF and unsigned checks.
Publish portable Trellis configuration after provenance/privacy review. Runtime
identity/session files remain excluded. UI changes target user-facing status
strings; technical lessons retain factual caveats.

Main coordinates Git writes. Pi own disjoint paths and report each completed
unit for immediate commit/push. A rollout PR integrates units. Successful PR CI
authorizes merge. The shared target checkout initially hosts the feature branch.

Retire branches using ancestry and patch-equivalence evidence. Push archive tags
for obsolete unique tips before branch deletion. Detach Temp worktrees and move
them under ARecyclerBin after acceptance. Report external workspaces only.
