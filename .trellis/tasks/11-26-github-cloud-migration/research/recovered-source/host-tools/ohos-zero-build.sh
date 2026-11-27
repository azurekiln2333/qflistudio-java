#!/usr/bin/env bash
set -euo pipefail
mkdir -p /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-libffi-ohos
tar -xzf /HISTORICAL_JAVA_REPO_DO_NOT_RUN/build/libffi-3.4.8.tar.gz -C /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-libffi-ohos --strip-components=1
cd /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-libffi-ohos
CC=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-host-tools/ohos-clang CXX=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-host-tools/ohos-clang++ \
  AR=llvm-ar-18 RANLIB=llvm-ranlib-18 ./configure \
  --host=x86_64-unknown-linux-musl --prefix=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps --disable-static --disable-docs
make -j8
make install
cd /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-jdk17u-ohos
CC=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-host-tools/ohos-clang CXX=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-host-tools/ohos-clang++ bash configure \
  --build=x86_64-pc-linux-gnu --host=x86_64-unknown-linux-musl --target=x86_64-unknown-linux-musl \
  --with-conf-name=ohos-x86_64-zero-release \
  --disable-precompiled-headers --disable-warnings-as-errors --enable-headless-only \
  --with-jvm-variants=zero --with-debug-level=release --with-toolchain-type=clang \
  --with-boot-jdk=/usr/lib/jvm/java-17-openjdk-amd64 \
  --with-build-jdk=/usr/lib/jvm/java-17-openjdk-amd64 \
  --with-sysroot=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-sdk/sysroot --with-libffi=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps \
  --with-freetype=bundled --with-libjpeg=bundled --with-giflib=bundled --with-libpng=bundled --with-lcms=bundled \
  --with-cups-include=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/include \
  --with-fontconfig-include=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/include \
  --with-alsa-include=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/include/alsa --with-alsa-lib=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/lib \
  --with-extra-cflags=-I/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/include \
  --with-extra-cxxflags=-I/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/include \
  --with-extra-ldflags=-Wl,--dynamic-linker=/lib/ld-musl-x86_64.so.1 \
  --with-jobs=8 \
  AR=/usr/bin/llvm-ar-18 NM=/usr/bin/llvm-nm-18 OBJCOPY=/usr/bin/llvm-objcopy-18 \
  OBJDUMP=/usr/bin/llvm-objdump-18 STRIP=/usr/bin/llvm-strip-18 CXXFILT=/usr/bin/llvm-cxxfilt-18 \
  BUILD_CC=/usr/bin/clang BUILD_CXX=/usr/bin/clang++ BUILD_AR=/usr/bin/llvm-ar-18 \
  BUILD_NM=/usr/bin/llvm-nm-18 BUILD_OBJCOPY=/usr/bin/llvm-objcopy-18 BUILD_STRIP=/usr/bin/llvm-strip-18
make CONF=ohos-x86_64-zero-release images JOBS=8
cp -L /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/lib/libasound.so.2 /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/lib/libffi.so.8 \
  build/ohos-x86_64-zero-release/images/jdk/lib/
tar -h --exclude='*.debuginfo' --exclude=src.zip -czf /HISTORICAL_JAVA_REPO_DO_NOT_RUN/build/ohos-x86_64-zero-jdk-runtime.tar.gz \
  -C build/ohos-x86_64-zero-release/images/jdk bin conf lib legal release
