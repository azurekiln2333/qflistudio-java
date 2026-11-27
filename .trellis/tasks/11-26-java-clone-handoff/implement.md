# Clone and handoff plan

- [x] Obtain parent planning approval and start this child after preservation.
- [x] Persist cloud-only agent rules in source and review them through GitHub.
- [x] Verify the destination is clean and has only the canonical GitHub origin.
- [ ] Fast-forward pull the verified main.
- [ ] Compare SHA, tree, tracked contents and durable Trellis inventories.
- [ ] Confirm dependency paths and reproducible cloud checkout instructions.
- [ ] Send exact commit/run evidence and remaining gates to destination Codex through Herdr.
- [ ] Read destination acknowledgement and independent parity result.
- [ ] Publish cleanup inventory, exclusions and ordered removal procedure.
- [ ] Coordinate WSL ownership before any separately gated deletion.

No local builds, tests, dependency installation or artifact downloads. A dirty target blocks pull; preserve its work before reconciliation. Never use reset --hard or clean -fdx to manufacture a clean state.

Checkpoint only: source and target reached `67a04f07b5bab18aa7d8be75d041cb1621a88cf5`
with tree `aa54021f7325042beb960ef7c06934a887126345`, 966 tracked entries and
597 Trellis entries. Both were clean and target Codex independently acknowledged
parity through Herdr on 2026-11-27. Unchecked final gates remain open because
cloud repair and recovery-source publication continue.
