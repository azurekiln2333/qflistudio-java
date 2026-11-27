# Java contextual exercise audit — October 24, 2026

## Scope and evidence boundary

This is a source-only audit requested by the Java root. It changes this report
only. No JDK, Dart/Flutter SDK, build, device, native process, shared source,
shared test, asset, index, or product file was changed or executed.

The 280 tutorial `tasks` are distinct from the 280 primary `code`/`output`
programs. Every task's prompt, hint and answer was inventoried from the current
legacy asset. The authored answers for 101–280 were read, with paired primary
programs inspected for the concrete findings below. The 99 generated fallback
instructions were identified exactly. This is not an exhaustive proof of every
answer's semantic correctness, and no compile or runtime result is inferred.

Current inputs:

| Input | SHA-256 |
| --- | --- |
| `core/assets/tutorials/java.json` | `e9b89f7488bde9afb75c870eb3c450cb94234aa075e61160b8a737d8f1732732` |
| `core/assets/content/tutorials.json` | `7d858d27e440cb0de93cbfa2cd2469ed99005c3cedf6a846d95ebbb355f694ba` |
| `core/tool/java_content/java_topics.dart` | `ca24430249d5851a5c593220c3ba1d179ee3550340a299831529959deb58ac36` |
| `core/tool/java_content/java_topics_collections.dart` | `696cddb217a8aea83080ad2eb55f2b9445cad43ab45dd4c09a8196a3a4f2cfbf` |
| `core/tool/java_content/java_topics_io_time.dart` | `bcd407e131feeb6a646e9aa0921b8ae710b2bd4906930577fea3a1123c3ad2a7` |
| `core/tool/java_content/java_topics_language.dart` | `a930f9f5b1b1be723e9767058b76907047c1f35a2e787b5169311aa558f70c51` |
| `core/tool/verify_java_content.dart` | `9074599d9fa6d96343f6c65bee70aaf855585752bd4e900a655b16588b405d17` |
| `core/test/java_content_test.dart` | `1649c41edb0733bd3dea841ad3acdd9c7fe72d4afa0d73eb8746baf38a30db9f` |

`core` means `D:/MyNewProjects/qfli_studio_core`. The aggregate asset is shared
and contains other owners' work; its hash is an observation, not a Java-only
publication candidate. The Java scalar candidate for 107/161 remains separately
owned by the parent.

## Inventory and present coverage

There are exactly 280 lesson task objects, one per stable ID 001–280. None of
their answers is a complete `class Main` program. They must not be submitted
individually to javac and labelled failed merely because they are contextual.

The following mutually exclusive editorial categories describe the answers;
they do not represent executed or passing cases.

| Category | Count | Topic IDs |
| --- | ---: | --- |
| Generated concept-specific edit instruction, no concrete solution | 99 | 002–100 |
| Java-shaped contextual expression, statement, method, or replacement fragment | 76 | 001, 101–160, 161–167, 169–170, 173, 177, 182, 208–209, 212 |
| Explicit schematic code with an unresolved placeholder | 1 | 181 (`builder.append(...)`) |
| Explanation/predicted result or prose mixed with inline code | 104 | 168, 171–172, 174–176, 178–180, 183–207, 210–211, 213–220, 221–280 |

For 002–100, the exact answer pattern is: change one value related to the
topic's first concept, then rerun. This is an open-ended task, not a particular
testable Java solution. Its educational specificity is weaker than the added
authored tasks; counting the original program's existing pass as the exercise's
pass would be misleading.

The historical 280-program / 1120-mirror gate checks primary program source,
expected output and input fixtures. `tool/verify_java_content.dart:71–72` uses
`topic.code` and `topic.output`; the in-app catalog executes `snippet.code`
(`lib/java_catalog_audit.dart:204`). Neither compiles contextual task answers.
The new `java_content_test.dart:157` group checks all exercise objects,
generation parity and adapter preservation. Those are useful integrity checks,
not compilation or semantic execution of the exercises.

Topics 107 and 161 are already corrected in current source/assets and in the
parent's narrow review candidate. This audit does not reopen or rewrite them.

## Concrete behavior gaps to repair

These findings are derived from the exact paired source and answer. The
counterexamples below are proposed acceptance cases, not executed Java evidence.

| ID | Concrete gap | Smallest useful repair and acceptance |
| --- | --- | --- |
| 112 | Prompt asks to extract `host` from `host=localhost`, but the named `value` group remains `[0-9]+`. It cannot match that host. The original collector is `Map<String,Integer>` and parses every value as an integer. | Make the exercise explicitly collect string values (or isolate a host-specific matcher), use named groups that accept `localhost`, and assert `host=localhost` while retaining numeric port extraction as appropriate. |
| 115 | The weighted-distance answer changes only the recurrence. The existing initial row is `previous[j] = j` and initial column is `current[0] = i`, retaining cost 1 for the empty-string boundaries. | Set the boundary costs to `2*j` and `2*i` as well. Assert `distance("", "abc") == 6`, `distance("abc", "") == 6`, replacement cost 1, and mixed operations. |
| 130 | The answer adds `{` to the opening-bracket branch only. The closing branch still recognizes only `)` and `]`, and its mismatch predicate has no `}` case. | Show all three edits. Assert `{}` and `{[()]}` accepted, `{]` rejected, lone `}` unexpected, and lone `{` unclosed. |
| 152 | The answer promises all invalid configuration values map to 0, but `chars().allMatch(...)` accepts the empty string and `Integer.parseInt` rejects both `""` and a decimal beyond int range. | Use an explicitly total parser, returning an empty Optional/0 on parse failure; define whitespace/sign behavior. Test missing, empty, alphabetic, `2147483648`, and valid `30`. |
| 187 | Replacing the single shared `iv[11] = 7` with 8 changes encryption and every decryption to the same new IV, so successful decryption still succeeds. The answer describes using a different IV only for decryption, which the prompt does not specify. | Preserve the encryption IV and clone/mutate a separate decryption IV. Catch the authentication failure around that actual decryption. Test same-IV success and altered-IV rejection independently of ciphertext tampering. |
| 207 | Prompt asks literal replacement of `1+1` by `2`; the answer instead quotes `"$2"` and produces literal `$2`. Its `Matcher` identifier is also absent from the paired imports. | First answer the stated replacement with `"2"`. Add a separate explicit `$2` example with `Matcher` imported/qualified to teach replacement quoting; assert exact results for each. |
| 220 | Prompt requires both magic and version validation. The answer writes both but only describes checking the magic. | Show both reads/checks and reject an unsupported version. Test valid round-trip, bad magic, bad version, truncated header, and original record CRC rejection. |
| 252 | Prompt tells the learner to remove the trailing throw after adding Triangle. The answer itself correctly says Java 17 still requires a terminal return/throw after the `instanceof` chain. Following the prompt literally leaves a missing-return path. | Keep the throw in the successful exercise and say why. If removal is an intentional compile-negative lesson, label it as expected javac rejection and separately provide the compiling completion. Add Triangle to `permits`, the record, a branch and actual sample instances. |
| 273 | The instruction to compare `heap.peek() < value` before adding omits the initial fill and k=0 branches. On the initially empty heap, unboxing `peek()` can fail; admitting a larger value also still requires removing the smallest retained value. | Provide the full bounded-heap alternative: fill while size<k, otherwise compare/replace, and define k<=0. Assert empty input, k=0, k=1, k>n, duplicates and equivalence to sorted Top-K. Do not assert that every admitted replacement avoids deletion. |
| 276 | With capacity 3, the existing `containsB` print occurs before `put("d",4)`, so it remains true at that line. `b` is only removed later; the answer says `containsB` becomes false without moving or adding that observation. | Give the full expected timeline, or add an explicit post-`put d` membership print. The pre-eviction membership is true and the final order is `[c, a, d]` with b absent. |
| 277 | Removing path compression alone does not turn sequential unions into a chain: union-by-size remains. `union(0,1), union(1,2), ...` attaches each new singleton under the existing root, so `find(5)` does not traverse five parents. | Compare the actual balanced policy, or explicitly introduce a separate deliberately naive link policy to demonstrate a chain. Assert parent links and counted traversals for each policy instead of claiming chain behavior from removing compression alone. |

Useful additional completeness corrections:

| ID | Source observation | Recommended clarification |
| --- | --- | --- |
| 101 | `joined.intern() == literal` prints true, but does not change the variable `joined` to point at `literal`, as the prompt says. | Assign `joined = joined.intern()` before testing, or ask only to compare the interned result. |
| 104 | The answer prints the integer code point with `println(cp)`, while the prompt asks to print the filtered supplementary characters. | State that decimal code points are intended, or construct/print `new String(Character.toChars(cp))` and assert the actual character. |
| 111 | Hint says replace `isLetterOrDigit` with `isDigit`; answer shows only the left-side branch, although the right side needs corresponding treatment. | Show the complete symmetric branch change and define whether nondigits are skipped or rejected. |
| 164 | Answer calculates a byte sum but emits neither matching filenames nor the sum, although the prompt requests output and a total. | Show a fresh try-with-resources walk, ordered matching names and a visible total. Do not reuse an already consumed Stream. |
| 170 | Prompt requests remaining after each of three gets; answer prints three byte values, then remaining once. | Print/verify remaining 2, 1, 0 after the three reads. |
| 173 | Answer shows decoding only, whereas the exercise changes the writing protocol too. `StandardCharsets` also needs an import/qualification. | Provide both paired changes and a bounded length check before allocation. A >65535-byte fixture should round-trip. |
| 181 | `builder.append(...)` is intentionally schematic, not valid Java source. | Supply an actual byte-to-two-hex-digits expression before creating a compile/run fixture. |
| 184 | Identical bytes cannot be distinguished by permutation; the hint acknowledges this but the answer switches to different bytes without answering the first experiment. | State unchanged input/checksums for the all-identical case, then give a distinct-byte swap vector and exact values for a second experiment. |
| 204 | “Reverse append” is ambiguous: the desired output preserves source order with descending labels, not reversed match order. | Keep Matcher traversal in source order and decrement a precomputed count. Assert `3.a 2.b 1.c` and non-word separators preserved. |
| 205 | The prompt displays Java `split("\.")`, which is an illegal Java string escape; its answer correctly displays `split("\\.")`. | Use the valid Java spelling in the prompt as well. |
| 251 | After removing the defensive copy, the existing mutation succeeds; the `membersReadOnly=true` line disappears rather than printing a new false value. The answer also does not state `same=false`, requested by the prompt. | Record the exact changed output and demonstrate the shared list mutation explicitly. |
| 271 | The hint says the pivot is always at the right after partition. With the descending input, a minimum pivot first moves left; it is the extreme/one-element partition property that matters. | Explain alternating extremes and assert exactly four partition calls for five distinct already ordered elements. |

## Context assembly gaps, separate from wrong algorithms

Missing enclosing context is not, by itself, a defect in a short teaching answer.
It is a barrier to automated proof and sometimes needs clearer learner guidance.

Examples that cannot be verified by appending the answer to `main`:

- 105 adds a class-level method; 117 adds another class-level method; 157 adds a
  `DisjointSet` member. Their insertion scopes differ from statement tasks.
- 106/108/110/116/123 assume named input variables to introduce in a fixture.
- 109 introduces `parts` where the paired main already has a `parts` local;
  this is a replacement, not an append operation.
- 114 changes `search` from `List<Integer>` to an int result. It must change the
  declaration, no-match return and callers, not just the shown inner return.
- 119 provides character counting but omits the conversion of counts into a
  collision-free key and the actual method return; constrain to lowercase ASCII
  or address other characters explicitly.
- 122 uses `Node`/`node`, whereas the paired example has `Deque<String>` and no
  Node type. A BFS extension needs its own declared graph/node context.
- 151 changes the example's Optional<String> use case to an undefined list and
  `ArrayList`; provide the new list type/import and a creation counter to prove
  laziness rather than pretending this expression directly replaces the String
  fallback in the unchanged program.
- 154's answer calls `fromMemory()`, but the paired source declares `fromCache()`.
  Rename consistently or state that the memory supplier is newly introduced.
- 159 requires tracked `bestStart`/`bestLength`, a String return type, and updated
  callers; the current method has only int `best`.
- 160's answer references `documents` outside the existing search method's scope,
  changes `List<Integer>` to `List<String>`, and must retain the empty-query/null
  behavior. Add an explicit parameter and complete return handling.
- 190 uses a nonexistent `sha256` helper; define it and state that hashing does
  not remove variable-input-length hashing costs. The answer alone does not prove
  end-to-end constant time.
- 193's `entry` must be created and timestamped inside `put()` before
  `putNextEntry`; `LocalDateTime` needs an import if that variant is used. Test
  archive bytes under a declared timezone instead of inferring reproducibility
  from identical extracted content.

These points require explicit fixture transformations or improved full solutions,
not an indiscriminate “answer did not compile standalone” failure list.

## Practical context-aware verification design

A host and OHOS harness is practical, but it needs authored cases. A heuristic
that appends every answer to a generated main would mis-test methods, return
replacements, prose, expected exceptions and compile-negative lessons.

1. Keep a Java-owned declarative exercise-case manifest. Bind each case to stable
   tutorial/task ID plus the exact primary-source, prompt, hint and answer hashes.
   Explicitly list every ID: implemented, prose/open-ended pending, or deliberate
   compile-negative. Never derive the expected total from a filtered input.
2. Express context as exact unique-anchor replacements/insertion scopes, declared
   imports/helpers/input fixtures and assertions. Fail if an anchor is absent,
   repeated or source hashes drift. Prefer a complete authored resulting source
   for structural changes; retain its relationship to the published answer.
3. Resolve all source and output paths under a fresh owned scratch directory.
   Read catalog assets only. Never patch the user's project or the core asset in
   order to run an exercise. File exercises use generated fixtures and their own
   sandbox; tests that intentionally damage data do so only inside that sandbox.
4. Separate compile/run outcomes: positive runnable solution, expected compile
   rejection (e.g. final-class extension in 253), expected caught runtime failure,
   and prose claim needing a concrete implementation. Match expected diagnostics
   by stable compiler code/essential meaning rather than localized full text.
5. Execute with the existing bounded Java runner: actual Java17/javac17 probes,
   release17, no annotation processors, deterministic host locale/timezone,
   bounded output/time and confirmed actual exit before deleting scratch. Keep
   failed cleanup ownership and abort the run if termination is unconfirmed.
   Tests deliberately run learning code; they are not the no-execution analyzer.
6. For each answer, test the stated behavior and a discriminating edge case.
   Examples: 115 empty strings, 152 empty/overflow numeric configuration, 130
   mismatched closing braces, 273 empty/k0 initialization, 277 balanced-vs-naive
   union. A fixture that merely reruns the unchanged primary example is invalid.
7. Export per-case JSON containing input hashes, transformation/resulting-source
   hashes, exact runtime/ABI, exit/output/diagnostics, assertion outcomes, cleanup
   confirmation and explicit completion. Preserve first failures and later fixes.
8. Reuse the same authored resulting sources/assertions in a bundled in-app audit
   after a source-bound signed HAP is available and an exclusive OHOS handoff is
   granted. Host fixture success is not device evidence; old primary-catalog
   280/1120 results cannot close these new exercise cases or physical ARM64.

Suggested first batch: correct and verify the eleven concrete behavior gaps
above, then structural cases 114/119/159/160 and I/O/protocol cases 161/173/220.
Expand to all authored 181 tasks using explicit transformations. The 99 fallback
tasks require a declared editorial decision: retain them as open-ended practice
with no executable-solution claim, or author a concrete variant and expected
behavior for each before claiming exercise execution coverage.

The all-eleven-product umbrella and all outstanding OHOS gates stay open. This
report establishes a source review and executable-test design, not a new passing
catalog, exercise, host or device gate.
