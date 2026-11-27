# Bug analysis: public OHOS SDK libc++ headers

## 1. Root cause category

E (implicit assumption) and D (test coverage gap). The local recipe assumed a
complete generic libc++ include tree. The pinned public SDK carries the usable
OHOS configuration in a separate complete libcxx-ohos tree. Empty C++ configure
probes did not exercise configuration headers.

## 2. Why fixes failed

1. Initial logs omitted the root configure config.log, hiding the missing
   __config_site error behind a fallback /lib/cpp sanity-check message.
2. The first path repair followed an official driver's conditional include path
   without checking the downloaded SDK's actual members. That directory was absent.
3. Local tests of the actual headers showed that combining two full libc++ trees
   breaks include_next handling. The final selection uses only one complete tree.

## 3. Prevention mechanisms

| Priority | Mechanism | Action | Status |
| --- | --- | --- | --- |
| P0 | Actual input evidence | Inspect pinned SDK ZIP members and target library ABI | Done |
| P0 | Early validation | Preprocess limits.h and string with the generated wrapper | Done |
| P0 | Include-tree contract | Prefer OHOS vendor tree, fallback to complete legacy generic tree | Done |
| P1 | Diagnostics | Retain root configure logs and SDK config-header paths | Done |
| P1 | Targeted checks | Exercise both ABI wrappers and actual SDK headers | Done |

## 4. Systematic expansion

Do not infer an SDK archive layout solely from compiler source or an installed
SDK of a different release. Inspect the exact pinned archive when introducing a
new build input. Keep host libc++ configuration out of OHOS target include paths.
The same principle applies to the retained NDK target resources, but Android's
actual cloud artifacts already passed architecture/alignment validation.

## 5. Knowledge capture

The executable contract is recorded in `.trellis/spec/backend/native-ci.md`.
There is no source-template tree for these project-specific native specs.
Actual SDK member paths and ABI checks are in `ohos-sdk-headers.md`.
Final cloud compilation outcomes are recorded separately from this root-cause
analysis; successful header checks alone are not full build or device evidence.
