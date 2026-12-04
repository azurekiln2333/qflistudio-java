# OHOS capability resource and SDK 26: bounded hosted receipt

Date: 2026-12-04. **Frozen PR receipt: all 12 checks succeeded for head
`be84c20750de8a3627725ee374be3c30d9a35dcf`.** The actual OHOS job generated
and checked the accepted Core capability resource, built unsigned HAP/APP
packages, and verified their capability-member equality. The selected-SDK port
suite passed 27 tests, including three cases against the restored SDK.

This accepts only the cited PR source/package/declaration evidence. It does
not accept main, shared Java-adapter activation, platform runtime/device
behavior, grants, Next UID execution, release promotion or production signing.
Facts below come from primary GitHub logs/API, not another research receipt.
The final successful primary reads were completed by `2026-12-04T17:33:58Z`.

## 1. Immutable source and run identities

| Boundary | Identity |
| --- | --- |
| Repository / event | `azurekiln2333/qflistudio-java`, PR `2`, `pull_request` |
| PR head reported by runs/checks | `be84c20750de8a3627725ee374be3c30d9a35dcf` |
| Actual checkout in scoped source, OHOS and interop logs | `f592f0830babdc7477158e4b32e9f07278aef90c` |
| PR base / first synthetic-merge parent | `5ce522cd788f2b5dd1816b00a6a59ea9eb9c2a33` |
| Head and synthetic-merge tree | `f4ef50f84359d5118ba80a2f0bd84e9ca53eaa2a` |
| Dedicated accepted Core checkout | `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`, `qfli-toolchain-core` |
| Unchanged product Core checkout | `8e031313ffc8d531c5a6b4d131f721f35da04c86`, `qflistudio-core` |
| Core producer / blob | `tool/interop/canonicalize_capabilities.dart`, `a9f3e0142a5f57e4af02c98962518e3eb7b9d5dd` |

The checkout messages explicitly say “Merge be84c207… into 5ce522cd…”. The
Git commit API confirms those two parents. This is GitHub's synthetic PR test
merge, **not a merge into main**. Matching trees do not change that distinction.
The OHOS log prints the actual checkout at line `144`, product Core at `352`,
and dedicated Core at `511`. Source and interop checkout lines are `136` and
`131`, respectively. Artifact metadata binds the PR head while artifact names
contain the synthetic checkout. [M][O][S][I][A]

All three run APIs and attempt-1 job inventories report `completed/success`:

| Workflow | Run / attempt | Successful jobs |
| --- | --- | --- |
| Application packages | [47367560343](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47367560343) / `1` | `8/8` |
| Cloud checks | [47367560240](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47367560240) / `1` | `3/3` |
| Java OHOS interop | [47367560258](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47367560258) / `1` | `1/1` |

The exact-head checks API independently reports `total_count=12`. Every row
below has `head_sha=be84c207…`, `status=completed`, `conclusion=success`. [R][J][K]

| Run | Check / job | Job ID | Completed UTC, 2026-12-04 |
| --- | --- | --- | --- |
| Application | targets | `145161397842` | `15:41:51Z` |
| Application | Java toolchain / Android candidate | `145161788487` | `15:47:41Z` |
| Application | Package / windows | `145161788548` | `15:48:40Z` |
| Application | Package / ios | `145161788572` | `16:06:05Z` |
| Application | Package / ohos | `145161788603` | `15:52:28Z` |
| Application | Package / linux | `145161788639` | `15:48:19Z` |
| Application | Package / macos | `145161788648` | `15:56:03Z` |
| Application | Package / android | `145161788760` | `15:52:19Z` |
| Cloud | Workflow and packaging contracts | `145161393931` | `15:44:53Z` |
| Cloud | Flutter / tests | `145161394489` | `15:45:24Z` |
| Cloud | Flutter / analysis | `145161394501` | `15:44:08Z` |
| Interop | host-contracts | `145161386489` | `15:41:38Z` |

The three scoped evidence jobs ran on GitHub-hosted `ubuntu-24.04`. These
results do not validate the shared worktree's uncommitted peer files or `icon/`.

## 2. Actual capability generation and package-member equality

OHOS job `145161788603`, step `17`, **Generate and check the OHOS capability
resource with the accepted Core**, succeeded. The log shows the real producer
invocation at `15:47:47.0563871Z`, then the same arguments with `--check` at
`15:47:47.6740982Z`. Both completed before compilation. [O:3017–3025]

- Input: untouched `toolchain/capabilities.json`.
- Output: `ohos/entry/src/main/resources/rawfile/qfli-toolchain-capabilities.json`.
- Digest output: `build/app-package/ohos/reports/capabilities/capabilities.sha256`.
- Producer: `dart run tool/interop/canonicalize_capabilities.dart` in the
  dedicated accepted Core checkout, not a second Java canonicalizer.

The actual generation DTO at `15:47:48.0975790Z` reports:

| Field | Observed value |
| --- | --- |
| `status` | `generated_and_checked` |
| `sourceRevision` | `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524` |
| `producerBlob` | `a9f3e0142a5f57e4af02c98962518e3eb7b9d5dd` |
| `inputSha256` — raw source bytes | `93aeaaf7a07a44d48c3d58df09043576653b477f6705276984aee145b6c8f449` |
| `capabilitiesBytes` | `683` |
| `capabilitiesSha256` — canonical output | `1946b1623a1af9b86554d1b7665fa9d8b06c87f84858fe7aefa9bb5ca7ae8fec` |

The independent Cloud source job also executes generation then same-argument
`--check` and prints the identical DTO at `15:43:13.1922407Z`.
[S:3251–3259] Its raw-whitespace fixture has a different input digest; that
fixture is not substituted for the production raw digest above.

OHOS step `18`, **Compile release and inspect all required package formats**,
succeeded. The real `flutter build hap --release --target lib/main.dart
--no-pub --no-codesign --target-platform ohos-arm64` invocation reports
`Built build/ohos/hap/entry-default-unsigned.hap (156.1MB)` at
`15:50:01.4647490Z`. The following `hvigorw assembleApp` reports
`BUILD SUCCESSFUL in 2 min 3 s 212 ms` at `15:52:05.4438363Z`.
[O:3785–3794,3954]

At `15:52:08.6548103Z`, the real package collector prints:

```text
OHOS HAP and APP capability resource: {"bytes": 683, "member": "resources/rawfile/qfli-toolchain-capabilities.json", "sha256": "1946b1623a1af9b86554d1b7665fa9d8b06c87f84858fe7aefa9bb5ca7ae8fec"}
```

This is the capability member in the standalone HAP and the APP's **embedded
HAP**, not a member claimed at the APP archive root. Pinned packaging source
requires exactly one complete standalone capability member and exact equality
to the generated Core bytes (`ci_app_package.py:848–859`). It separately
requires one embedded HAP and equal member-name/SHA-256 inventories outside
`pack.info` (`862–901`) before printing the receipt (`1086–1096`). Thus the
logged successful collector establishes capability equality across both HAPs.
It does **not** claim whole HAP/APP archive byte equality. [P][O:3958]

The pinned capability source still has OHOS `actions=[]`, `commands={}` and
`delivery="none"`. Shipping this resource does not advertise compile/run or
activate a shared Java adapter. [C]

## 3. SDK 26 declaration observations, not port availability

OHOS step `13` restores the checksum-pinned SDK. The printed identity report
at `15:45:45.2024287Z` records release `26.0.0.821`, expected API `26`, and
archive SHA-256
`0cbdf7ac5c1be1e42694d448ffaee0c0be0ba9a948197e2bc5b61ca5bdc481f2`.
Both printed reports read `default/sdk-pkg.json`: `322` bytes, API `26`, SHA-256
`285eded3340dc45d56395792eea52cbc60cfb62cfcb7abed923a0505fac05724`.
These are restored SDK identities, not device or upstream source-commit pins.
[O:714–715]

### Actual port probe and suite

Step `14`, **Inspect receiver port declarations in the restored SDK**, runs
`python -B tools/ci_ohos_sdk_ports.py --sdk-home "$HOS_SDK_HOME" --report
build/app-package/ohos/reports/ohos-sdk-ports.json`, then
`python -B tools/ci_ohos_sdk_ports_tests.py`. Step `15` prints the retained
bounded reports. Both steps succeeded. [J][O:636–715]

The port report has `schema=1`, `status=success`,
`publicStatus="not_inferred"`, and fixed source root
`default/openharmony/ets/api`. It observes eight fixed paths: seven present
and one explicitly absent. The following are the report's raw file hashes and
match counts, not hashes of normalized declarations. Match counts include
scopes, enum/field records and re-exports, not just function definitions.
[O:715]

| Path under source root | Bytes | Raw SHA-256 | Match records |
| --- | --- | --- | --- |
| `@ohos.app.ability.wantConstant.d.ts` | `17916` | `6efcaaef8ad18fbfdcb4abf63ebe1e8f7d7815fb5dd405d26cbd0697f9e98ce1` | `3` |
| `@ohos.ability.wantConstant.d.ts` | `14048` | `90d5a0b665f86fcbabead27db7b5d4f3e2fdc210ae8e417c95f51aa4e68a16d1` | `3` |
| `@ohos.file.fileuri.d.ts` | `5845` | `ab53a9664ac62ace44096a551cb7f4210cd4083206302d91f709515dd3f48937` | `2` |
| `@ohos.file.fs.d.ts` | `318796` | `e8909d61d6724cb99ce5450d22b757516bd0b901789b3e77aa6365eb345bd3d3` | `28` |
| `@ohos.systemDateTime.d.ts` | `15436` | `3d19ca3e48600f917efff80ce20172bbba44a8ac93f8a1990bd94402836af70e` | `4` |
| `@ohos.application.uriPermissionManager.d.ts` | `1030` | `c1baf39935d252a2a3106e92b218771ef92d7cb60eb341aa38351f7881c01082` | `1` |
| `@ohos.uriPermissionManager.d.ts` | absent | `fixed_path_missing`; no bytes/hash | `0` |
| `@ohos.fileshare.d.ts` | `12040` | `7be5a55e867ae735bc4af98cbe8f4babcd5b14a24a71e24ed34b63c1bab43d58` | `10` |

Observed source ranges in that report establish the following bounded facts:

- Both Want modules declare `FLAG_AUTH_READ_URI_PERMISSION = 0x00000001`
  at lines `318` / `313`. The modern declaration is `@since 9`. The legacy
  declaration is `@since 6`, deprecated since `9`, with replacement text.
- `fileUri.getUriFromPath(path: string): string` is an actual function at
  line `162`. Its attached documentation says app-sandbox path and retains
  both `@since 9` and the later atomic-service block at `@since 15`.
- `fileIo` has namespace re-exports **and actual top-level function
  definitions**: `open` (`3` overloads), `openSync` (`1`), `read` (`3`),
  `readSync` (`1`), `close` (`2`), `closeSync` (`1`), `copy` (`3`),
  `copyFile` (`3`) and `copyFileSync` (`1`). `copySync` is explicitly
  `declaration_missing` in the selected scope. A re-export alone is not a
  function-definition pass.
- `systemDateTime.getUptime(timeType: TimeType, isNanoseconds?: boolean):
  number` is at line `256`; `TimeType.STARTUP = 0` is at `231`. Attached
  `@since 10` documentation describes time since startup including deep
  sleep. This does not measure runtime clock behavior.
- The present `uriPermissionManager` namespace has no observed direct
  `grantUriPermission` or `revokeUriPermission` function. Both are explicitly
  `declaration_missing`. The short module path is separately absent; it is
  not an alias or a search fallback.
- `fileShare.grantUriPermission` and `revokeUriPermission` are also explicitly
  absent in the selected scope. Its actual `persistPermission`,
  `revokePermission`, `activatePermission` and `deactivatePermission`
  functions occur at `229`, `245`, `261`, `277`. Each accepts
  `Array<PolicyInfo>` and returns `Promise<void>`. Each retains
  `@permission ohos.permission.FILE_ACCESS_PERSIST`, `@since 11`, and
  permission/capability/operation-not-permitted error text. `READ_MODE =
  0b1`, `PolicyInfo.uri: string`, and `operationMode: number` are observed.

The report preserves annotation/restriction ranges and exact numbered excerpts.
Its limits include `2 MiB` per input, `64 KiB` report, `384` excerpt lines and
`24 KiB` excerpt bytes per file. Missing local `@systemapi` or `@permission`
annotations do not establish public status, permission eligibility or a
permission-free API. No neighboring SDK tree is searched. [D][O:715]

### Exact hosted test counts

| Suite / location | Actual result | Primary locator |
| --- | --- | --- |
| SDK ports, OHOS job | `Ran 27 tests in 0.711s`, `OK` | O `658–689`, `15:45:45.1692484Z` |
| SDK identity fixtures, Cloud source job | `Ran 36 tests in 0.140s`, `OK` | S `3885–3925`, `15:44:48.4169096Z` |
| Accepted Core producer helper, Cloud source job | `Ran 12 tests in 5.127s`, `OK` | S `3330–3332` |
| Receiver source helper, Cloud source job | `Ran 11 tests in 4.175s`, `OK` | S `3361–3363` |
| Receiver package orchestration, Cloud source job | `Ran 7 tests in 3.150s`, `OK` | S `3366–3368` |
| Existing packaging contracts, Cloud source job | `Ran 33 tests in 0.087s`, `OK` | S `3790–3792` |
| Existing Node interop contracts | `22` tests, `22` passed, `0` failed | I `211–218` |

The 27 port tests comprise **24 fixture cases plus 3 selected-SDK cases**.
All three selected-SDK cases print `... ok` at O `682–684`: exact raw identity
and excerpt readback, actual read-URI/file-I/O/startup declarations, and grant
alternatives with restrictions or scoped absence. They require
`HOS_SDK_HOME`; the pinned test source has no fixture fallback. The head's
new re-export-without-definition negative case also prints `... ok` at O `676`.
The selected-SDK assertions explicitly require `kind="function"` for URI,
file-I/O and uptime functions. [T]

The 36 identity tests are hosted **fixtures**, not 36 tests on SDK 26. The
separate actual identity report at O `714` succeeds with four selected files:

| Path under source root | Bytes | Raw SHA-256 | Match records |
| --- | --- | --- | --- |
| `@ohos.app.ability.Want.d.ts` | `9237` | `01fe0cb09dec5add50713939b915c4170dd04ada26cd3614718f0591a687f1bc` | `5` |
| `@ohos.bundle.bundleManager.d.ts` | `77405` | `028179012ff719ab9468f0ea77ff5fbecc9d119fce0e62ac4227ac9198f70d83` | `5` |
| `bundleManager/BundleInfo.d.ts` | `15724` | `5985add501834928e4db59d01d0b90d8c31af6877b7f7da9863f361736c4e673` | `3` |
| `bundleManager/ApplicationInfo.d.ts` | `17470` | `5bcaf115d406116662aedc334ff6e256144ee8aeab302f395b3898970a26d1b0` | `2` |

That report observes system-assigned Want caller fields, self-bundle queries,
bundle name/version/application info, UID and access-token types. Want docs
say `callerToken` is a string; actual device scalar and cold/warm reserved-field
overwrite remain unverified. This is not caller authentication acceptance.

The packaging fixtures' logged **16-byte** capability resource at S `3766`
is a fixture, not the real **683-byte** HAP/APP result. Receiver orchestration
fixtures and existing Node/system-double regressions do not prove platform
runtime or new shared-adapter behavior. The separate background verifier also
succeeded in the interop job. [S][I]

## 4. Artifact retention, signing and acceptance ceiling

Artifact metadata only was read. The following envelopes were `expired=false`
at inspection and have requested retention `14` days. Names use suffix
`f592f0830babdc7477158e4b32e9f07278aef90c-1`; API `workflow_run.head_sha`
is the distinct PR head `be84c207…`. SHA-256 below hashes the **uploaded
artifact envelope**, not an individual HAP/APP or capability member. [A]

| Exact name prefix + suffix above | Artifact ID | Bytes | Envelope SHA-256 | API expiry UTC, 2026-12-18 |
| --- | --- | --- | --- | --- |
| `packages-ohos-` | `15859023740` | `267461923` | `db6b1df0aa7dd503e707cf317ebcef03d96de8c444223e6750757be3c9e85649` | `15:52:12Z` |
| `flutter-intermediate-ohos-` | `15859083581` | `51634575` | `d0408cc0bc3c3e4730c63387724c031736f3de8b67f9ede01c1e53217d954ea2` | `15:52:14Z` |
| `package-evidence-ohos-` | `15857358417` | `66608` | `c800a613a24ff01a75bbcc04a10ae3eda0f4be070a84489bebe9a296a39ce3ab` | `15:52:15Z` |
| `cloud-source-checks-` | `15858371072` | `17571` | `75a88146f00fdccb704719c2f8cb0b643ee427930efce5e11fddc7d7e69aae85` | `15:44:50Z` |

The HAP build uses `--no-codesign`; Hvigor logs `No signingConfig found for
product default` at O `3942` and `3951`. These are unsigned packages. No
production signer identity or signer-set equality is accepted. Individual
HAP/APP archive SHA-256 values are not exposed by the inspected primary log
or OHOS check-run output (`summary/text/title=null`); no archive digest is
invented or replaced with an envelope digest. Closing that visibility gap
requires a hosted text export of this exact run/attempt's checksum receipt.

This receipt does not accept OS URI grant/revoke, cross-UID URI readability,
monotonic clock behavior, caller-token scalar/overwrite, shared receiver or
adapter reachability, Java runtime execution on OHOS, Next UID API29/actual
16 KiB x86_64 execution, release verifier/promotion, central signing, or final
main delivery. Those remain separate gates. Dedicated Core source acceptance
does not advance the product Core pin or advertise new OHOS actions.

## 5. Primary evidence coordinates and edit boundary

All relative API endpoints below are read-only GETs under
`https://api.github.com/repos/azurekiln2333/qflistudio-java/`.
Log locators count newline-split `actions/jobs/{id}/logs` responses from 1;
this receipt retains curated facts, not raw downloaded log/artifact files.

- **[R]** `actions/runs/{47367560343,47367560240,47367560258}` and each
  `actions/runs/{id}/attempts/1`.
- **[J]** Each cited run's `jobs?per_page=100` and
  `attempts/1/jobs?per_page=100`; step results for jobs listed in section 1.
- **[K]** `commits/be84c20750de8a3627725ee374be3c30d9a35dcf/check-runs?per_page=100`
  and `check-runs/145161788603`.
- **[O]** `actions/jobs/145161788603/logs`,
  [OHOS job](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47367560343/job/145161788603).
- **[S]** `actions/jobs/145161393931/logs`,
  [Cloud source job](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47367560240/job/145161393931).
- **[I]** `actions/jobs/145161386489/logs`,
  [Interop job](https://github.com/azurekiln2333/qflistudio-java/actions/runs/47367560258/job/145161386489).
- **[M]** `git/commits/f592f0830babdc7477158e4b32e9f07278aef90c` and
  `git/commits/be84c20750de8a3627725ee374be3c30d9a35dcf`.
- **[A]** Each cited run's `artifacts?per_page=100`. Interop has
  `total_count=0`. No artifact `/zip` payload was requested.
- **[P]** `contents/tools/ci_app_package.py` at the exact head query below,
  blob `12da9412d23de4f28935d7ea3d68705f826661ad`.
- **[C]** `contents/toolchain/capabilities.json`, blob
  `1143a09e68e7d18f334db7a84a6919830504a52d`.
- **[D]** `contents/tools/ci_ohos_sdk_ports.py`, blob
  `706ed01905e97771576d8ef0c96b46a0e0e1fa3f`.
- **[T]** `contents/tools/ci_ohos_sdk_ports_tests.py`, blob
  `0b125b488cb8d5cca1d5da8299d40b5e9dc0d395`.
- The pinned workflow was read through `contents/.github/workflows/app-package.yml`,
  blob `c1a47234930aedb0f94ad97e0909f1583c0924fd`. Every contents read above
  used `?ref=be84c20750de8a3627725ee374be3c30d9a35dcf`.

Only `.trellis/tasks/12-03-cross-app-toolchains/research/ohos-capability-sdk-hosted.md`
is an authored candidate edit. No Git writes, task-state changes, source/workflow
edits, local validation/build/tests/syntax checks, dependency/SDK installation,
artifact/SDK downloads or WSL operations were performed. Peer files and
`icon/` were preserved. Receipt frozen for coordinator review.
