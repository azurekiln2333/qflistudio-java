# Actual OHOS SDK libc++ layout

Inspected the Linux native component in the pinned OpenHarmony 6.0 public SDK
after the first include-path fix failed in cloud run 43940105050.

## Evidence

Streamed the official outer tar.gz and retained only
`linux/native-linux-x64-6.0.0.47-Beta1.zip` (829,549,141 bytes).
Native ZIP SHA-256:
`19ffd1a3f0001536f6826a9ef507afd36a1e050cc27ecb85f4e6c284c546c0af`.

The actual ZIP contains exactly two `__config_site` members:

- `native/llvm/include/libcxx-ohos/include/c++/v1/__config_site`: regular file,
  `_LIBCPP_ABI_NAMESPACE __n1`, matching OHOS target libraries.
- `native/llvm/include/x86_64-unknown-linux-gnu/c++/v1/__config_site`: regular
  host configuration with namespace `__1`; do not use it for OHOS targets.

There is no generic `llvm/include/c++/v1/__config_site` and no target-specific
`llvm/include/aarch64-linux-ohos/c++/v1` or x86_64 equivalent in this ZIP.
The earlier assumption came from an optional branch of the upstream Clang
driver; it did not establish the release archive's layout.

Both target `libc++_shared.so` libraries export `std::__n1` string symbols.
`libc++.so` is a normal linker script containing `INPUT(-lc++_shared)`.
The missing header was not a symlink extraction defect.

## Validation and fix

Extracted the actual SDK include trees and tested with Windows-hosted Clang 18
from NDK 27, targeting aarch64-linux-ohos and x86_64-linux-ohos. The test includes
`limits.h`, `string`, a `std::__n1` namespace reference, and sizeof(std::string).

Adding both complete libc++ trees fails: include_next in the C header wrappers
enters the duplicate tree, whose include guards prevent reaching native headers.
The observed failure was unresolved size_t. Selecting only the libcxx-ohos tree
passes C++ syntax checks for both targets and resolves the expected `__n1` ABI.

The wrapper prefers the complete libcxx-ohos tree when its __config_site exists.
It falls back to a complete generic tree only for older SDKs without that vendor
tree. Both existing local DevEco target libc++ libraries also export __n1 while
their generic configuration declares __1, so generic-exists is not enough to
establish target compatibility. The recipe's real header preprocessing
check remains in place before dependency compilation. Cloud builds still provide
the final Linux-hosted compile/link evidence.
