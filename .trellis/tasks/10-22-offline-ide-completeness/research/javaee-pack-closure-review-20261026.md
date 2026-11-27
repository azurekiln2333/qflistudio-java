# Java EE pack closure review — recipe repair and documentation claims

Reviewer: p5. Date: 2026-10-26. Read-only.

Method: source and JAR inspection only. No SDK, no JVM, no Dart test, no network,
no Git command that writes. JAR contents were read as ZIP archives with plain
Python. Nothing in the product was edited by this review.

Caveat on timing: p4 was still running when this review closed. Every finding
below was re-confirmed against the bytes named in the hash table, so a later p4
edit can be detected by re-hashing. `tools/javaee_pack_api.md` was rewritten twice
while this review ran. The findings in section 2.1 and section 2.3 were
re-confirmed against the `0f451a98` revision in the table below.

## Revision reviewed

| File | SHA-256 |
| --- | --- |
| `tools/prepare_javaee_packs.py` | `33a99025577f6b151d4cfc7b45d1611380acc399c2499ee33eecf34b16ab86b6` |
| `tools/validate_javaee_packs.py` | `e946e013c2e9feb534819c24026f18c897945c72e521ff6526a75347c5509422` |
| `tools/javaee_pack_api.md` | `0f451a9882d855c451bc525b66dfcc7dc18a8f98e5d82df1cfe2982f141bfd57` |
| `tools/javaee8.lock.json` | `c493841e510ceb9ab999b92366b06e6ca382777b6b3293701086c8101dbe07ca` |
| `tools/spring_boot.lock.json` | `109596f4b1a295c9fecd6edd89682a21451f58453099813d0b254871e18edeb4` |
| `lib/spring_boot_bundle.dart` | `5e5c833018b6fc532b8d331c948bed89936e4006545ebc4c41a270e902d0b4d3` |
| `assets/javaee8/manifest.hashed.json` | `a69ab3876ed3d29555674a10eeec5d88ffd554e052b64588ac963037bb1c41b8` |
| `pubspec.yaml` | `447a54d00e46446af85ed8f497ac146aa04ccb9a7d6d0e71c9f11425f5e56d60` |
| `.gitignore` | `b9a767f669798e1f1ed6ca6bc7f0857ce3b8d58ea7dc83c717aad49b543b9185` |

## 1. The two defects I raised earlier are repaired

**Lock-first is now real.** The normal path in `main()` never resolves a version.
It reads the lock, restores missing files from it, then writes the manifests from
it. `resolve_version`, `metadata_versions` and the seed plan are reachable only
through `--refresh`, and `PLAN` is now named `SEED_PLAN` with a single call site
inside `refresh_candidate`. Two runs a year apart therefore produce the same
bytes.

`--refresh` writes `LOCK_FILES[pack] + '.refresh.json'`. It calls `load_lock` on
the live lock and never writes it, so a refresh cannot silently move the pin.

**`--verify-only` is now read-only.** It calls `verify_lock_against_disk`,
`verify_manifests_from_lock` and `verify_licenses_from_lock`, then `continue`s
before any writer. The writers `extract_licenses_from_lock` and
`write_manifests_from_lock` sit only in the prepare branch. `--verify-only` is
refused when combined with `--refresh` or with `--verify-digests`, so
`merge_digest_evidence`, the one function that rewrites a lock, is unreachable in
verify mode. `--report` now defaults to `None`, so verify writes no report file
unless asked. The three verify functions take no `client`, so verify mode performs
no network request.

My earlier `pubspec.yaml` blocker is also fixed. All four directories are
declared: `assets/spring_boot/3.5.16/`, its `licenses/`, `assets/javaee8/` and
`assets/javaee8/licenses/`.

**The `jstl` capability is now declared.** `JavaEePackCapabilities` carries
`jstl`, `capabilities()` derives it from `roles.contains('jstl')`, and the
javaee8 lock and manifest both record the roles `jsp`, `jstl` and `servlet`. The
launcher now receives `jstlSupported: true` for a real pack.

## 2. New defects at this revision

### 2.1 The exported note names a type and a property that do not exist

`tools/javaee_pack_api.md` section 2 says:

> The enums in `java_web_project.dart` and `java_web_templates.dart` already use
> these two wire names, so passing `JavaWebProfile.wireName` is correct and needs
> no mapping.

Three separate errors in one sentence.

- There is no enum in either file. A search for `enum` in
  `lib/java_web_project.dart` and `lib/java_web_templates.dart` returns nothing.
- The symbol `JavaWebProfile` does not exist anywhere in `lib/`.
- The symbol `wireName` does not exist anywhere in `lib/`.

What actually exists is three top-level constants in `java_web_templates.dart`,
at lines 13 to 15: `javaWebProfileSpringBoot`, `javaWebProfileJavaee8` and
`javaWebProfiles`, delegating to `JavaWebProject.profileSpringBoot`,
`JavaWebProject.profileJavaee8` and `JavaWebProject.knownProfiles`.

This matters because the note is addressed to p3 and p6 as an integration
contract. A caller that follows it writes `JavaWebProfile.wireName` and the code
does not compile. The correct instruction is to pass `JavaEeProfiles.javaee8`,
which the note itself defines two lines above, or `javaWebProfileJavaee8`.

### 2.2 The recipe no longer refuses a cross-namespace artifact, but still says it does

The module docstring of `tools/prepare_javaee_packs.py` still lists, under
"Design rules, all enforced here":

> Two packs, two directories. A pack never contains a file from the other
> namespace, and a cross-namespace artifact is refused before it is fetched.

`looks_foreign()` is defined at line 700 and has no call site. It was called
before fetching in the earlier revision. In this revision nothing in the prepare
path, the verify path or `refresh_candidate` checks a file name or a lock
`mavenPath` against the pack namespace. `write_manifests_from_lock` stamps the
lock's single `namespace` value on every entry, and `verify_lock_against_disk`
checks presence, length, hash and extra files, not namespace.

Two consequences. The docstring sentence is false as written. And the only
remaining namespace-purity guard is `tools/validate_javaee_packs.py`, which is a
post-hoc check rather than a refusal before the fetch.

This is defence in depth, not an observed bad artifact. The current lock and
manifest are pure `javax.servlet`, verified: nine files, namespace
`javax.servlet`, and the manifest file set equals the lock file set.

### 2.3 Minor: the JSP claim describes an invariant the code does not enforce

`tools/javaee_pack_api.md` section 5 says:

> JSP is claimed only because the engine (`tomcat-embed-jasper`), the compiler
> (`ecj`) and the tag library (`javax.servlet.jsp.jstl-api` plus
> `javax.servlet.jsp.jstl`) are all present.

The code reads `jsp: roles.contains('jsp')`. Nothing verifies the presence of
those four artifacts. The flag tracks the role, and the role is correct today, so
this is documentation drift rather than a live bug.

## 3. Cache revalidation

Reviewed `_receiptsHold` and the hit path in `lib/spring_boot_bundle.dart`.

The logic is correct. On a hit, `materialiseProfile` calls `_receiptsHold`. That
function checks existence, then length, then SHA-256, and returns false on any
mismatch. A false result removes the entry with `_cached.remove(key)` and
re-materialises, so a deleted or corrupted file is repaired instead of being
served as a path. The cold path's `_matches` additionally rejects a zero-length
file and an empty recorded hash.

The digest behind it is a real SHA-256 rather than a stub. `sha256Hex` delegates
to `OfflineDigest.sha256Bytes` in the shared core
(`qfli_studio_core/lib/tools/offline_tools.dart`), which uses the standard
initial value `0x6a09e667` to `0x5be0cd19`, the full 64 entry constant table, and
the correct rotations 7, 18 and 3 with 17, 19 and 10.

One non-defect observation. Every cache hit re-hashes every pack file
synchronously through `existsSync`, `lengthSync` and `readAsBytesSync`. For the
javaee8 pack that is 11.4 MB per `materialiseProfile` call, and the runner calls
it once per Java EE run. It is a latency cost on the calling isolate, not a
correctness problem.

## 4. Claims I verified as matching the code

Recorded so the same ground need not be re-walked.

- `JavaEeProfiles.springBoot` is `'spring-boot'`, `.javaee8` is `'javaee8'`, and
  `.all` is the two element list.
- `JavaEePackCapabilities` has all nine members the note lists, including
  `jstl` and `hasDatabaseGroup`.
- All six method signatures in section 4 and section 3 exist as written, with
  the declared defaults.
- Section 8 counts are exact. javaee8 is 9 files, 7 default runtime, 0 database,
  2 compile only. spring-boot is 43 files, 34 default runtime, 8 database, 1
  compile only.
- Section 4's `compileJarNames` claim is exact. The compile jars are
  `javax.servlet-api-4.0.1.jar`, `javax.servlet.jsp-api-2.3.3.jar` and
  `jakarta.servlet-api-6.0.0.jar`.
- Section 7's pubspec block matches the file, and `/assets/spring_boot/` plus
  `/assets/javaee8/` are both Git ignored.
- Section 11's licence counts are exact. 13 documents for javaee8, 76 for
  spring-boot. The two artifacts that ship no standalone text,
  `javax.servlet.jsp-api` and `javax.servlet.jsp.jstl`, carry their packaged POM
  instead, which the note discloses.
- Section 11's base class major claim holds. The maximum base major is 61 in both
  packs, `ecj-3.46.100.jar` for javaee8 and `mybatis-spring-3.0.5.jar` for
  spring-boot. The multi-release sentence also holds as written. Eleven jars
  carry `META-INF/versions/` overlays, and exactly three of them reach major 65,
  `jackson-core-2.21.4.jar`, `logback-core-1.5.34.jar` and
  `spring-core-6.2.19.jar`. A Java 17 JVM ignores those overlays, so the base
  requirement is unchanged.
- Every artifact version in section 8 matches the lock, including Tomcat embed
  10.1.55, Spring Framework 6.2.19, Jackson 2.21.4, MyBatis 3.5.19,
  `mybatis-spring` 3.0.5, HikariCP 6.3.3, Connector/J 9.7.0, logback 1.5.34,
  slf4j 2.0.18, log4j 2.24.3, micrometer 1.15.12 and snakeyaml 2.4.
- `includeDatabase` genuinely has no effect on javaee8. The database roles are
  `jdbc` and `persistence`, and the javaee8 lock records neither, so the note's
  database limitation for javaee8 is accurate.

## 5. The validator's own controls are safe

I checked whether `tools/validate_javaee_packs.py` mutates the live pack, because
it contains code that corrupts a jar, injects a fake manifest entry and writes a
lock. All of it runs inside
`with tempfile.TemporaryDirectory(prefix='qfli_pack_control_')` against a
synthetic `tiny-1.0.jar` and a synthetic `control.lock.json`. The real
`assets/javaee8` directory is never touched.

The controls are meaningful for the repair. They assert that a deleted jar, a
same-length corruption, an extra jar, a tampered manifest and a tampered licence
are all reported as drift, and that each one is left exactly as found. They also
assert `parser.add_argument('--report', default=None` so the verify mode cannot
quietly regain a write.

## 6. Not run

`tools/validate_javaee_packs.py` was read, not executed. The note's figure of 1252
checks with 0 failures is p4's own reported run and is not independently confirmed
here. Python and Dart execution were both out of scope for this review, and the
pack has never been started as a container.
