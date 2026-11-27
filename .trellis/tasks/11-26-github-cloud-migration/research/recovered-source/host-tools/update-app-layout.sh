#!/usr/bin/env bash
set -euo pipefail
patch_file=/HISTORICAL_JAVA_REPO_DO_NOT_RUN/native/openjdk/app-layout.patch
dpkg-deb -x /HISTORICAL_JAVA_REPO_DO_NOT_RUN/build/libandroid-sysv-semaphore_0.1-1_aarch64.deb /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-android-deps
cd /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-jdk17u
make images JOBS=8
image=build/linux-aarch64-server-release/images/jdk
deps=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-android-deps/data/data/com.termux/files/usr
for lib in libandroid-shmem.so libandroid-spawn.so libandroid-sysv-semaphore.so libiconv.so libasound.so; do
  cp -L "$deps/lib/$lib" "$image/lib/"
done
cp /HISTORICAL_ANDROID_SDK_DO_NOT_RUN/ndk/27.0.12077973/toolchains/llvm/prebuilt/windows-x86_64/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so "$image/lib/"
patch --directory=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-jdk17u-ohos -p1 --batch < "$patch_file"
cd /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-jdk17u-ohos
make CONF=ohos-x86_64-zero-release images JOBS=8
cp -L /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/lib/libasound.so.2 /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/lib/libffi.so.8 \
  build/ohos-x86_64-zero-release/images/jdk/lib/
patch --directory=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-arm64/source -p1 --batch < "$patch_file"
cd /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-arm64/source
make CONF=ohos-aarch64-zero-release images JOBS=8
cp -L /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-arm64/dependencies/lib/libasound.so.2 /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-arm64/dependencies/lib/libffi.so.8 \
  build/ohos-aarch64-zero-release/images/jdk/lib/
