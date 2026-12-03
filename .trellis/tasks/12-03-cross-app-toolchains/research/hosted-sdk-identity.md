# Pinned OHOS SDK identity declaration receipt

Observed on 2026-12-04 (local date). GitHub log time: 2026-12-03 20:39:41 UTC.

## Source and hosted result

- Java PR head: `f939bac506d65fe91ad2a9adb60b190714409c36`.
- Application packages run: `47194481820`, attempt 1.
- OHOS job: `144575648671`, completed success.
- The same run completed all six product package jobs successfully. Its separate
  Java Android extension job `144575648296` failed strict parsing of the older
  `apkanalyzer manifest print` output. This is not a fully green run.
- Evidence was read through the GitHub job log API; no artifact or SDK was
  downloaded locally.

The setup step restored release `26.0.0.821`, archive SHA-256
`0cbdf7ac5c1be1e42694d448ffaee0c0be0ba9a948197e2bc5b61ca5bdc481f2`.
The retained `ohos-sdk-identity-api.json` reports schema 1 and status `success`.
Metadata `default/sdk-pkg.json` has API 26, 322 bytes and SHA-256
`285eded3340dc45d56395792eea52cbc60cfb62cfcb7abed923a0505fac05724`.

## Actual packaged declaration bytes

All paths below are relative to `default/openharmony/ets/api`.

| Declaration | Bytes | Raw SHA-256 |
| --- | ---: | --- |
| `@ohos.app.ability.Want.d.ts` | 9237 | `01fe0cb09dec5add50713939b915c4170dd04ada26cd3614718f0591a687f1bc` |
| `@ohos.bundle.bundleManager.d.ts` | 77405 | `028179012ff719ab9468f0ea77ff5fbecc9d119fce0e62ac4227ac9198f70d83` |
| `bundleManager/BundleInfo.d.ts` | 15724 | `5985add501834928e4db59d01d0b90d8c31af6877b7f7da9863f361736c4e673` |
| `bundleManager/ApplicationInfo.d.ts` | 17470 | `5bcaf115d406116662aedc334ff6e256144ee8aeab302f395b3898970a26d1b0` |

The Want report captures dynamic `parameters?: Record<string, Object>` at line
161 and the system-assigned note at line 112. It records callerBundleName as
`string` at line 116, callerToken as `string` at line 122, and callerUid as
`number` across lines 123-124. The wrapped UID documentation was parsed from
the actual pinned archive.

The bundle manager report records default flag 0 at line 60, application flag
1 at line 70, the Promise self lookup at line 1011, callback overload at line
1027, and synchronous self lookup at line 1041. BundleInfo records `name:
string` at line 45, `versionCode: number` at line 65 and `appInfo:
ApplicationInfo` at line 106. ApplicationInfo records `accessTokenId: number`
at line 195 and `uid: number` at line 204.

## Evidence boundary

This closes the declaration-presence check for those bytes under the
checksum-pinned archive. It does not map the third-party archive to an upstream
source commit, establish actual device caller scalar types or reserved-field
overwrite, authenticate cross-device launches, or supply a Core S3 acceptance
receipt. Earlier official source declarations using `int`/`long` remain
separate source evidence. The product Core pin remains unchanged.
