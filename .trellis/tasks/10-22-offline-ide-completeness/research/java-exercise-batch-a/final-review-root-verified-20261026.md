# Batch A — root-verified N1 / N2 / N4 repairs (frozen 2026-10-26)

Owner of this file: p3 (batch A). The reviewer report
`java-exercise-final-review-20261026.md` keeps its own author as sole write
owner; this file records the root-verified disposition instead of editing it.

Status: **A REFROZEN — source-only, UNRUN.** Every Java 17 / OHOS gate stays
`UNRUN`. No SDK, JDK, WSL, build or device command ran. No core, app, asset, lib,
v1, v2 or batch-b/d/e file was edited by this repair.

## What root verified

| Item | Reviewer finding | Root decision | Disposition |
| --- | --- | --- | --- |
| N1 | The 101 repair inserted `joined = joined.intern();` before the literal answer. That fabricated state flipped the legacy `joinedEq` line to true, so expected stdout no longer matched the original program. | Remove the reassignment; run the answer on the non-interned reference; legacy `joinedEq` stays false; assert the reference is unchanged after the intern call. | Fixed |
| N2 | The 104 candidate prompt measured 29 chars at `--max-chars 25` and packed two actions into one sentence. | Use exactly `把 text 中码点大于 U+FFFF 的字符过滤出来。打印这些字符。` | Fixed |
| N4 | Batch A carried `solutionFragmentSha256` as null for every case, so the literal answer text for 001 and 101 was not hash-bound. | Add a real fragment hash binding and make the validator check the authored fragment is actually present. | Fixed |

N3 (147 prompt discloses the solution) belongs to the v2 owner and is out of
scope for this repair.

## N1 — 101 detail

Removed lines:

```java
joined = joined.intern();
boolean afterIntern = joined.intern() == literal;
require(afterIntern, "exercise101 printed identity is true");
require(joined == literal, "exercise101 joined identity holds after intern()");
```

Shipped fixture body:

```java
String joined = "ja" + "v".concat("a");
boolean beforeIntern = joined == literal;
require(!beforeIntern, "exercise101 joined is a distinct instance before intern()");
System.out.println(joined.intern() == literal);            // literal answer -> true
require(joined.intern() == literal, "exercise101 the exact answer prints true");
boolean afterInternCall = joined == literal;
require(!afterInternCall, "exercise101 joined reference is unchanged by the intern() call");
System.out.println("joinedEq=" + (joined == literal));      // legacy -> false
```

`System.intern()` is called on the value and the result is not stored, so
`joined` keeps the non-interned reference. The answer is evaluated on the same
reference the original program used, and the legacy line returns to its original
`false`. Expected stdout is now `… foldedEq=true`, `true`, `joinedEq=false`.

## N2 — 104 prompt detail

Before (29 chars at the 25 limit, two actions in one sentence):

```
把 text 中所有码点大于 U+FFFF 的字符过滤出来，并打印这些字符。
```

After (22 chars at the 25 limit, one action per sentence):

```
把 text 中码点大于 U+FFFF 的字符过滤出来。打印这些字符。
```

`scripts/ste-lint-zh.py --max-chars 25` reports 0 hard violations on that text.
The hint and answer fields are unchanged.

## N4 — fragment binding detail

Every case now records three fields:

- `solutionFragment` — the recorded task answer, unchanged.
- `solutionFragmentSha256` — SHA-256 of that fragment.
- `solutionFragmentInSource` — whether the fragment appears in the fixture bytes,
  computed by the builder from the transformed source.

`validate_batch_a.py` checks, for every case:

1. `solutionFragment` is a non-empty string;
2. `sha256(solutionFragment) == solutionFragmentSha256`;
3. `solutionFragment == records[cid]["task"]["answer"]` (inventory binding);
4. `solutionFragmentInSource` equals the value recomputed from the current bytes.

For 001 and 101 it additionally requires the fragment to be present, so the
answer text is bound to both the inventory and the source bytes. The
recomputation in step 4 means the stored flag cannot lie about the file, so the
guard is not a self-referential hash tautology.

Honest observation: `solutionFragmentInSource` is `false` for 104 and 105.

- 104 — the shipped candidate answer intentionally differs from the recorded
  answer, because the character-printing repair replaced it. The gap is recorded
  as a flag, not hidden.
- 105 — the recorded answer is a one-line static method; the fixture reformats
  it across lines.

Both flags are asserted to match reality, so neither is a silent omission. Only
001 and 101 carry the hard presence requirement, which is exactly what root
asked for.

Task hash guards are preserved: `originalTaskSha256` and `originalFieldSha256`
still bind to the inventory, and `originalAnswerFragment` is still recorded.

## Gates

| Gate | Result |
| --- | --- |
| `python build_batch_a.py` | 10 cases written |
| `python validate_batch_a.py` | **306 checks, ALL INTEGRITY CHECKS PASSED**, exit 0 |
| `python selftest_validate_batch_a.py` | clean baseline plus **17 negative controls**, all detected, exit 0 |
| `ste-lint-zh.py candidate-corrections-zh.md` | 0 hard violations at 40 and at 25 |
| `ste-lint-zh.py` on the 104 prompt text | 0 hard violations at 25, 22 chars |

New negative controls added by this repair: replaced answer fragment, null
solution fragment, fragment hash mismatch, and source losing the answer.

## Frozen bytes

| Artifact | SHA256 |
| --- | --- |
| `build_batch_a.py` | `cb7ddb5ed039a5c3e081958fab0f974cd40aee6167dbc36ac487a9f991a8c126` |
| `validate_batch_a.py` | `a5ba016161b26da416535852806007404969dd4de450b64edcece4fd3c0428fd` |
| `selftest_validate_batch_a.py` | `caa8c46bab785d374e9d555810715a9f39e8df92af2b1ce4f84b4f1efe33b9be` |
| `manifest.json` | `c93745f10f5206d8296fd771921812d0ee8098f2e3753e6c31eea10669c49a8b` |
| `batch-a-report.md` | `5912712e59a5824405244110d5499c960aa587ee1c4f1080522e152e3c88fdd4` |
| `candidate-corrections-zh.md` | `d56f12db4e14f81b6257d961788b5360079cb5221d7c92ff84d2277c2d297dd5` |
| `cases/java-exercise-001/Main.java` | `6f105d32158eea86de7d174a61fea16cc746b5a0882abbaa2e74a6b08658ede9` |
| `cases/java-exercise-101/Main.java` | `06b28920572d8801118f9a7a3df907d3a5764d8917ec98c49d6517d39131604d` |
| `cases/java-exercise-104/Main.java` | `111b6beadd60c1b61fc3292188aded28d2705640a67f1a96049d8707bd30bc1c` |

001 and 104 sources are byte-identical to the reviewer's snapshot, so the
reviewer's content verification for them still holds. Only the 101 source
changed, plus the manifest, validator, selftest, report and Chinese record.

## Downstream refreeze required

Batch B froze these A artifacts by hash, so the B guards must be refreshed
before B is called source-ready again:

| B `frozenBatchA` key | Old | New |
| --- | --- | --- |
| `manifest.json` | `affe8f71…` | `c93745f1…` |
| `batch-a/cases/java-exercise-001/Main.java` | `6f105d32…` | `6f105d32…` (unchanged) |
| `batch-a/cases/java-exercise-101/Main.java` | `80a73dc0…` | `06b28920…` |
| `batch-a/cases/java-exercise-104/Main.java` | `111b6bea…` | `111b6bea…` (unchanged) |

Refresh the recorded hashes only; do not edit B content. The probe (p6) guard
needs the same refresh if it froze any A artifact.

## Limits

- Structural, assembly and hash results only. Nothing here proves the Java
  compiles, runs, or produces the listed stdout.
- The N1 fix is a source reading: `intern()` on a value that is not stored leaves
  `joined` unchanged. A Java 17 run must confirm the printed `true` and
  `joinedEq=false`.
- Host execution would not establish OHOS behavior.
