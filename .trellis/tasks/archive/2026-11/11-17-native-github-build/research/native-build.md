# Native GitHub build research

Date: 2026-11-17. Read-only repository and network inspection by github_plan.
No implementation file was modified.

## Existing build contracts

- Android: `native/openjdk/android/build.sh`.
- OHOS: `native/openjdk/ohos/build.sh`.
- Shared staging: `native/openjdk/stage.ps1`.
- Android packaging reads `native/build/android/jniLibs` and
  `native/build/android/assets` directly.
- OHOS staging also copies SOs into `ohos/entry/libs/ABI` and JDK JSON/ZIP
  into `ohos/entry/src/main/resources/rawfile`.
- All generated trees/assets are ignored by Git.
- Both recipes pin OpenJDK 17.0.20 source SHA-256
  `ba3ac4b9d7f2c050f46ddcec39b4258660a3f09836f5a71617fd3f7311d06c0b`.
- Both use Termux commit `d0f94da1e578a0c9550a84d408bc8ed0003882ec`.
- No tracked `.github` workflow was present at initial inspection.
- GitHub remote is `https://github.com/azurekiln2333/qflistudio-java.git`.

## Linux build environment

Use Ubuntu 24.04 x86_64, a Linux filesystem work directory, and a distinct
work directory per platform/ABI. Install:

```bash
sudo apt-get update
sudo apt-get install -y \
  clang-18 llvm-18 lld-18 build-essential autoconf file curl zip unzip \
  zlib1g-dev openjdk-17-jdk libcups2-dev libfontconfig1-dev libx11-dev
export PATH="/usr/lib/llvm-18/bin:$PATH"
```

The recipes invoke unversioned `clang`/`clang++` and require version 18.
Setting only CC/CXX would not satisfy their compiler discovery.
The recipes also use versioned `llvm-*-18` utilities.

Android requires NDK 27 target resources. The app pins 27.0.12077973.
Use Android sdkmanager to install `ndk;27.0.12077973`.
The scripts use the Linux host compiler plus the NDK sysroot and Clang 18
compiler-rt resources; they do not invoke the NDK compiler directly.

Example Android command:

```bash
bash native/openjdk/android/build.sh \
  --ndk-dir "$ANDROID_SDK_ROOT/ndk/27.0.12077973" \
  --boot-jdk /usr/lib/jvm/java-17-openjdk-amd64 \
  --abi arm64-v8a \
  --work-dir "$RUNNER_TEMP/openjdk-android-arm64" \
  --cache-dir "$RUNNER_TEMP/openjdk-downloads" \
  --jobs 4
```

For x86_64, use `--abi x86_64` and a separate work directory.
The image path is
`WORK/source/build/linux-aarch64-server-release/images/jdk` or
`WORK/source/build/linux-x86_64-server-release/images/jdk`.

## OHOS SDK candidate

Official downloadable archive:

- URL: https://repo.huaweicloud.com/openharmony/os/6.0-Release/ohos-sdk-windows_linux-public.tar.gz
- SHA file: https://repo.huaweicloud.com/openharmony/os/6.0-Release/ohos-sdk-windows_linux-public.tar.gz.sha256
- SHA-256 read from the official endpoint:
  `a315834ac133625efc912bd078f3e2b2550868d04aef1b5aa4f9679c8b3c9d8e`
- Content-Length: 2,487,576,829 bytes.
- A real streamed GET opened the gzip/tar and read these initial entries:
  `daily_build.log`, `linux`,
  `linux/ets-linux-x64-6.0.0.47-Beta1.zip`.
- curl User-Agent succeeded. Python's default urllib User-Agent returned 403
  for this large archive, so use curl.
- Official source at
  https://raw.githubusercontent.com/openharmony/build/OpenHarmony-6.0-Release/prebuilts_config.json
  names Clang 15.0.4 prebuilt resources.

Extract only the Linux native component ZIP, then unpack it. Check all
recipe prerequisites explicitly before compile:

```text
native/llvm/lib/clang/15.0.4/
native/llvm/include/c++/v1/
native/llvm/lib/aarch64-linux-ohos/
native/llvm/lib/x86_64-linux-ohos/
native/sysroot/usr/lib/aarch64-linux-ohos/libc.so
native/sysroot/usr/lib/x86_64-linux-ohos/libc.so
```

The full native component was not downloaded or unpacked locally during this
research. The official compiler manifest supports this candidate; CI must
verify the extracted component paths. This public SDK is a new input relative
to the local copied DevEco SDK, so a successful build would be new build
evidence, not an automatic repeat of earlier device validation.

Alternative official archives also returned HTTP 200 and supplied hashes:

| Release | SHA-256 |
| --- | --- |
| 5.0.0 | f06a2a8ae38a3cf01c583557f5a4bb1e6e3626df975599aa71f4a59e9af70ecc |
| 5.1.0 | 8c1f97df34812e45fa4f0e3275987b261e80622abb7c51392bb061f653451344 |

Their full contents were not inspected.

OHOS needs only cups, fontconfig, and X11 *headers* for headless configure.
The script copies exactly those three directories from `--header-dir`.
Ubuntu development packages can supply them in `/usr/include`; this avoids
running Android configure merely to get headers. It still compiles OHOS ALSA
and libffi and never imports Android binaries.

```bash
bash native/openjdk/ohos/build.sh \
  --sdk-dir "$RUNNER_TEMP/ohos-sdk/native" \
  --boot-jdk /usr/lib/jvm/java-17-openjdk-amd64 \
  --header-dir /usr/include \
  --arch aarch64 \
  --work-dir "$RUNNER_TEMP/openjdk-ohos-arm64" \
  --cache-dir "$RUNNER_TEMP/openjdk-downloads" \
  --jobs 4
```

Use `--arch x86_64` for the other ABI.
Image path: `WORK/source/build/ohos-ARCH-zero-release/images/jdk`.

## Fixed Android packages: current upstream failures

Checked every unique lock entry by HTTP HEAD. Both lock files contain 19
unique .deb files. All 19 exist in local `build/`; their SHA-256 values
match the committed locks. Total: 16,900,224 bytes (16.12 MiB).

| Package | aarch64 URL | x86_64 URL | Combined local bytes |
| --- | --- | --- | ---: |
| cups 2.4.19 | 404 | 404 | 10,367,596 |
| fontconfig 2.18.3 | 200 | 200 | 287,052 |
| alsa-lib 1.2.16.1 | 200 | 200 | 927,424 |
| libandroid-shmem 0.7 | 200 | 200 | 14,604 |
| libandroid-spawn 0.3 | 200 | 200 | 31,520 |
| libandroid-sysv-semaphore 0.1-1 | 200 | 200 | 7,108 |
| libiconv 1.19 | 404 | 404 | 1,127,076 |
| libx11 1.8.13-1 | 404 | 404 | 3,839,432 |
| libxrender 0.9.12-1 | 404 | 404 | 48,736 |
| xorgproto 2025.1 (all) | 404 | shared | 249,676 |

URLs use the exact lock-file paths below
`https://packages.termux.dev/apt/termux-main/pool/main/`.

A cold Android build currently fails. Do not silently replace versions or
hashes. A retained input release can preserve the validated old bytes.
Keep the download function's original SHA-256 checks even when using a
fallback release URL.

## Retained package source/license information

Read license metadata and source hashes from the exact pinned Termux commit.
Also inspected the original Debian package control/data archives without
extracting or modifying them.

| Package | Termux license metadata | Embedded notice found |
| --- | --- | --- |
| cups | Apache-2.0 | share/doc/cups/help/license.html |
| fontconfig | MIT | share/doc/fontconfig/copyright |
| alsa-lib | LGPL-2.1 | no standalone notice located |
| libandroid-shmem | BSD 3-Clause | share/doc/libandroid-shmem/copyright |
| libandroid-spawn | BSD 2-Clause | share/doc/libandroid-spawn/LICENSE |
| libandroid-sysv-semaphore | BSD 2-Clause | share/doc/libandroid-sysv-semaphore/copyright |
| libiconv | LGPL-2.1, GPL-3.0 | no standalone notice located |
| libx11 | MIT, X11 | share/doc/libx11/COPYING |
| xorgproto | MIT | many COPYING-* notices |
| libxrender | MIT | share/doc/libxrender/copyright |

For a retained input release, preserve original .deb notices. Include exact
Termux recipes/patches and corresponding source archives and licenses,
especially ALSA and libiconv, rather than uploading only binary packages.
This table records package metadata; it is not a complete legal review.

Pinned source details from the Termux recipes:

- ALSA source: https://github.com/alsa-project/alsa-lib/archive/refs/tags/v1.2.16.1.tar.gz
  SHA-256 `8df8253c6349cf309903c1dd7752efe783c1f456913c9d722bdb5731271c0988`.
  Local `build/alsa-lib-v1.2.16.1.tar.gz` exists but its hash was not checked
  in this research. This is distinct from the ALSA release tarball used by
  the OHOS build.
- libiconv source: https://mirrors.kernel.org/gnu/libiconv/libiconv-1.19.tar.gz
  SHA-256 `88dd96a8c0464eca144fc791ae60cd31cd8ee78321e67397e25fc095c4a19aa6`.
- Exact Termux recipes:
  `https://raw.githubusercontent.com/termux/termux-packages/d0f94da1e578a0c9550a84d408bc8ed0003882ec/packages/PACKAGE/build.sh`.

## Artifact choices and staging

A JDK image has `bin/java`, `bin/javac`, other tools, `lib/modules`,
native SOs, configuration, legal notices, and source/debug extras.
The cross-compiled launchers cannot be executed on the Ubuntu host.

Export a portable runtime image with all symlinks and hardlinks dereferenced.
Keep legal notices. Omit debug information and lib/src.zip only if the artifact
is explicitly described as a runtime image rather than a complete build tree:

```bash
tar --dereference --hard-dereference \
  --exclude='*.debuginfo' --exclude='./lib/src.zip' \
  -czf "openjdk-PLATFORM-ABI-image.tar.gz" -C "$image" .
mkdir -p "$RUNNER_TEMP/staged-image"
tar -xzf "openjdk-PLATFORM-ABI-image.tar.gz" -C "$RUNNER_TEMP/staged-image"
pwsh -NoProfile -File native/openjdk/stage.ps1 \
  -Platform PLATFORM -Abi ABI -Image "$RUNNER_TEMP/staged-image"
```

The portable mirror matters because staging traverses legal directories.
PowerShell does not traverse symlinked directories by default, and Windows
cannot reliably consume WSL legal symlinks.

Staged app inputs per ABI:

- `native/build/PLATFORM/jniLibs/ABI/*.so`
- `native/build/PLATFORM/assets/jdk-ABI.zip`
- `native/build/PLATFORM/assets/jdk-ABI.json`

The ZIP contains Java modules/configuration/legal data and layout.json.
The JSON contains the content ID and native library layout.
Android staging checks ABI and 16 KiB LOAD alignment/congruence on native
files and checks its six mandatory dependency libraries.

Recommended unique artifact names are platform + ABI + commit.
Archive staged inputs with repo-relative paths so extraction at the repo root
restores the layout expected by app packaging. Include the OHOS mirror paths
if delivering directly usable OHOS app inputs. Alternatively deliver the
runtime image plus the existing stage command, which reconstructs both
locations.

Also upload SHA256SUMS and provenance (commit, platform, ABI, compiler,
source/SDK hashes). Upload logs/configure output on failure.
Do not upload the huge work tree, object files, or SDK.

A completed native workflow produces reusable native inputs. It does not
produce APK/HAP unless explicit app build jobs are added. It does not establish
physical ARM64 execution or API 28 acceptance.

