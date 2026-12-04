# Java cross-app toolchain design

## Authority and behavior gap

The user authorized the Java section of the cross-app rollout. Next's frozen
design at `67b384e0be946af43796852ceb920f15ee0b5c42` is normative. Its design
blob is `40c81bc0e2da3c9339ecaab8c0069627d92c637a`. Exact objects are available
in the Next contract worktree under the approved Temp directory. Read the
relevant sections before implementing a boundary; this task does not fork the
wire schema. Report conflicts to w6D:p1 before changing a shared boundary.

The baseline product used its private JDK and had no separate extension APK
or qfli-toolchain/1 PIE driver. Existing OHOS legacy compile/run and analyze
probe behavior do not supply revision-1 negotiated actions.

## Independent Android implementation

- `android/toolchain/` is a pure Android module with no Flutter or Kotlin app
  component. A standalone settings/build entry avoids configuring the editor
  module just to package the extension. It consumes generated native/data inputs
  under the build directory and preserves all native bytes.
- `native/toolchain/android/` owns a C++17 JNI-free executable driver, a small
  strict JSON representation preserving number lexemes, descriptor-based path
  access, one JSONL writer and JDK process adaptation. No shared library is
  renamed to satisfy PIE classification.
- A JDK-side Java helper may reuse javac's AST/compiler APIs to identify the
  entry's package/type and compile the complete bounded source snapshot. It
  runs in a child through the installed, existing libqfli_java.so launcher.
  Helper bytecode is generated on the hosted runner and inventoried as data.
- Product and extension use the same verified staged JDK libraries/data.
  The assets layout retains JDK data and host-created links into the installed
  native directory. No ELF or symlink enters a private data ZIP.
- `toolchain/capabilities.json` is the single dual-platform declaration. The
  first implementation supports Java compile/run; commands and nestedPath are
  advertised only after their actual parser/exec gates pass. An unimplemented
  OHOS profile stays empty until the shared receiver/adapter is integrated.
- `tools/ci_java_toolchain*.py` owns hosted preparation, inventory/ELF/package
  checks and protocol/runtime fixtures. The coordinator owns workflow wiring.

The driver opens a mode-0600 request once with no-follow and caller-UID checks.
Before correlation it rejects invalid JSON/Unicode, decoded duplicate keys,
unknown envelope/lease keys and invalid protocol/session/lease. Valid syntax
retains fractional/exponent tokens. After exact lease validation it emits
accepted, then validates semantic fields and emits a correlated error on failure.
Lease versions are positive canonical int64 strings. Entry paths use the frozen
240-UTF-8-byte/64-component grammar. Search-only ancestors work via O_PATH.
No driver-managed path may escape its declared root or follow a source link.

Amendment 5 requires the decoded packageName to match
`[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+` in full, within
3..223 UTF-8 bytes. There is no separate segment length limit. Keep exact
case and decoded identity. Syntax failures precede acceptance; a valid different
package remains correlatable and is echoed unchanged. Catalog, installed
identity, snapshot checks and expected-lease correlation belong to Next/Core.
Hosted A46 fixtures prove only Java's existing request boundary.

Amendment 3 requires the lease ABI to equal the running driver's compiled ABI
before acceptance. Valid escaped NUL survives JSON parsing; entry and argv
reject it after acceptance with bad_request. Capability encoding separately
rejects NUL and follows the four frozen recursive string/key-order vectors.
Java has no query action and therefore does not declare queryModes.

Amendment 4 retains amendments 1-3 and requires decoded engine, Archive.id
and artifact.id values to match `[\x21-\x7e]{1,64}` in full. These IDs are
opaque exact identities, including punctuation. They never supply a path,
URI or shell expression. Generated Java archive IDs keep their fixed inventory
identity; independent path, command, type and canonicalization rules remain.
Hosted A45 vectors cover implemented admission/emission boundaries. The accepted
Core producer now supplies canonical capability bytes and their digest through
a dedicated checkout. Python consumers verify pair integrity and exact staged
and APK bytes without a second capability grammar or canonicalizer.

Next owns the complete 32 MiB/4096-file project snapshot and installed-package
snapshot validation. Driver-owned outputs and temporary data remain separate.
The driver echoes the trusted lease; it does not invent a manifest pin or extra
environment requirement. It captures child streams, emits bounded UTF-8 JSONL
and typed java-class artifacts, and agrees with the final process exit. Children
remain in Next's supervisor group. A successful frame alone never proves cleanup.

## Shared and release dependencies

Product Core remains at `8e031313ffc8d531c5a6b4d131f721f35da04c86`.
The accepted S3 implementation is
`97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`; its dedicated producer checkout
does not change the product dependency. Core owns capability codecs/catalog and shared
OHOS auth, session, ZIP, cancellation and grants. Java owns only its runtime
adapter and legacy compatibility. Shared ArkTS copies must be byte-identical.
The package workflow derives the exact shared source using Core's accepted
sync tool, then checks it before and after the HAP/APP builds. Product Core
stays unchanged. This source preparation does not activate the Java adapter
or prove compiled reachability of unreferenced source. The Java shared OHOS
adapter and its platform acceptance remain pending.
The package job also generates the canonical OHOS capability resource with
the accepted Core producer and checks its exact member bytes across both
HAPs. OHOS remains `actions=[]`, `commands={}` and `delivery="none"`.
Fixed SDK observations preserve declarations, restrictions and scoped
absence; they do not establish public availability or platform behavior.

The producer remains `.github/workflows/app-package.yml`. The final artifact is
`qfli-toolchain-java-android`; its single APK member matches
`packages/qfli-toolchain-java-*-android-arm64-x64.apk`. Candidate, Next reusable
gate and promotion use direct job outputs from one immutable run/attempt.
Do not wire a synthetic SHA or promote until reviewed Core/Next/verifier pins
and real Next-UID API29/16KiB evidence exist. Central signing is a later release
step; test copies and their signatures never replace original candidate bytes.

## Rollback and boundaries

No existing application identity, old Java wire contract, signing key or native
hash check changes for this extension. A failing extension remains unavailable.
Source rollback restores the earlier extension/pin configuration without
mutating user projects. Baseline53 remains historical failed evidence. ARMv7,
new public command grammars and unsupported actions require separate delivery.
