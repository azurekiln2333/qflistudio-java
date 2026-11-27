# Verify Java clone and prepare Herdr handoff

## Goal

Verify the GitHub-only E drive clone, enforce cloud-only rules, hand off to destination Codex and inventory safe cleanup candidates.

## Requirements

- Own parent requirements R5, R6, R7 and R8.
- Persist cloud-only rules for every destination agent.
- Use only GitHub remotes in the destination.
- Pull verified main and compare source, GitHub and destination content.
- Hand off evidence through Herdr and publish the old-directory cleanup procedure.

## Acceptance Criteria

- [ ] Source, GitHub and destination share the accepted commit and tree.
- [ ] Destination is clean, GitHub-only and carries complete durable Trellis progress.
- [ ] Dependency paths resolve through the documented product-line layout.
- [ ] Persistent instructions prohibit local build/test artifacts.
- [ ] Destination Codex acknowledges independent verification through Herdr.
- [ ] WSL and generated-directory cleanup has exact ownership and preservation gates.

## Notes

- Unified migration execution is approved. The first checkpoint sync and
  independent destination acknowledgement cover `67a04f0`. Final acceptance
  remains with the parent after renewed cloud validation and recovery review.
