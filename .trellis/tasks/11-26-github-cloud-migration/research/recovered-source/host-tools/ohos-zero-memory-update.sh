#!/usr/bin/env bash
set -euo pipefail
patch_file=/HISTORICAL_JAVA_REPO_DO_NOT_RUN/native/openjdk/ohos/zero-memory.patch
patch --directory=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-jdk17u-ohos -p1 --batch < "$patch_file"
cd /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-jdk17u-ohos
make CONF=ohos-x86_64-zero-release images JOBS=8
cp -L /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/lib/libasound.so.2 /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-deps/lib/libffi.so.8 build/ohos-x86_64-zero-release/images/jdk/lib/
tar -h --hard-dereference --exclude='*.debuginfo' --exclude=src.zip -czf /HISTORICAL_JAVA_REPO_DO_NOT_RUN/build/ohos-x86_64-zero-jdk-runtime.tar.gz \
  -C build/ohos-x86_64-zero-release/images/jdk bin conf lib legal release
tar -h --hard-dereference --exclude='*.debuginfo' --exclude=src.zip -cf - \
  -C build/ohos-x86_64-zero-release/images/jdk bin conf lib legal release | \
  tar -xf - -C /HISTORICAL_JAVA_REPO_DO_NOT_RUN/build/staged-images/ohos-x86_64
patch --directory=/HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-arm64/source -p1 --batch < "$patch_file"
cd /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-arm64/source
make CONF=ohos-aarch64-zero-release images JOBS=8
cp -L /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-arm64/dependencies/lib/libasound.so.2 /HISTORICAL_HOST_ROOT_DO_NOT_RUN/qfli-ohos-arm64/dependencies/lib/libffi.so.8 build/ohos-aarch64-zero-release/images/jdk/lib/
tar -h --hard-dereference --exclude='*.debuginfo' --exclude=src.zip -cf - \
  -C build/ohos-aarch64-zero-release/images/jdk bin conf lib legal release | \
  tar -xf - -C /HISTORICAL_JAVA_REPO_DO_NOT_RUN/build/staged-images/ohos-arm64
