# Deliver Java cross-app toolchain extension

## Goal

Let Next compile and run Java through a separately installed Android toolchain
extension and the shared OHOS receiver. The user approved this repository's
section 4 ownership and direct implementation after contract freeze.

## Requirements

1. Follow Next revision 1 amendment 5 at full commit
   `67b384e0be946af43796852ceb920f15ee0b5c42`, design blob
   `40c81bc0e2da3c9339ecaab8c0069627d92c637a`. Snapshot, OHOS
   and release-record rules from the preceding amendments remain in force.
2. Deliver one pure Android extension APK for arm64-v8a and x86_64 with ID
   `com.azurekiln.qfli.java.toolchain`. Preserve product ID
   `com.azurekiln.qfli.jvmx` and OHOS bundle `com.azurekiln.qfli.java`.
3. Provide real PIE compile/run adapters using the same pinned OpenJDK runtime
   bytes as the product. No Flutter/JNI component may stand in for a command.
4. Use one canonical `toolchain/capabilities.json` for both platform profiles.
   Advertise only implemented actions and individually proven commands.
5. Preserve request correlation, lexical numeric types, strict UTF-8/path rules,
   Next-owned snapshot leases, bounded output and typed class artifacts.
6. Consume the shared Core receiver/codec only after its green immutable
   implementation/API receipt. Preserve existing Java legacy transports and
   probe-only analyze behavior. Do not invent Core symbols or pins.
7. Use the frozen app-package.yml producer, qfli-toolchain-java-android final
   artifact and four-field androidToolchain release selector. Candidate, gate
   and promotion must bind one source/run/attempt through direct outputs.
8. Keep production signing with qflistudio-release. Next-UID runtime gates and
   current signer-set equality are mandatory before availability.
9. All validation runs on GitHub-hosted runners. Each code/workflow unit uses
   a branch and PR; all exact-head checks must succeed before merge. Preserve
   other agents' files, user icon/, baseline53 failed history and ARMv7 deferral.

## Acceptance Criteria

- [ ] Both ABIs package real PIE drivers and identical product/runtime inputs.
- [ ] Extension has no permissions, activity, service, provider or receiver.
- [ ] Hosted negative fixtures cover amendment-3 syntax/correlation/semantic
      boundaries, compiled ABI equality, semantic NUL, 64-bit version strings,
      strict paths and search-only parents.
- [ ] Hosted A45 fixtures cover decoded opaque visible-ASCII engine and
      artifact identities without weakening independent path/type grammars.
- [ ] Real javac and java cover nested/multiple sources, UTF-8, finite stdin,
      diagnostics, compile artifacts, source-free rerun and cancellation.
- [ ] Next's app UID executes the separately installed extension on API 29+
      and an actual 16 KiB x86_64 profile, using reviewed harness/test pins.
- [x] Android canonical resources come from the accepted Core producer and
      match exact staged/APK bytes in hosted tests and real package inspection
      at `dbf3fce` (Cloud `47307757383`, Application `47307757294`).
- [x] Shared OHOS receiver source matches the green Core receipt and passes
      live checks before and after hosted HAP/APP compilation at `bbd1169`
      (Cloud `47325429399`, Application `47325428170`).
- [x] OHOS Core-generated capability bytes match the standalone HAP and
      APP-embedded HAP at `be84c207` (Application `47367560343`).
- [x] Independent OHOS compile runtime/publication and bounded ZIP parser
      have hosted execution tests and genuine isolated ArkTS compilation.
      ZIP source `6de8342` passed PR Cloud `47430407628` (68 cases, 11 ZIP)
      and Application `47430407557`; merged main `caade073` is green.
- [ ] Java shared OHOS adapter auth, bounds, busy/cancel and grant tests pass.
- [ ] Candidate/gate/promotion records and signatures pass the pinned verifier.
- [ ] Final main has successful required workflows, no open PR and only main;
      temporary worktrees are detached and moved to ARecyclerBin.

## Notes

Core S3, Next UID harness and release verifier implementation receipts have
not been supplied at task creation. Independent wrappers/packaging can proceed;
dependent wiring and final availability stay gated on those exact receipts.
