# Android ARMv7 native JDK gap

Date: 2026-11-27
Scope: read-only feasibility review. No native, Android, workflow, or package files were edited.

## Conclusion

ARMv7 is not enabled by a single ABI-filter change. Static source review finds no proof that the required 32-bit runtime is impossible, but it finds no reviewed ARMv7 recipe, dependency closure, staging path, or runtime selection path. The current three-ABI universal Android requirement therefore remains blocked. A two-ABI APK is not an accepted substitute.

## Finite findings

1. `native/openjdk/android/build.sh:39-41` accepts only `arm64-v8a` and `x86_64`, selecting `aarch64-linux-android` or `x86_64-linux-android` and separate dependency locks. The usage text at line 18 exposes the same two-ABI contract. An ARMv7 implementation needs a separately reviewed target mapping, dependency lock, compiler/linker configuration, and hosted `make images` evidence. The existing `server` HotSpot configuration cannot be assumed to support the new target.
2. `native/openjdk/ci/common.sh:7-12` and `.github/workflows/native-build.yml:20-57` enumerate only the two existing ABIs. The native matrix and artifact identity would need an ARMv7 row with independent failure, provenance, and retention evidence.
3. `native/openjdk/stage.ps1:2-15` requires an ELF64 launcher and checks only machine values 183 and 62. Its Android library loop at lines 18-31 applies the same ELF64 header interpretation to every inspected launcher/helper/shared object. ARMv7 requires an ELF32-aware header and program-header path, machine value 40, and a reviewed LOAD alignment/congruence policy. It cannot be accepted by extending only the `ValidateSet`.
4. `tools/ci_native_inputs.py:31` defines `MACHINE` only for `arm64-v8a` and `x86_64`; `allowed_members` and `restore` at lines 73-84 and 319-322 reject any other ABI. Native artifact provenance and restored-file inspection therefore have no ARMv7 contract.
5. `android/app/build.gradle.kts:32` filters only `arm64-v8a` and `x86_64`. The application would need the third ABI after native inputs exist, followed by hosted packaging evidence.
6. `android/app/src/main/kotlin/com/example/qflistudio/c/JdkRuntime.kt:14-27` requires ELF class 2 and maps only machine 183/62. It would need a reviewed ELF32 ARM machine path and a matching `jdk-armeabi-v7a.json`/ZIP asset. This is runtime integration, not merely packaging metadata.
7. `tools/ci_app_package.py:77-81` and `:279-281` already preserve the required three-ABI matrix and fail closed because `armeabi-v7a` lacks reviewed native support. Removing this blocker or accepting a two-ABI package would violate the current contract.

## Smallest complete reviewed change set

- Add and review an ARMv7 OpenJDK/Termux target recipe and a complete 32-bit dependency lock, including the native helper libraries, C++ runtime, notices, source provenance, and any 16-KiB alignment implications.
- Add ELF32 ARM staging, artifact allow-list, provenance, restore, and package inspection support. Keep the existing ELF64 checks unchanged for the current ABIs.
- Add the native workflow matrix/artifact identity and independent cloud run for Android ARMv7.
- Add the Android ABI filter and ELF32 launcher selection (`e_machine` 40) with matching generated manifest/data asset names.
- Run the full native and application package checks on GitHub, then obtain compatible runtime evidence before lifting the blocker.

## Review disposition

No single-file or documentation-only fix is sufficient. Until the above cross-boundary change is separately reviewed and its hosted outputs are evidenced, retain the explicit ARMv7 preflight blocker and the three-ABI universal acceptance rule.
