# OHOS platform identity: held source receipt

Date: 2026-12-03. Task: `12-03-cross-app-toolchains`.

**Official sources identify the caller fields and installed-self lookup. Exact
correspondence to pinned SDK `26.0.0.821` and device behavior remain open.**
This receipt preserves completed research. It adds no implementation, wire
change, accepted Core pin, platform availability or device-pass claim.

## Immutable official sources

The SDK/framework rows below use the official `OpenHarmony-v7.0-Release` source
objects. That release label does not establish their inclusion in Java's pinned
third-party SDK package.

| Repository | Exact source commit |
| --- | --- |
| `openharmony/interface_sdk-js` | `3de42ffeecdcc26d28995e2503bac4b9ef757792` |
| `openharmony/ability_ability_base` | `ea1915e54e80e0502f35be874ffc753fc9426e3c` |
| `openharmony/ability_ability_runtime` | `299f916e4da2237e041ac49a9fc9f33824b2fdb6` |
| `openharmony/bundlemanager_bundle_framework` | `537bdea9ae5634a847db774fe00ba4d190cbcc65` |
| `openharmony/docs` | `f41b9345badd47c7ab0c263344cd7f4b5a549afb` |

## Caller fields: exact names and provenance

The system Want parameter names are:

- `ohos.aafwk.param.callerBundleName`
- `ohos.aafwk.param.callerUid`
- **`ohos.aafwk.param.callerToken`**, not `callerTokenId`

`callerToken` carries the caller's OS access-token identity. It is distinct from
the protocol's `sessionToken`. An app-defined `callerTokenId` extra has no
established reserved-field provenance in these sources.

| Exact official path | Finding |
| --- | --- |
| [`interface_sdk-js/api/@ohos.app.ability.Want.d.ts:130-161`][want-api] | Reserved values are system-assigned and rewritten during transfer. Caller bundle is documented as string, caller UID as number, caller token as string. App-agreed extras are a separate category. Token/UID fields cannot authenticate cross-device launches. |
| [`ability_ability_base/interfaces/kits/native/want/src/want.cpp:192-198`][want-constants] | Native reserved constants use the exact three names above. |
| [`ability_ability_runtime/services/abilitymgr/src/utils/update_caller_info_util.cpp:73-120`][caller-population] | The service obtains calling token/UID, removes supplied reserved values and sets actual values. It derives bundle identity from the caller ability record or bundle service. |
| [`ability_ability_runtime/services/abilitymgr/src/utils/update_caller_info_util.cpp:398-401`][bundle-replacement] | Bundle replacement removes the previous reserved value before setting the derived bundle name. |
| [`ability_ability_runtime/services/abilitymgr/src/ability_manager_service.cpp:2032-2051`][start-route] | UI launch routing invokes caller-info population before forwarding the ability request. |

These are framework-populated fields, unlike application-agreed extras such as
`callerBundle`. Authentication must use the actual delivered Want. Calling
`IPCSkeleton` inside an Ability lifecycle callback is not equivalent to the
framework service's earlier capture of the original caller.

### Documented string versus implemented integer

The Want declaration describes `callerToken` as **string** (`:143`). The reviewed
framework instead sets it from an **int32** (`update_caller_info_util.cpp:83-90`).
Its N-API wrapper converts integer WantParams to JS numeric properties:
[`frameworks/js/napi/inner/napi_common/napi_common_want.cpp:214-230,655-672,1139-1141`][want-wrapper].

Preserve this distinction. The pinned device's delivered scalar type is not
observed here. Do not stringify the entire Want or infer a new token grammar
from this discrepancy. No shared normalizer or wire value changed.

## Cold and warm foreground callbacks

At the exact SDK source commit, `api/@ohos.app.ability.UIAbility.d.ts:463,718`
declares `onCreate(want, launchParam)` and `onNewWant(want, launchParam)`.
Both APIs are marked as available since API 9 for dynamic ArkTS.

The reviewed framework wraps the delivered native Want and passes it to:

- `onCreate`: [`frameworks/native/ability/native/ability_runtime/js_ui_ability.cpp:513-577`][cold-want].
- `onNewWant`: [the same source at `:2059-2108`][warm-want].

Read the callback argument on each invocation. Cached cold-start `launchWant`
does not establish the caller of a later warm request. Source tracing establishes
these delivery interfaces, not actual cold/warm behavior on the pinned device.

## Installed self identity and version

The public import is `bundleManager` from `@kit.AbilityKit`
(`interface_sdk-js/kits/@kit.AbilityKit.d.ts:81,141`).

| Exact official path | Interface or returned fact |
| --- | --- |
| [`api/@ohos.bundle.bundleManager.d.ts:1635-1682`][self-api] | `getBundleInfoForSelf(flags)` returns a Promise of BundleInfo, available since API 9. `getBundleInfoForSelfSync(flags)` returns BundleInfo synchronously, available since API 10. Neither accepts a caller-selected bundle name. |
| `api/@ohos.bundle.bundleManager.d.ts:79-101` | `GET_BUNDLE_INFO_DEFAULT` requests base bundle information. `GET_BUNDLE_INFO_WITH_APPLICATION` additionally requests application information. |
| [`api/bundleManager/BundleInfo.d.ts:39-74,112-122`][bundle-info] | Returned `name` is the bundle name. `versionCode` is the installed bundle version code, not `versionName`. `appInfo` is supplied with the application-information flag. |
| [`api/bundleManager/ApplicationInfo.d.ts:216-238`][application-info] | Application information exposes `accessTokenId` and `uid`. |
| [`bundlemanager_bundle_framework/services/bundlemgr/src/bundle_data_mgr.cpp:3512-3548`][self-service] | The service resolves the requesting UID through `GetBundleNameAndIndex`, then reads stored InnerBundleInfo. This is a self-scoped service lookup, not a Want-supplied identity claim. |

The returned self tuple can supply bundle name, version code, UID and access-token
ID. Derive the required version string from the service-returned `versionCode`.
A caller extra, hard-coded source `app.json5` version or `versionName` is not the
installed-self result.

Official documentation corroborates the interfaces at the exact docs commit:
`zh-cn/application-dev/reference/apis-ability-kit/js-apis-app-ability-want.md:47`,
`zh-cn/application-dev/application-models/uiability-usage.md:172-240`,
`zh-cn/application-dev/reference/apis-ability-kit/js-apis-bundleManager.md:239-247,758-766`
and `zh-cn/application-dev/reference/apis-ability-kit/js-apis-bundleManager-bundleInfo.md:28-34`.

## Held gates

| Gate | Exact unresolved evidence and next check |
| --- | --- |
| Pinned SDK26 package provenance | The reviewed `ErBWs/ohos-sdk` release metadata identifies tag `26.0.0.821`, published `2026-09-02T03:01:18Z`, with `body=null`. It supplies no source-commit mapping. Obtain an official source mapping or inspect declarations/provenance from that exact pinned package on an authorized GitHub-hosted runner. No equivalence to the official source objects above is asserted. |
| Actual cold/warm population and scalar type | Establish same-device `onCreate` and `onNewWant` overwrite behavior with forged reserved extras, missing identity and real delivered types on the target runtime. Official source and injected host doubles do not establish device behavior. |
| Actual self lookup | Confirm the installed app's returned bundle/version/UID/token against its installed package on the target runtime. No runtime call occurred in this research. |

Core `009fbc3c23860780f9383a4c994fa95b3334b6b8` remains source-only. This receipt
changes neither its acceptance status nor Java's dependency pin.

Only this research document was written. No new research loop, source edit,
Git operation, local validation, build, test, lint, installation, SDK/artifact
download or WSL session ran for this persistence unit.

[want-api]: https://github.com/openharmony/interface_sdk-js/blob/3de42ffeecdcc26d28995e2503bac4b9ef757792/api/@ohos.app.ability.Want.d.ts#L130-L161
[want-constants]: https://github.com/openharmony/ability_ability_base/blob/ea1915e54e80e0502f35be874ffc753fc9426e3c/interfaces/kits/native/want/src/want.cpp#L192-L198
[caller-population]: https://github.com/openharmony/ability_ability_runtime/blob/299f916e4da2237e041ac49a9fc9f33824b2fdb6/services/abilitymgr/src/utils/update_caller_info_util.cpp#L73-L120
[bundle-replacement]: https://github.com/openharmony/ability_ability_runtime/blob/299f916e4da2237e041ac49a9fc9f33824b2fdb6/services/abilitymgr/src/utils/update_caller_info_util.cpp#L398-L401
[start-route]: https://github.com/openharmony/ability_ability_runtime/blob/299f916e4da2237e041ac49a9fc9f33824b2fdb6/services/abilitymgr/src/ability_manager_service.cpp#L2032-L2051
[want-wrapper]: https://github.com/openharmony/ability_ability_runtime/blob/299f916e4da2237e041ac49a9fc9f33824b2fdb6/frameworks/js/napi/inner/napi_common/napi_common_want.cpp#L214-L230
[cold-want]: https://github.com/openharmony/ability_ability_runtime/blob/299f916e4da2237e041ac49a9fc9f33824b2fdb6/frameworks/native/ability/native/ability_runtime/js_ui_ability.cpp#L513-L577
[warm-want]: https://github.com/openharmony/ability_ability_runtime/blob/299f916e4da2237e041ac49a9fc9f33824b2fdb6/frameworks/native/ability/native/ability_runtime/js_ui_ability.cpp#L2059-L2108
[self-api]: https://github.com/openharmony/interface_sdk-js/blob/3de42ffeecdcc26d28995e2503bac4b9ef757792/api/@ohos.bundle.bundleManager.d.ts#L1635-L1682
[bundle-info]: https://github.com/openharmony/interface_sdk-js/blob/3de42ffeecdcc26d28995e2503bac4b9ef757792/api/bundleManager/BundleInfo.d.ts#L39-L74
[application-info]: https://github.com/openharmony/interface_sdk-js/blob/3de42ffeecdcc26d28995e2503bac4b9ef757792/api/bundleManager/ApplicationInfo.d.ts#L216-L238
[self-service]: https://github.com/openharmony/bundlemanager_bundle_framework/blob/537bdea9ae5634a847db774fe00ba4d190cbcc65/services/bundlemgr/src/bundle_data_mgr.cpp#L3512-L3548
