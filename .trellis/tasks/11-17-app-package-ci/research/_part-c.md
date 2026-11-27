
---

## C. Per-platform build commands

Two different SDK strategies exist. Keep them apart when copying.

- **qfli_lua**: one Flutter-OH fork SDK (`3.41.9+ohos-1.0.2`) builds every row, including Android, iOS, Linux, Windows, macOS (`LUA/.github/workflows/apps.yml:116-117`, matrix `:57-64`).
- **qfli_dart**: standard `flutter/flutter` at `00b0c91f06209d9e4a41f71b7a512d6eb3b9c694` (3.41.9) for Android, Windows, Linux, macOS, iOS (`DART/.github/workflows/application-build.yml:54-64`, `DART/.github/workflows/apple-build.yml:62-79`, `:216-232`). The Flutter-OH fork is used only in the OHOS workflow (`DART/.github/workflows/ohos-build.yml:41-42`, `:77-84`). Standard Flutter needs the shared core patched first (section H).

### C1. qfli_lua (`apps.yml` + `ci_app_build.py build`)

The command table in code (`LUA/tools/ci_app_build.py:595`, `:610-615`):

```python
    run([flutter(args), "pub", "get"], reports / "pub-get.log", env=build_env)
    ...
    common = ["--release", "--target", "lib/main.dart", "--no-pub"]
    commands = {"android": [["apk", *common, "--split-per-abi"], ["appbundle", *common]],
                "ios": [["ios", *common, "--no-codesign"]],
                "ohos": [["hap", *common, "--no-codesign", "--target-platform", "ohos-arm64"]]}
    for command in commands.get(args.platform, [[args.platform, *common]]):
        run([flutter(args), "build", *command], reports / f"build-{command[0]}.log", env=build_env)
```

| Platform | Runner (`apps.yml`) | Exact command | Extra tools | Output that is packaged (`ci_app_build.py`) |
|---|---|---|---|---|
| android | `ubuntu-24.04` (`:61`) | `flutter build apk --release --target lib/main.dart --no-pub --split-per-abi` then `flutter build appbundle --release --target lib/main.dart --no-pub` | Temurin Java 17 via `actions/setup-java` (`:104-109`). Android SDK of the runner image (`ANDROID_HOME` / `ANDROID_SDK_ROOT`, `ci_app_build.py:526`) | `build/app/outputs/flutter-apk/app-{arm64-v8a,armeabi-v7a,x86_64}-release.apk` and `build/app/outputs/bundle/release/app-release.aab` (`:522-535`) |
| ios | `macos-15-intel` (`:62`) | `flutter build ios --release --target lib/main.dart --no-pub --no-codesign` | none in the workflow | `build/ios/iphoneos/Runner.app` (`:557`) |
| ohos | `ubuntu-24.04` (`:63`) | `flutter build hap --release --target lib/main.dart --no-pub --no-codesign --target-platform ohos-arm64` | Temurin Java 17 (`:104-109`), `json5==0.12.1` (`:110-112`), OHOS SDK (`:113-115`) | `build/ohos/hap/entry-default-unsigned.hap`, fallback `ohos/entry/build/default/outputs/default/entry-default-unsigned.hap` (`:537-538`) |
| linux | `ubuntu-24.04` (`:58`) | `flutter build linux --release --target lib/main.dart --no-pub` | `sudo apt-get install -y clang cmake ninja-build pkg-config libgtk-3-dev libstdc++-12-dev` (`:99-103`) | `build/linux/x64/release/bundle` (`:556`) |
| windows | `windows-2025` (`:57`) | `flutter build windows --release --target lib/main.dart --no-pub` | MSYS2 UCRT64 with gcc/cmake/ninja/python, used only for a qfli_lua-specific native prerequisite (`:118-137`) | `build/windows/x64/runner/Release` (`:556`) |
| macos arm64 | `macos-26` (`:59`) | `flutter build macos --release --target lib/main.dart --no-pub` | none in the workflow | `build/macos/Build/Products/Release/QFLIScript.app` (`:557`) |
| macos x86_64 | `macos-15-intel` (`:60`) | same | none in the workflow | same |
| web | `ubuntu-24.04` (`:64`) | `flutter build web --release --target lib/main.dart --no-pub` (default branch of `:614`) | Chrome of the runner image for `flutter test --platform chrome` (`:607`) | `build/web` (`:545`) |

- macOS-only environment for the build (`LUA/tools/ci_app_build.py:591-594`): `FLUTTER_XCODE_ARCHS=<arm64|x86_64>`, `FLUTTER_XCODE_ONLY_ACTIVE_ARCH=YES`, `FLUTTER_XCODE_CODE_SIGN_IDENTITY=-`, `FLUTTER_XCODE_CODE_SIGN_STYLE=Manual`, `FLUTTER_XCODE_CODE_SIGNING_REQUIRED=YES`, `FLUTTER_XCODE_MACOSX_DEPLOYMENT_TARGET=11.0`.
- All shell steps run with `shell: bash` and `working-directory: qfli_lua` (`apps.yml:65-68`). Python is `3.13` via `actions/setup-python` (`apps.yml:90-92`).
- No step selects an Xcode version (`xcode-select`), installs CocoaPods, or runs `pod` in `apps.yml` (whole file read, 153 lines). The research note for qfli_lua records: "No Podfile or Swift package references are currently checked in." (`LUA/.trellis/tasks/archive/2026-11/11-17-app-github-actions/research/app-platforms.md:56`).
- Job timeout is 90 minutes, with `fail-fast: false` (`apps.yml:52-54`).

### C2. qfli_dart

| Platform | Workflow, runner | Exact command | Extra tools | Output |
|---|---|---|---|---|
| android arm64-v8a | `application-build.yml`, `ubuntu-24.04` (`:32`) | `flutter build apk --release --no-pub --target-platform "android-$CI_ARCH"`, which expands to `android-arm64` (`:100`) | no Java step in this workflow (runner default). qfli_dart-specific native SDK staging (`:85-91`) | `build/app/outputs/flutter-apk/app-release.apk` (`:120`) |
| android x86_64 | `application-build.yml`, `ubuntu-24.04` (`:33`) | same, expands to `android-x64` | same | same |
| windows x64 | `application-build.yml`, `windows-2022` (`:30`) | `flutter build windows --release --no-pub` (`:102`) | Inno Setup 6 preinstalled on the image (`DART/tool/ci/package_installer.py:101-109`) | `build/windows/x64/runner/Release` (`:131`) |
| linux x64 | `application-build.yml`, `ubuntu-24.04` (`:31`) | `flutter build linux --release --no-pub` (`:102`) | `sudo apt-get install -y clang cmake ninja-build pkg-config libgtk-3-dev libstdc++-12-dev` (`:65-69`). `dpkg-deb` and `dpkg-shlibdeps` from the image | `build/linux/x64/release/bundle` (`:138`) |
| macos arm64 | `apple-build.yml`, `macos-15` (`:32-34`) | `flutter build macos --release --no-pub` (`:126`) | none installed | `build/macos/Build/Products/Release/QFLIDartWing.app` (`:130`) |
| macos x64 | `apple-build.yml`, `macos-15-intel` (`:35-37`) | same | none installed | same |
| ios arm64 | `apple-build.yml`, `macos-15` (`:197`) | `flutter build ipa --release --no-codesign --no-pub` (`:234`) | none installed | `build/ios/archive/Runner.xcarchive` (`:238`) |
| ohos arm64 | `ohos-build.yml`, `ubuntu-24.04` (`:32`) | `flutter build hap --release --no-pub --no-codesign --target-platform ohos-arm64` and `flutter build app --release --no-pub --no-codesign --target-platform ohos-arm64` (`:96-97`) | runner Java 21 via `$JAVA_HOME_21_X64` (`:63-69`). Step env `JAVA_TOOL_OPTIONS: -Xms32m -Xmx1536m -XX:+UseSerialGC` (`:92-93`) | `build/ohos/hap/entry-default-unsigned.hap`, `build/ohos/app/ohos-default-unsigned.app` (`DART/tool/ci/ohos_build.py:203-204`) |

- macOS job env in qfli_dart (`apple-build.yml:42-48`): `FLUTTER_XCODE_ARCHS=<arm64|x86_64>`, `FLUTTER_XCODE_ONLY_ACTIVE_ARCH: 'YES'`, `FLUTTER_XCODE_CODE_SIGN_IDENTITY: '-'`, `FLUTTER_XCODE_CODE_SIGN_STYLE: Manual`, `FLUTTER_XCODE_DEVELOPMENT_TEAM: ''`. It does not set `FLUTTER_XCODE_CODE_SIGNING_REQUIRED`.
- Standard Flutter bootstrap in qfli_dart (`application-build.yml:54-64`):

```yaml
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          repository: flutter/flutter
          ref: 00b0c91f06209d9e4a41f71b7a512d6eb3b9c694 # 3.41.9
          path: flutter
          persist-credentials: false
      - name: Bootstrap the pinned Flutter toolchain
        run: |
          git -C ../flutter tag 3.41.9 00b0c91f06209d9e4a41f71b7a512d6eb3b9c694
          echo "$GITHUB_WORKSPACE/flutter/bin" >> "$GITHUB_PATH"
          ../flutter/bin/flutter --version
```

  The local `git tag 3.41.9 <sha>` gives the shallow checkout a version tag. This is how qfli_dart handles the version problem for standard Flutter.
- The Apple jobs add `flutter config --no-analytics` (plus `--enable-macos-desktop` on macOS), `flutter precache --macos` or `--ios`, and export `FLUTTER_ROOT=$GITHUB_WORKSPACE/flutter` in the macOS job only (`apple-build.yml:69-79`, `:223-232`).
- Flutter-OH bootstrap in the qfli_dart OHOS job (`ohos-build.yml:77-90`):

```yaml
          git clone --depth 1 --single-branch --branch "$FLUTTER_OHOS_TAG" \
            https://gitcode.com/CPF-Flutter/flutter_flutter.git ../flutter_ohos
          test "$(git -C ../flutter_ohos rev-parse HEAD)" = "$FLUTTER_OHOS_REVISION"
          echo "$GITHUB_WORKSPACE/flutter_ohos/bin" >> "$GITHUB_PATH"
          echo "FLUTTER_ROOT=$GITHUB_WORKSPACE/flutter_ohos" >> "$GITHUB_ENV"
      ...
          flutter config --no-analytics --ohos-sdk "$DEVECO_SDK_HOME"
          flutter --version --machine > "$RUNNER_TEMP/ohos-flutter-version.json"
          flutter pub get
```

  Same URL, tag (`3.41.9+ohos-1.0.2`) and commit (`62357a93…`) as qfli_lua (`ohos-build.yml:41-42`). This variant uses `git clone --depth 1 --single-branch --branch <tag>` and sets `FLUTTER_ROOT`. It does not write `pubspec_overrides.yaml`. It does not set `FLUTTER_STORAGE_BASE_URL`, `FLUTTER_OHOS_STORAGE_BASE_URL` or `PUB_HOSTED_URL` (none of the three appears in `ohos-build.yml`).
