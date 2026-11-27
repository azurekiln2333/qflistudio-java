# Java exercise final review — 2026-10-26 (final)
Trellis CHECK sub-agent. Read-only on candidates; sole write owner of this file. All Java 17 / OHOS gates stay UNRUN; no Java/SDK/JDK/WSL/build/device command ran, and no core, product, asset, staging or commit action.
1. G is now frozen and present: manifest `b6e06c00…`, 384 checks plus 19 selftest controls, and identical before/after hashes for the manifest and all 10 case files.
2. G HIGH defect: case 182's expected stdout is wrong on six lines. The true values are `standard=+/+/AQ==`, `url=-_-_AQ==`, `urlNoPad=-_-_AQ`, `standardNoPad=+/+/AQ`, `textStandard=Pj4+`, `textUrl=Pj4-`. Python base64 confirms each one, and the case's own `-_-_AQ==` literals contradict the recorded `-_9_AQ==`.
3. Those six lines survive because G's validator never inspects stdout content — it only requires a newline-terminated string — and all 10 cases record no `stdoutFacts`, so no assertion pins a printed value.
4. The rest of G verifies: 9/10 cases hand-derived and confirmed in Python (168 32 bytes over 8 reads, 172 36-byte records, 173 26-byte layout, 177 U+FEFF 65279, 178 8/8 bytes, 179 percent-encoding, plus 167/169/170 buffer lifecycle and the BufferUnderflow path), and `answerBound` text appears verbatim in all 10 files.
5. G's Chinese wording file lints clean at both the 40 and 25 character limits, with no hard violations.
6. H re-audit PASS on frozen bytes: 819 checks plus 25 controls, hashes identical; 186 equals RFC 4231 case 2 and 189 equals PBKDF2-HMAC-SHA256 to the byte.
7. H findings: LOW, 201's two `kv=` lines carry deterministic offsets 0 and 10 but sit outside `stdoutFacts`; and 200 honestly declares that a computed-uid change cannot be proved in one JVM.
8. Earlier batches still PASS on current bytes (A 306, B 362, C 278, D 395, E 334, F 432, I 12 cases, v2 assembly and hash guards), and every named repair is confirmed fixed in the actual files.
9. Open outside G: batch I case 209 expects `totalDays=1461`, but the true value and the executed host-17 audit both give 1462.
10. Limits: source reading plus pure-Python controls only, so none of this is a compile or runtime result. Disclosure: `_i_fields.txt` and `_c_repairs.txt` were created and deleted while linting; no candidate byte changed.

---

# Evidence appendix

Kept so earlier findings are not dropped. The block above is the final report; everything below is supporting record.

## G re-audit, frozen bytes

Manifest `b6e06c00ef173b8a9658d242a76d8e03172f41babdb8faa731ba824521ac31af`, 384 checks, 19 selftest controls, 10 cases (167, 168, 169, 170, 172, 173, 177, 178, 179, 182). Before and after hashes are identical for the manifest and every case file, so the batch did not move during the audit. `executionStatus` is `UNRUN`, `hostGatePassed` and `ohosGatePassed` are false, `javaValidityProved` is false.

### The 182 defect in full

`data` is `{(byte)0xFB, (byte)0xFF, (byte)0xBF, 0x01}` and the text is `">>>"`. Python gives, exactly as the JDK encoders must:

| line | recorded | correct |
| --- | --- | --- |
| standard | `+/9/AQ==` | `+/+/AQ==` |
| url | `-_9_AQ==` | `-_-_AQ==` |
| urlNoPad | `-_9_AQ` | `-_-_AQ` |
| standardNoPad | `+/9/AQ` | `+/+/AQ` |
| textStandard | `Pj8+` | `Pj4+` |
| textUrl | `Pj8-` | `Pj4-` |

The case contradicts itself: the source decodes the literal `"-_-_AQ=="` and prints `urlDecoded=4`, while the recorded `url` line claims `-_9_AQ==`. Both cannot hold. The recorded `Pj8+`/`Pj8-` also disagree with `Pj4+`/`Pj4-`, where the third character encodes 52, not 60.

None of 182's five `require` calls can catch this, because each compares computed values to each other (`toUrlSafe(standard).equals(Base64.getUrlEncoder()…)`, `endsWith("==")`, no `+` or `/`, `toUrlSafe("//")` and `toUrlSafe("++")`) and none pins the printed text. This is the same failure class as F157 and I209: a wrong expected line with no assertion over it.

`crossDecode=IllegalArgumentException` is correct: `-` and `_` are outside the basic alphabet, so the basic decoder rejects `-_-_AQ==`. `urlDecoded=4` is also correct.

### The rest of G, case by case

- **167** lines: three lines read from the log, `blankKept=3` because `a\n\nb\n` yields `a`, empty, `b`, and the `TreeMap` orders the empty key before `INFO` so `keySet()` prints `[, INFO]`.
- **168** buffer lifecycle: the fixture is 32 UTF-8 bytes (Python: 32), so a 4-byte buffer loops exactly 8 times; `BufferedInputStream.read` returns the requested length, and `out.write(buffer, 0, read)` writes only the read count, so nothing is lost. `bufferUnused` compares 32 against 8192.
- **169** RandomAccessFile: 11 ASCII + 4 + 8 = 23 bytes; the in-place rewrite keeps both offsets, `seek(7)` reads `0002` out of `HEADER:0002`, and `length()` is position-independent.
- **170** ByteBuffer: `afterPut=3/16`, `afterFlip=0/3`, `afterCompact=2/16` because two bytes remain, `afterClear=0/16`; the negative case is a fresh 3-byte buffer so the `BufferUnderflowException` is isolated and the third `get` reaches `remaining=0`.
- **172** mapped file: 3 records of 12 bytes = 36, checksums are `1^10=11`, `2^20=22`, `3^30=29`, sum 60; the 8-byte truncated buffer leaves `remaining=8 < 12`, so the guard yields 0 records instead of throwing.
- **173** length prefix: 1 + 2 + 4 + 8 + (4 + 6) + 1 = 26, with `日志` at 6 UTF-8 bytes; `new byte[-1]` raises `NegativeArraySizeException`, and the 5-byte truncated payload raises `EOFException` at `readFully`.
- **177** BOM: 3 + 6 = 9 bytes, prefix 239/187/191, the decoded first char is 65279, `lengthWithBom=3`, stripped length 2; zero, one and two byte inputs return unchanged, and an inner BOM is kept.
- **178** charset: `grade A+` is 8 bytes under both UTF-8 and US-ASCII, so the ISO-8859-1 round trip is lossless; the decoder with `REPORT` rejects the lone `0xC3` byte.
- **179** percent-encoding: Python reproduces `a+b%2Bc%2F%E6%B5%8B%E8%AF%95`, `k%3D1%26v%3D2` and `-_.~`; the guard `index + 2 < length` keeps `%`, `%2` and `%ZZ` literal.

### G coverage and answer binding

`stdoutFacts` is null in all 10 cases, and `validate_batch_g.py` checks only that `expectedStdout` is a newline-terminated string, that `assertions` is non-empty, and that assembly replays byte-exactly. It never checks a label, an order or a value, which is strictly weaker than H. `answerBound` is present verbatim in all 10 case files on disk, and `source` in this manifest is a relative path rather than source text, so answer binding must be tested against the file, not that field.

## H re-audit, frozen bytes

Manifest `72730966691cafc751085e1d4b05f25fdbae32f2cdbb65015e0f8ff8475a4d62`, 819 checks, 25 selftest controls, identical before/after hashes, so H is frozen.

- **186** HMAC: `tag` equals RFC 4231 case 2, confirmed with Python `hmac`; `bytes=32`; each "matters" line flips one input and changes the tag. `SecretKeySpec(new byte[0], …)` throws `IllegalArgumentException` with the non-empty message "Empty key".
- **188** SecureRandom: only `notAllZero=` is probabilistic (2^-256) and it is excluded from `stdoutFacts` deliberately. `freshSalt=true` is decided by a 32-versus-16 byte length mismatch, not by a collision. `nextLong(bound)` and `ints(5,0,10)` are Java 17 APIs.
- **189** PBKDF2: `hex` matches `hashlib.pbkdf2_hmac` exactly, and the case, iteration and salt variants all differ.
- **190** digest compare: the `shorter=false` and `manualShorter=false` lines come from the length guard, not from hashing.
- **193** zip: `setTime(0L)` is below 1980 in every timezone, so `javaToDosTime` clamps to one fixed value and the bytes are timezone-independent; equality is asserted only within one run, which is the correct claim. The `dir/c.txt` line genuinely ends with a trailing space, recorded in both label and value.
- **194** deflate: `emptyRoundTrip=0` because `finished()` turns true on the final block; the wrapped-stream-read-as-raw path accepts either an exception or a different result.
- **198** object filter: `Main$Safe;!*` allows only the safe class; the `Bulk` fixture exists so the roomy case is unambiguous, and `maxbytes=8` is far below any descriptor.
- **199** records: three components, auto-generated `toString` and `equals`, and the canonical constructor still validates.
- **200** ObjectStreamClass: 2 declared fields with the transient excluded, 3 computed after `stamp`; order is never asserted.
- **201** named groups: `kv=` start offsets are 0 and 10 because the semicolon sits at index 9; reading a named group before a successful match throws `IllegalStateException`, not `IllegalArgumentException`, because the name exists and only the match state is missing.

## Where the earlier "in flux" note landed

During the previous pass the same H manifest hash was observed while the validator first failed all 10 assembly replays and later passed. That observation is superseded: on frozen bytes the replay passes and hashes are stable.

## Historical findings, restored

- **A / v2**: D1–D5 fixed; N1 (101 legacy `joinedEq` flipped by an injected `intern()` reassignment) fixed; N2 (104 prompt over 25 chars packing two actions) fixed; N3 (147 prompt leaked predicate and result) fixed; N4 (A `solutionFragmentSha256` null) fixed.
- **C**: C1 (124 deleted the only `binarySearch` demo) fixed on an ascending copy; C2 (126 prompt said to replace `counts` while the code kept it) fixed; C3 (no `candidateTaskRepairs`) recorded; C4 (123 checked `e.getCause() == null` instead of the rejection) fixed with an explicit `rejected` flag.
- **D**: D1 (139/143 `decisions` prose misdescribed the insertion point) recorded; D2 (136 `keys` pinned JDK map order) fixed with a `TreeSet` wrapper giving `[false, true]`; D3 (134 relies on documented `List.sort` stability) recorded; frozen-A guards in B and D refreshed to A's current bytes.
- **E**: E1 (153 `int max` collided with `OptionalInt max`) fixed by renaming to `maxValue`; E2 (154 called an undefined `fromMemory()`) fixed with `fromCache`; E3 (no `candidateTaskRepairs`) recorded; E4 (144 asserts a reduced length it never prints) recorded.
- **F**: F1 (157 expected `differentRoot=true` when the expression is false) fixed, with three `require` lines now pinning the relation; F2 recorded that 162–166 touch the real file system.
- **I**: 209 `totalDays` value error open; 205's answer joins two actions with a full-width `；`, a hard lint violation; prompts 203, 210 and 232 measure 29, 30 and 26 characters against a 25-character limit.

## Controls run in this pass

`validate_batch_g.py` (384 checks, exit 0), `selftest_validate_batch_g.py` (19 negative controls, exit 0), `validate_batch_h.py` (819 checks, exit 0), `selftest_validate_batch_h.py` (25 controls, exit 0), Python `base64`/`urllib`/`hmac`/`hashlib` derivations, the Chinese linter on the G wording file at 40 and 25 characters, and SHA-256 hashing before and after each batch audit. No Java, Dart, SDK, WSL, build or device command ran.
