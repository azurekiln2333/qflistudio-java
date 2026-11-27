# OHOS headless Xrender include repair

Run `43942616850` configured both OHOS targets successfully, then failed while
compiling `X11PMBlitLoops.c`, `X11Renderer.c`, and `X11SurfaceData.c` for
`libawt_headless`: `X11/extensions/Xrender.h` was missing.

## Cause and correction

The pinned OpenJDK source SHA-256 is
`ba3ac4b9d7f2c050f46ddcec39b4258660a3f09836f5a71617fd3f7311d06c0b`.
Its `make/modules/java.desktop/lib/Awt2dLibraries.gmk` includes the common
Java2D source tree in `libawt_headless`, with `-DHEADLESS=true`. The X11 C files
retain JNI entry points in this mode; their display-dependent bodies are
excluded by preprocessor guards.

`X11SurfaceData.h` unconditionally included `Xrender.h`. The Xrender-dependent
declarations in that header already belong to its non-headless branch.
`native/openjdk/ohos/headless-xrender.patch` applies the same `#ifndef HEADLESS`
guard to the include. `build.sh` applies the patch and hashes it in the prepared
source stamp. This preserves all source selection and JNI stubs. Non-headless
builds still include the real Xrender header.

Excluding the three C files would remove JNI entry points. Installing another
host X11 development package would conceal the unnecessary headless include.
Neither change is needed.

## Targeted local validation

The ignored `build/headless-inspect` fixture contains the real pinned OpenJDK
native source/header trees and genuine X11 core headers extracted from the
retained libx11 1.8.13-1 and xorgproto 2025.1 packages. It contains no Xrender
header. Clang 18 from Android NDK 27.0.12077973 was invoked with the actual
pinned OHOS SDK sysroot and Clang 15.0.4 resource headers, `-E -P`, and
`-DHEADLESS=true` for both OHOS target triples.

Results:

- Both `x86_64-linux-ohos` and `aarch64-linux-ohos` preprocess all three patched
  source files successfully without `Xrender.h`.
- The outputs retain 3, 14, and 14 distinct `Java_sun_java2d_x11_*` names in
  `X11PMBlitLoops`, `X11Renderer`, and `X11SurfaceData`, respectively.
- Restoring the original include reproduces the missing-header failure in all
  three files.
- Giving the original source an empty Xrender fixture produces byte-identical
  preprocessed output to the patched source without that fixture on x86_64.
  Thus the include contributes no declarations in this headless path.
- Patch application against the pinned header, `bash -n`, and `git diff --check`
  pass.

Generated JNI header declarations were empty placeholders solely for this
preprocessing reachability check. This was not a full C compilation or link.
The next GitHub run must validate actual generated headers, compilation,
linking, staging, and artifact contents. Device execution remains separate.
