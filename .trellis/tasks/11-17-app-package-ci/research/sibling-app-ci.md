# Research: sibling application-package CI recipes (qfli_lua, qfli_dart)

- **Query**: Extract the exact, working GitHub Actions recipes that sibling projects use to build installable packages for Android, iOS, OHOS, Linux, Windows, macOS, so `qfli_java` can reuse them.
- **Scope**: internal (sibling repositories under `D:\MyNewProjects\`) plus a few anonymous GitHub API reads
- **Date**: 2026-11-17
- **Status of this file**: written incrementally. Sections are appended as they are verified. A section that is missing was not reached.

Source legend: `LUA` = `D:\MyNewProjects\qfli_lua`, `DART` = `D:\MyNewProjects\qfli_dart`. Every claim carries `path:line` from the working tree on 2026-11-17. Section G records whether each working-tree file equals the committed and pushed version.

---

## A. Flutter SDK provisioning (`LUA/tools/ci_app_build.py setup-flutter`)

### Pins

| Item | Value | Source |
|---|---|---|
| Git URL | `https://gitcode.com/CPF-Flutter/flutter_flutter.git` | `LUA/tools/ci_app_build.py:25` |
| Tag | `3.41.9+ohos-1.0.2` | `LUA/tools/ci_app_build.py:26` |
| Framework commit | `62357a93d653bf844f730bb1f4b7cc9e2139d14e` | `LUA/tools/ci_app_build.py:27` |
| Tooling override commit (`code_assets`, `hooks_runner`) | `9d2eaf45940e5042637b3387b18292ed39223a4a` | `LUA/tools/ci_app_build.py:28` |
| Engine commit (`bin/internal/engine.version`) | `42d3d75a56efe1a2e9902f52dc8006099c45d937` | `LUA/tools/ci_app_build.py:29`, `:207` |
| OHOS engine commit (`engine.ohos.version`, `engine.ohos.har.version`) | `4cbeea6a36f7aea39a60f2c5d57b1ffd84bfd106` | `LUA/tools/ci_app_build.py:30`, `:208-209` |
| Expected Dart SDK | version string starts with `3.11.5` | `LUA/tools/ci_app_build.py:194` |
| SDK directory | `--flutter-root`, default `$QFLI_FLUTTER_ROOT`, else `$RUNNER_TEMP/qfli-flutter-oh` | `LUA/tools/ci_app_build.py:663-664` |

One SDK serves all eight matrix rows (windows, linux, macos arm64, macos x86_64, android, ios, ohos, web): the step "Bootstrap the pinned Flutter-OH SDK" has no `if:` (`LUA/.github/workflows/apps.yml:116-117`).

### Clone method (no `git clone`; init + shallow tag fetch)

`LUA/tools/ci_app_build.py:169-188` and `:202-206`:

```python
def checkout_flutter_release(sdk, reports):
    tag_ref = "refs/tags/" + FLUTTER_TAG
    for attempt in range(3):
        try:
            # Flutter derives its public SDK version from the retained release tag.
            # Fetching only into FETCH_HEAD preserves the commit but loses that version.
            run(["git", "fetch", "--depth", "1", "origin", f"{tag_ref}:{tag_ref}"],
                reports / f"sdk-fetch-{attempt + 1}.log", cwd=sdk, timeout=900)
            break
        except (RuntimeError, subprocess.TimeoutExpired):
            if attempt == 2:
                raise
            time.sleep(5)
    tagged_commit = run(["git", "rev-parse", tag_ref + "^{commit}"],
                        reports / "sdk-tag-commit.log", cwd=sdk).strip()
    if tagged_commit != FLUTTER_COMMIT:
        raise RuntimeError("Flutter tag no longer matches the pinned commit")
    run(["git", "checkout", "--detach", tag_ref], reports / "sdk-checkout.log", cwd=sdk)
    if git_head(sdk) != FLUTTER_COMMIT:
        raise RuntimeError("Flutter checkout differs from the verified release tag")
```

```python
    if not (sdk / ".git").exists():
        run(["git", "init", sdk], reports / "sdk-init.log")
        run(["git", "remote", "add", "origin", FLUTTER_REPOSITORY],
            reports / "sdk-remote.log", cwd=sdk)
    checkout_flutter_release(sdk, reports)
```

- Depth: `--depth 1`. Three attempts, 900 s timeout each, 5 s pause (`:171-181`).
- Commit verification happens twice: the tag's peeled commit (`:182-185`) and `HEAD` after checkout (`:187-188`).
- **Shallow-clone version-tag problem**: solved by the refspec `refs/tags/<tag>:refs/tags/<tag>`, which creates the local tag. The comment at `:173-174` states that fetching only into `FETCH_HEAD` keeps the commit but loses the version. The result is then asserted: `flutter --version --machine` must report `frameworkVersion == "3.41.9+ohos-1.0.2"` and `frameworkRevision == FLUTTER_COMMIT` (`:191-195`, `:225-227`).
- Engine identity is asserted from three files under `bin/internal/` before any Flutter command runs (`:207-211`).

### Patch applied to the SDK after checkout

One file is written into the SDK: `packages/flutter_tools/pubspec_overrides.yaml` (`LUA/tools/ci_app_build.py:212-218`):

```python
    overrides = "dependency_overrides:\n"
    for package in ("code_assets", "hooks_runner"):
        overrides += (f"  {package}:\n    git:\n"
                      "      url: https://gitcode.com/openharmony-sig/fluttertpc_dart_native\n"
                      f"      path: pkgs/{package}\n      ref: {TOOLING_COMMIT}\n")
    (sdk / "packages/flutter_tools/pubspec_overrides.yaml").write_text(overrides, encoding="utf-8")
```

After `precache`, the helper reads `<sdk>/pubspec.lock` and `<sdk>/packages/flutter_tools/pubspec.lock` and fails unless both packages show `resolved-ref: 9d2eaf45…` (`:235-246`).

### Environment variables

- Set at job level in the workflow (`LUA/.github/workflows/apps.yml:69-76`) and again inside the helper for every Flutter subprocess (`LUA/tools/ci_app_build.py:117-126`):

| Variable | Value |
|---|---|
| `FLUTTER_STORAGE_BASE_URL` | `https://storage.googleapis.com` |
| `FLUTTER_OHOS_STORAGE_BASE_URL` | `https://flutter-ohos.obs.cn-south-1.myhuaweicloud.com` |
| `PUB_HOSTED_URL` | `https://pub.dev` |
| `FLUTTER_SUPPRESS_ANALYTICS` | `true` |
| `CI` | `true` (helper only, `:124`) |
| `PYTHONUTF8` | `1` (workflow only, `apps.yml:76`) |
| `QFLI_PLATFORM`, `QFLI_ARCH` | from the matrix (`apps.yml:70-71`) |

- Exported to later steps through `GITHUB_ENV` / `GITHUB_PATH` (`:129-141`, `:220`): `QFLI_FLUTTER_ROOT=<sdk>` and `<sdk>/bin` prepended to `PATH`.
- `FLUTTER_ROOT` is **not** set anywhere in `ci_app_build.py` (grep for `FLUTTER_ROOT` matches only `QFLI_FLUTTER_ROOT`).

### Flutter commands run during setup (in order)

| # | Command | Source |
|---|---|---|
| 1 | `flutter config --no-analytics --enable-ohos` (OHOS row) or `flutter config --no-analytics --no-enable-ohos` (every other row) | `:223-224` |
| 2 | `flutter --version --machine` (parsed as JSON and validated) | `:225-227` |
| 3 | `flutter config --enable-windows-desktop` / `--enable-linux-desktop` / `--enable-macos-desktop` / `--enable-web` (only those four platforms) | `:229-232` |
| 4 | `flutter config --list` | `:233` |
| 5 | `flutter precache --<platform>` (for example `--android`, `--ios`, `--ohos`, `--linux`) | `:234` |

- No `flutter doctor` call exists in `ci_app_build.py` (grep for `doctor`: no match).
- Reason for `--no-enable-ohos` on non-OHOS rows, quoted from `:221-222`: "Pub get regenerates every enabled platform. Do not require an OHOS SDK in a non-OHOS job merely because this application contains an ohos directory."

---

## B. OHOS toolchain

### B1. `LUA/tools/ci_app_build.py setup-ohos` (third-party GitHub release mirror, public)

| Item | Value | Source |
|---|---|---|
| Release | `26.0.0.821` | `LUA/tools/ci_app_build.py:31` |
| Base URL | `https://github.com/ErBWs/ohos-sdk/releases/download/26.0.0.821` | `:262` |
| Files | `ohos-sdk-linux-amd64.tar.gz.aa`, `ohos-sdk-linux-amd64.tar.gz.ab` (split archive) | `:261`, `:264-265` |
| SHA-256 part `aa` | `4321eb328558169e9531594139910a42b1c88057fb09f852be85ff2487e6adbc` | `:34` |
| SHA-256 part `ab` | `26e9ae251e761fbc9ec4e7ad780b5b291130e7824af2324167530941e11ad592` | `:35` |
| SHA-256 combined `ohos-sdk-linux-amd64.tar.gz` | `0cbdf7ac5c1be1e42694d448ffaee0c0be0ba9a948197e2bc5b61ca5bdc481f2` | `:32`, `:273` |
| Archive size | not recorded in `ci_app_build.py` (see section F/H for notes, if any) | — |
| Public or secret | public URL, no repository variable or secret. The manifest labels it `"provenance": "third_party_repackaged_mirror"` | `:262`, `:288-289` |
| API level | `sdk/default/sdk-pkg.json` → `data.apiVersion` must equal `"26"` | `:249-252`, `:279-281` |
| Destination | `$RUNNER_TEMP/qfli-harmonyos-sdk/command-line-tools` | `:259`, `:278` |

Download, verify, unpack (`LUA/tools/ci_app_build.py:263-277`):

```python
    with archive.open("wb") as combined:
        for part, expected in OHOS_PARTS.items():
            target = archive.with_name(archive.name + "." + part)
            run(["curl", "--fail", "--location", "--retry", "3", "--max-time", "1800",
                 base + "/" + target.name, "-o", target], reports / f"ohos-download-{part}.log")
            if digest(target) != expected:
                raise RuntimeError(f"OHOS SDK checksum mismatch: part {part}")
            with target.open("rb") as stream:
                shutil.copyfileobj(stream, combined, 1024 * 1024)
            target.unlink()
    if digest(archive) != OHOS_SDK_SHA256:
        raise RuntimeError("Combined OHOS SDK checksum mismatch")
    with tarfile.open(archive, "r:gz") as package:
        package.extractall(sdk_dir, filter="data")
    archive.unlink()
```

Environment exported (`LUA/tools/ci_app_build.py:283-287`):

```python
    publish_environment({"HOS_SDK_HOME": tools / "sdk", "DEVECO_SDK_HOME": tools / "sdk",
                         "DEVECO_NODE_HOME": tools / "tool/node"},
                        [tools / "bin", tools / "tool/node/bin"])
    run([tools / "bin/ohpm", "--version"], reports / "ohpm-version.log")
    run([tools / "bin/hvigorw", "--version"], reports / "hvigor-version.log")
```

- Exported: `HOS_SDK_HOME`, `DEVECO_SDK_HOME` (both `<tools>/sdk`), `DEVECO_NODE_HOME` (`<tools>/tool/node`).
- `PATH` gets `<tools>/bin` (holds `ohpm`, `hvigorw`) and `<tools>/tool/node/bin` (holds `node`).
- **Not** exported by this helper: `OHOS_SDK_HOME`, `OHOS_BASE_SDK_HOME`, `NODE_HOME`.
- Workflow prerequisites for the OHOS row: Temurin Java 17 (`LUA/.github/workflows/apps.yml:104-109`) and `python -m pip install --disable-pip-version-check json5==0.12.1` (`apps.yml:110-112`).

### B2. Signing removal ("sanitize") in qfli_lua

`LUA/tools/ci_app_build.py:297-318`, called at the start of `build` for the OHOS row (`:587-588`):

```python
def unsigned_ohos_profile():
    """Change only a clean ephemeral Actions checkout, never a developer profile."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Unsigned OHOS profile generation requires a GitHub Actions checkout")
    status = subprocess.check_output(["git", "status", "--porcelain", "--", "ohos/build-profile.json5"],
                                     cwd=ROOT, text=True)
    if status.strip():
        raise RuntimeError("Refusing to overwrite a modified OHOS build profile")
    import json5
    path = ROOT / "ohos/build-profile.json5"
    profile = json5.loads(path.read_text(encoding="utf-8"))
    app = profile["app"]
    app["signingConfigs"] = []
    for product in app["products"]:
        product.pop("signingConfig", None)
        if (product.get("targetSdkVersion") != "6.1.1(24)"
                or product.get("compatibleSdkVersion") != "5.1.0(18)"):
            raise RuntimeError("Unexpected OHOS SDK targets; review instead of silently changing them")
        # Hvigor selects the verified API26 SDK bundled with the command-line
        # tools. An explicit numeric API conflicts with its DevEco version check.
        product.pop("compileSdkVersion", None)
    path.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
```

- It empties `app.signingConfigs`, removes each product's `signingConfig`, removes each product's `compileSdkVersion`, and rewrites the file as plain JSON.
- It hard-codes this project's expected `targetSdkVersion` `6.1.1(24)` and `compatibleSdkVersion` `5.1.0(18)` and fails on any other value (`:312-314`). Those two literals are qfli_lua-specific.
- It refuses to run outside GitHub Actions and refuses a locally modified profile (`:299-304`).

(B3, the qfli_dart OHOS bootstrap, follows below once read.)

### B3. `DART/tool/ci/ohos_build.py bootstrap` (Huawei CDN URL from a lock file, overridable by repository variables)

Lock file `DART/tool/ci/ohos-command-line-tools.lock.json:1-8` (complete content):

| Field | Value |
|---|---|
| `version` | `26.0.0.821` |
| `url` | `https://contentcenter-vali-drcn.dbankcdn.cn/pvt_2/DeveloperAlliance_package_901_9/d1/v3/PCx_dpJhQG63WXNUPT30vg/commandline-tools-linux-x64-26.0.0.821.zip?HW-CC-KV=V1&HW-CC-Date=20260911T194309Z&HW-CC-Expire=315360000&HW-CC-Sign=3DB31575DB2B7D734B702811DD4737C04CB4CEE100F2FA0B421E49F258DF7850` |
| `sha256` | `58da7359019e9360a8bb82da0cd1d3b3b26fedc338379f257849f2162e3ac1fc` |
| `sizeBytes` | `2347882285` (about 2.19 GiB) |
| `expectedApiVersion` | `26` |
| `sourceReference` | `https://github.com/apap6628114/lnga_harmony/blob/233f20b5654486a96f6b5657fe3bd9d7e19e8578/.github/workflows/build-hap.yml` |

- The URL is committed in the lock file, so it is public (no secret). It is a signed Huawei CDN link: the query carries `HW-CC-Date=20260911T194309Z` and `HW-CC-Expire=315360000` (315360000 s = 3650 days). The lock file itself does not state what happens after expiry. The download error text mentions expiry: "Check the supplied URL and its expiry." (`DART/tool/ci/ohos_build.py:159`).
- Source selection (`DART/tool/ci/ohos_build.py:127-144`): if both env vars `OHOS_COMMAND_LINE_TOOLS_URL` and `OHOS_COMMAND_LINE_TOOLS_SHA256` are set, they replace the lock file. If only one is set, the helper fails. The URL must be HTTPS without embedded credentials. The digest must match `[0-9a-f]{64}`.
- Where the override comes from: repository **variables** (not secrets) `vars.OHOS_COMMAND_LINE_TOOLS_URL` / `vars.OHOS_COMMAND_LINE_TOOLS_SHA256` at job level (`DART/.github/workflows/ohos-build.yml:39-40`), and `workflow_dispatch` inputs `command_line_tools_url` / `command_line_tools_sha256` that take precedence when either is non-empty (`ohos-build.yml:5-13`, `:53-62`). Whether those repository variables are set on GitHub is unknown from the files.
- Download: Python `urllib.request.urlopen(request, timeout=120)` with header `User-Agent: qfli-dart-github-actions`, streamed to `$RUNNER_TEMP/ohos-command-line-tools.archive`. No retry loop (`ohos_build.py:152-159`).
- Verification: whole-file SHA-256 (`:160-161`), then `expectedApiVersion` against `sdk-pkg.json` `data.apiVersion` (`:164-165`).
- Unpack (`ohos_build.py:57-88`): ZIP or TAR. The ZIP branch is hand-written: it rejects absolute paths, `..` and backslashes, restores Unix modes from `external_attr >> 16`, and recreates symbolic links after all files are written. The TAR branch uses `extractall(output, filter="data")`. Destination: `$RUNNER_TEMP/ohos-command-line-tools`.
- Toolchain discovery (`ohos_build.py:91-124`): finds exactly one `sdk-pkg.json` (at most 6 path parts deep) whose directory has `openharmony/toolchains/hdc` and whose API is at least 24. `sdk_root` is the parent of that directory. It needs `tool/node/bin/node` or `tools/node/bin/node`, plus `ohpm/bin/ohpm` and `hvigor/bin/hvigorw` in the archive root or in the tools directory. If the archive root also has `bin/ohpm` and `bin/hvigorw` wrappers, those wrappers are used.
- `tool` vs `tools` alias (`ohos_build.py:166-172`), quoted comment: "The pinned Flutter OHOS release looks for tool/node on Linux. The official setup guide also documents tools/node. Keep the extracted SDK untouched except for this directory alias when the archive uses the latter layout." The helper creates a `tool -> tools` symlink in that case.

Environment exported (`DART/tool/ci/ohos_build.py:173-179`):

```python
    with Path(os.environ["GITHUB_ENV"]).open("a", encoding="utf-8") as env:
        env.write(f"DEVECO_SDK_HOME={sdk}\n")
        env.write(f"HOS_SDK_HOME={sdk}\n")
        env.write(f"DEVECO_NODE_HOME={executables['node'].parents[1]}\n")
    with Path(os.environ["GITHUB_PATH"]).open("a", encoding="utf-8") as paths:
        for directory in dict.fromkeys(path.parent for path in executables.values()):
            paths.write(f"{directory}\n")
```

- Exported: `DEVECO_SDK_HOME`, `HOS_SDK_HOME` (both the `sdk` directory that contains `default/`), `DEVECO_NODE_HOME` (the node root, two levels above `bin/node`).
- `PATH` gets the directories that contain `node`, `ohpm`, `hvigorw`.
- **Not** exported: `OHOS_SDK_HOME`, `OHOS_BASE_SDK_HOME`, `NODE_HOME`. Neither sibling sets these three.
- The workflow then passes the SDK to Flutter explicitly: `flutter config --no-analytics --ohos-sdk "$DEVECO_SDK_HOME"` (`DART/.github/workflows/ohos-build.yml:88`). qfli_lua does not pass `--ohos-sdk`; it uses `--enable-ohos` and relies on the env vars (`LUA/tools/ci_app_build.py:223-224`).
- Java for the OHOS job in qfli_dart: the runner's preinstalled Java 21 through `$JAVA_HOME_21_X64` (`ohos-build.yml:63-69`). No `actions/setup-java`. qfli_lua uses Temurin 17 through `actions/setup-java` (`LUA/.github/workflows/apps.yml:104-109`).

### B4. Signing removal ("sanitize") in qfli_dart

`DART/tool/ci/ohos_build.py:43-54`, run as the first step after checkout (`DART/.github/workflows/ohos-build.yml:50-51`):

```python
def sanitize_profile(profile: Path) -> None:
    document = json.loads(profile.read_text(encoding="utf-8"))
    document["app"]["signingConfigs"] = []
    for product in document["app"]["products"]:
        product.pop("signingConfig", None)
    profile.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def sanitize() -> None:
    require_ci()
    sanitize_profile(PROJECT / "ohos/build-profile.json5")
    print("Removed signing configuration from the disposable CI project copy.")
```

- It parses the profile with the standard-library `json` module, not `json5`. That only works when `ohos/build-profile.json5` is strict JSON (no comments, no trailing commas, quoted keys). qfli_lua parses with the third-party `json5==0.12.1` package instead (`LUA/tools/ci_app_build.py:305-307`, `LUA/.github/workflows/apps.yml:112`).
- It does not remove `compileSdkVersion` and does not check SDK target values. qfli_lua does both (section B2).
- `require_ci()` (`ohos_build.py:34-40`) fails unless `GITHUB_ACTIONS == "true"` and the project lies inside `GITHUB_WORKSPACE`.

### B5. Two OHOS sources side by side

| Aspect | qfli_lua | qfli_dart |
|---|---|---|
| Host | GitHub release of `ErBWs/ohos-sdk` (third-party repackaged mirror) | Huawei CDN `contentcenter-vali-drcn.dbankcdn.cn` (signed link, official archive name) |
| Format | `tar.gz` split in two parts `.aa` + `.ab` | one `.zip`, 2 347 882 285 bytes |
| Version | `26.0.0.821` | `26.0.0.821` |
| API | 26 | 26 |
| Digest | per part + combined SHA-256 | whole-file SHA-256 |
| Download tool | `curl --fail --location --retry 3 --max-time 1800` | Python `urllib`, timeout 120 s, no retry |
| Override | none | repository variables or dispatch inputs |
| Layout after unpack | `command-line-tools/{bin,sdk,tool/node}` | discovered by search |
