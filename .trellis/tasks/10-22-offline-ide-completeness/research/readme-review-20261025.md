# README fact and language review — 2026-10-25

Reviewer: Trellis CHECK sub-agent (own report; the independent reviewer writes a
different file).

Status: actionable corrections below. Root owns the final unified factual scope.

Revision 2 (same day): applied the verifier-unit correction from root. The
verifier groups identical payloads, runs 280 unique primary programs, and
attributes the results across 1120 catalog snippet entries. This report no
longer says 1120 independent executions or assertions. Revision 2 also removes
the claim that the analyzer commands pass today; this review ran no SDK gate.

Revision 3 (same day): root integrated the fixes. This revision records the
integrated hashes, the compact recheck result, and the one regression that
survived integration.

Revision 4 (final compact review): root declared the versions final. They are
byte-identical to revision 3. Re-verified: both lint modes, six fenced code
blocks, eighteen link targets, five dated target rows. One blocker remains, T9.

Revision 5 (release): root fixed T9 on `README.zh-TW.md:3`. Strict-25 lint holds
at 0 findings. No other text changed from snapshot B. Status: PASS. This review
assignment is released.

## Review contract

- Read-only. No README, product or core file was edited by this reviewer.
- No SDK, JDK, WSL, build, emulator, device, git, staging or commit job ran.
- Facts come from the published checkout at `HEAD acb3d5a`, the working-tree
  source, task research evidence, and the committed native build recipes.
- Everything below is a claim about what the files said at review time.

Snapshot A, first read (working tree, uncommitted):

| File | Lines | SHA256 (first 16) |
| --- | --- | --- |
| `README.md` | 106 | `7ac16eed868080af` |
| `README.zh-TW.md` | 105 | `7891579ec2680acd` |
| `README.en.md` | 146 | `295eb8ef4112a3ee` |

Snapshot B, final root versions (working tree, uncommitted). Revision 5 confirms
PASS. Only the T9 line changed from revision 4; the other two files are
byte-identical.

| File | Lines | SHA256 |
| --- | --- | --- |
| `README.md` | 169 | `6935fd0a6a082e548c5d58deadae97302a9c638fe998a6c6c6d78820f6e043cd` |
| `README.zh-TW.md` | 169 | `5b6bfd55f12b3fcc8fd351f0e8abae40d7dbfa5d7536f2dbe77c432e1f13541c` |
| `README.en.md` | 163 | `d52c431822315a873adab60f7ae6f79dbc73839d977f2797a9bcd23638d74b25` |

Line numbers below refer to snapshot A. Snapshot B moved and reflowed the text,
so match on quoted text.

## Mechanical checks run

Rows give the snapshot B values, with snapshot A in brackets where the number
changed.

| Check | Command | Result |
| --- | --- | --- |
| Controlled Chinese, default 40-char limit | `python scripts/ste-lint-zh.py README.md` | 0 hard violations, 1137 chars [1004], exit 0 |
| Controlled Chinese, default limit | `python scripts/ste-lint-zh.py README.zh-TW.md` | 0 hard violations, 1178 chars [933], exit 0 |
| Controlled Chinese, instruction limit | `python scripts/ste-lint-zh.py --max-chars 25 README.md README.zh-TW.md` | 0 hard violations, 2315 chars [1937], exit 0 |
| Local Markdown links | manual `Test-Path` on every target | all 8 targets exist, including `LICENSE` |
| Cross-language links | manual | every file links the other two |
| Traditional Chinese form | scan for common Simplified glyphs in `README.zh-TW.md` | 0 hits |
| Semi-colon joined actions | scan for `；` / `;` | 0 hits |
| Fenced code blocks, all three files | extract and compare | 6 blocks each, all byte-identical |
| Dated target rows | manual compare | 5 rows each, same dates, systems, APIs and ABIs |
| Link targets, all three files | extract and `Test-Path` | 18 references, all resolve |

The linter splits sentences on `。！？!?；;` only. It does not split on `，` or
`、`. It also does not detect two actions inside one sentence. The length rule is
therefore satisfied, and the one-action rule still needs the manual review given
below.

## Claims verified true

Do not re-check these.

- Nine Java tool cards and nine shared cards: `test/java_tools_wiring_test.dart`
  asserts `javaTools` length 9 and `commonTools` length 9.
- 280 tutorials, 280 examples, 1120 catalog snippet entries:
  `java-ohos-x64-catalog-final.json` reports `inventory.counts.* = 280`,
  `snippetCount = 1120`, `passedPayloads = 280`, `deviceGatePassed = true`.
  The verifier groups identical payloads, so 280 unique programs are executed
  and their results are attributed across the 1120 entries.
- Desktop host run: `java-final-host17-rerun.json` records `wsl-host`,
  distribution `qfli-java-build`, `javac 17.0.20.1`, `passedPayloads = 280`,
  `verifiedSnippetCount = 1120`.
- HarmonyOS x86_64 device: same catalog report records `ohos`, `amd64`,
  `OpenJDK 64-Bit Zero VM`, `17.0.20-internal`, `startedAt 2026-10-22`.
- HarmonyOS diagnostics and debugger counts:
  `java-ohos-x64-runtime-acceptance.json` holds 26 `diagnostics.checks` and 16
  `debugger.checks`, all true, plus `cleanupConfirmed = true`.
- HarmonyOS system identity `7.0.0.107` and API 26: `java-final-handoff.md`.
- 2026-09-30 HarmonyOS x86_64 eight checks on OpenHarmony 6.1.1.125 API 24:
  `native/openjdk/README.md` "Verification On 2026-09-30".
- 2026-10-02 Android x86_64 eight checks on API 37 with 16 KiB pages:
  `native/openjdk/README.md` "Android x86_64 Verification On 2026-10-02".
- Android HotSpot server and HarmonyOS Zero: `native/openjdk/README.md` table and
  the staged image release members.
- JDK lookup order `QFLI_JAVA_HOME`, `JAVA_HOME`, `PATH`: `_findJdk` in
  `lib/java_runner.dart`.
- `--release 17`, 60-second compile timeout, 512 KiB compiler output limit,
  skip of dot directories and `build`, JAR scan under `lib/` and `libs/`,
  temporary class output, `input.txt`: `lib/java_runner.dart`.
- Direct debugger page reads saved sources only: header comment at
  `lib/java_debugger_page.dart:10-11`.
- Offline profile: `lib/main.dart:41 isOffline: true`.
- Spring Boot state: `lib/spring_boot_bundle.dart` and
  `tools/prepare_spring_boot.ps1` are tracked, `assets/spring_boot/3.5.16` holds
  29 files and is git-ignored, and `lib/main.dart:33` lists only
  `ProjectTemplate.empty` and `ProjectTemplate.java`.
- The removed binding-check block is correct: `test/test_java_ohos_binding.py`
  and `tools/verify_java_ohos_binding.py` are untracked.
- "Shared-editor debugger acceptance remains pending": `lib/main.dart:36`
  registers `JavaStudioDebugger`, and
  `java-shared-debugger-integration.md` keeps the device gate open.

## README.md (Simplified Chinese)

### S1 — One sentence holds two actions (blocking, guide rule)

The localization guide states: "Use two sentences for compiling a project and
starting its entry class. Do not combine those actions merely because they fit
the length limit." The file breaks that rule in eight places.

| Line | Current | Suggested |
| --- | --- | --- |
| 5 | `它用 `javac` 编译，用 `java` 运行。` | `它用 `javac` 编译。它用 `java` 运行。` |
| 9 | `在设备上写 Java 并运行。` | `用户在设备上写 Java。程序在设备上运行。` |
| 14 | `运行：`javac` 编译项目内全部 `.java`，再由 `java` 运行入口类。` | `运行：`javac` 编译项目内全部 `.java`。然后 `java` 运行入口类。` |
| 18 | `检查：编译未保存的缓冲区，错误定位到源码。检查不写源码，也不运行程序。` | `检查：编译器编译未保存的缓冲区。错误定位到源码。检查不写源码。检查不运行程序。` |
| 20 | `终端：可直接输入 `javac` 与 `java`，走同一条 JDK 路径。` | `终端：用户可直接输入 `javac` 与 `java`。两者走同一条 JDK 路径。` |
| 23 | `离线：应用标记为离线，原生入口拒绝远程路由。` | `离线：应用标记为离线。原生入口拒绝远程路由。` |
| 50 | `入口类由所选文件决定，包名从源码读取。编译产物写入临时目录，运行结束后删除。` | `入口类由所选文件决定。包名从源码读取。编译产物写入临时目录。运行结束后程序删除它。` |
| 54 | `先构建并暂存平台镜像，再打包应用。` | `先构建平台镜像。再把镜像暂存到平台目录。最后打包应用。` |

### S2 — `目录` names two concepts (blocking, one term per concept)

`目录结构` at line 25 means a directory tree. `目录验收` at line 69 and
`运行目录` at line 85 mean the tutorial catalog. The Traditional file already
uses `內容目錄`; use `内容目录` here.

- Line 69: `目录验收在共享内核仓库运行：` → `内容目录验收在共享内核仓库运行：`
- Line 85: `三个入口在真实设备上运行目录、JDK 与调试验收。` →
  `三个入口在真实设备上验收内容目录、JDK、诊断与调试。`

Line 85 also drops diagnostics, which the runtime acceptance harness covers.

### S3 — `1120 条断言` misstates the measured unit (blocking, evidential)

The verifier groups identical payloads. It executes 280 unique primary programs.
It then attributes each result across the 1120 catalog snippet entries. The
field is `verifiedSnippetCount`, and `passedPayloads` stays 280. So 1120 is not
a count of independent executions, and it is not a count of assertions.
`断言` names a third concept and inflates the reading.

- Line 75: `这个命令检查 280 个主题与 1120 条断言。` →
  `这个命令检查 280 个主题。它运行 280 个唯一主程序。结果覆盖 1120 条目录片段。`
- Line 91: `运行 280 个程序与 1120 条断言` →
  `运行 280 个唯一主程序，结果覆盖 1120 条目录片段`
- Line 92: same replacement as line 91.

### S4 — Desktop row hides its scope (blocking, exactness)

Line 91 reads `同日 235 个应用测试与静态分析通过。`. This joins two gates and
gives no command.

Suggested: `同日 `flutter test` 通过 235 项。`dart analyze` 未报告问题。`

### S5 — HarmonyOS diagnostics count is missing (should fix)

Line 92 reads `该次运行还通过诊断与 16 项调试器检查。`. The report holds 26
diagnostics checks.

Suggested: `该次运行还通过 26 项诊断检查与 16 项调试器检查。`

### S6 — One check type named three ways (should fix)

Line 93 says `8 项应用内冒烟检查`. Line 95 says `8 项原生检查`. Both describe the
same eight `jdk_smoke` checks that the native README calls in-app JDK checks.

Use `8 项应用内 JDK 检查` in both rows.

### S7 — `已提交` describes git state, not the product (should fix)

Line 102 reads `准备脚本与本地 JAR 组装代码已提交。`. A README should not track
commit state, because the claim breaks on the next change.

Suggested: `准备脚本与本地 JAR 组装代码可用。界面模板尚未接入。`

### S8 — JDK version needs the exact host build (minor)

Line 91 gives `OpenJDK 17.0.20.1`, which matches the host report. Keep it. The
HarmonyOS row must stay `17.0.20-internal`, so a reader does not read one build
as the other.

### S9 — `flutter analyze` versus `dart analyze lib test` (minor, parity)

Line 63 runs `flutter analyze`, and the English file runs `dart analyze lib test`.
The 2026-10-22 logs record a clean result for the tested source. This review ran
no analyzer, so it cannot say the commands pass today. Pick one command for all
three files.

## README.zh-TW.md (Traditional Chinese)

### T1 — Platform section diverged from Simplified (blocking, R14)

R14 requires the same supported scope and confidence in the three files. The
Simplified platform section now carries desktop version and counts, the
HarmonyOS device and system, and the Android page size. The Traditional section
still reads `桌面端：主機 JDK 17 與單元測試已通過。` and lists a 2026-09-30 row
that Simplified dropped.

Re-translate the Simplified section after S1 to S6 land. Do not port the current
Simplified text, because it still carries S1 to S6.

### T2 — Two actions in one sentence (blocking, same rule as S1)

| Line | Current | Suggested |
| --- | --- | --- |
| 5 | `它用 `javac` 編譯，用 `java` 執行。` | `它用 `javac` 編譯。它用 `java` 執行。` |
| 9 | `在裝置上寫 Java 並執行。` | `使用者在裝置上寫 Java。程式在裝置上執行。` |
| 14 | `執行：`javac` 編譯專案內全部 `.java`，再由 `java` 執行入口類別。` | `執行：`javac` 編譯專案內全部 `.java`。然後 `java` 執行入口類別。` |
| 18 | `檢查：編譯未儲存的緩衝區，錯誤定位到原始碼。檢查不寫原始碼，也不執行程式。` | `檢查：編譯器編譯未儲存的緩衝區。錯誤定位到原始碼。檢查不寫原始碼。檢查不執行程式。` |
| 20 | `終端機：可直接輸入 `javac` 與 `java`，兩者走同一條 JDK 路徑。` | `終端機：使用者可直接輸入 `javac` 與 `java`。兩者使用同一條 JDK 路徑。` |
| 23 | `離線：應用標記為離線，原生入口拒絕遠端路由。` | `離線：應用標記為離線。原生入口拒絕遠端路由。` |
| 50 | `編譯產物寫入臨時目錄，執行結束後刪除。` | `編譯產物寫入臨時目錄。執行結束後程式刪除它。` |
| 54 | `先建置並暫存平台映像，再封裝應用程式。` | `先建置平台映像。再把映像暫存到平台目錄。最後封裝應用程式。` |

### T3 — Mainland phrasing in Traditional text (blocking, manual review)

| Line | Current | Suggested |
| --- | --- | --- |
| 5 | `介面來自同層的共享核心` | `介面來自同層級的共享核心` |
| 50 | `它跳過點目錄與 `build`` | `它跳過以點開頭的目錄與 `build`` |
| 67 | `這兩個命令跑靜態分析與單元測試。` | `這兩個命令執行靜態分析與單元測試。` |
| 85 | `用完請重裝 `lib/main.dart`。` | `用完請重新安裝 `lib/main.dart`。` |

`跑` and `重裝` are Mainland colloquial forms. The rest of the file uses
Traditional Taiwan vocabulary correctly, including `偵錯`, `呼叫堆疊`,
`區域變數`, `中斷點`, `緩衝區`, `套件名稱` and `配接器`.

### T4 — `1120 條斷言` (blocking, same reason as S3)

Replace `1120 條斷言` with the grouped-payload wording.

- `這個命令檢查 280 個主題。它執行 280 個唯一主程式。結果覆蓋 1120 條目錄片段。`
- Platform rows: `執行 280 個唯一主程式，結果覆蓋 1120 條目錄片段`

### T5 — Spring Boot meaning differs from Simplified (blocking, parity)

Traditional reads `準備腳本與相依清單已發佈。`. Simplified says the local JAR
assembly code is committed. `相依清單` names the lock file, not the assembly
code. `已發佈` also claims git state.

Suggested: `準備腳本與本機 JAR 組裝程式碼可用。介面範本尚未接入。`

### T6 — `已發佈提交` claims git state (should fix)

`以上結果對應當時的已發佈提交。` → `以上結果對應當時的原始碼。`

### T7 — Card count wording (minor)

`Java 卡 9 張，通用卡 9 張` → `Java 卡片 9 張，通用卡片 9 張`.

### T8 — Keep the `內容目錄` wording (no action)

The Traditional file already separates `目錄結構` from `內容目錄`. Snapshot B
keeps that separation, and Simplified adopted it. Closed.

### T9 — Language-switcher label used a Simplified glyph (closed)

Snapshot B line 3 read `[简体中文](README.md) · [English](README.en.md)`.
`简体中文` carries the Simplified forms `简` and `体` inside the Traditional file.

Revision 5 line 3 reads `[簡體中文](README.md) · [English](README.en.md)`.
The Traditional-form scan now reports 0 hits. Closed.

## README.en.md (English)

### E1 — `1120 assertions` (blocking, same reason as S3)

The table row reads `280 of 280 passed, 1120 assertions`. Replace with
`280 of 280 unique programs passed, covering 1120 catalog snippet entries`.
The verifier groups identical payloads, so 1120 is an attribution count, not an
execution count.

### E2 — Host JDK build must match the report (blocking, evidential)

The row names `OpenJDK 17.0.20`. The host report records `javac 17.0.20.1` on WSL
distribution `qfli-java-build`. Keep the HarmonyOS row at `17.0.20-internal`.
Use `OpenJDK 17.0.20.1` for the desktop row.

### E3 — HarmonyOS row lacks its system and check counts (blocking, exactness)

The row scope says `diagnostics and the Java-local debugger` and the result says
`device checks passed`. Add the system and the counts so the row is checkable.

Suggested scope: `280 programs, 26 diagnostics checks, 16 debugger checks,
HarmonyOS 7.0.0.107`.
Suggested result: `280 of 280 passed, all checks passed`.

`Java-local debugger` also names a concept the other two files call the Java
debugger. Use `Java debugger`.

### E4 — 2026-09-30 row lacks its system (should fix)

Add `OpenHarmony 6.1.1.125` to the target cell.

### E5 — Two names for the same eight checks (should fix)

`Eight in-app smoke checks` and `Eight in-app JDK checks` name the same
`jdk_smoke` run. Use `Eight in-app JDK checks` in both rows.

### E6 — `makes no network calls` is not literal (blocking, precision)

`lib/java_debugger.dart:630` starts `-agentlib:jdwp=...address=127.0.0.1:$port`.
The app opens a loopback socket and makes no remote call. A reader can read the
current sentence as false.

Suggested: `The app needs no network access.` and
`Debugging uses a local loopback socket only.`

### E7 — Missing parity blocks (blocking, R14)

The English file must state the same supported scope and confidence. Add these
items, which the two Chinese files already state:

| Missing | Source of truth |
| --- | --- |
| 280 bundled tutorials and examples, from the shared content package | `README.md:22` |
| Nine Java tool cards and nine shared cards | `java_tools_wiring_test.dart` |
| 60-second compile timeout and 512 KiB diagnostic output limit | `lib/java_runner.dart:17-18` |
| JDK 25 can compile on a host, and such a run is not target evidence | `README.md:46` |
| The catalog acceptance command `dart run tool/verify_java_content.dart <JDK17_HOME>` in the shared-core repository | `README.md:69-75` |
| The catalog and runtime acceptance entries beside `jdk_smoke` | `README.md:79-85` |
| iOS and Web cannot run Java | `README.md:97` |
| Spring Boot dependency set and prepare script are available, and the project template is not wired | `README.md:102` |

### E8 — Setup command differs (minor)

The Setup block runs `flutter run -d DEVICE_ID` and then explains the no-`-d`
form. Both Chinese files run `flutter run` and then name the target device. Use
one form in all three files.

## Cross-language parity result

| Item | Simplified | Traditional | English |
| --- | --- | --- | --- |
| Purpose section | yes | yes | no |
| Tool card counts | 9 + 9 | 9 + 9 | missing |
| Tutorial count 280 | yes | yes | missing |
| JDK 25 caveat | yes | yes | missing |
| Timeout and output limit | yes | yes | missing |
| Catalog acceptance command | yes | yes | missing |
| Device acceptance entries | 3 | 3 | 1 |
| iOS and Web note | yes | yes | missing |
| Spring Boot pending item | yes | yes | missing |
| Exact dates, targets and scopes | detailed | vague | detailed table |
| Later-source validation sentence | yes | yes | yes |
| Debugger acceptance pending | yes | yes | yes |

R14 closed. Every parity cell is present and specific in the final versions.

## Recheck after root integration

Snapshot B closed every blocking item from revision 1 except T9, and revision 5
closed T9.

| Item | Snapshot B state |
| --- | --- |
| S1, T2 one action per sentence | Closed. Every former pair is now two or more sentences, including `它用 `javac` 編譯原始碼。` and `程式從所選檔案決定入口類別。` |
| S2 `目錄` overload | Closed. `目錄結構` names the tree, `內容目錄` names the catalog. The scan finds no bare catalog `目錄`. |
| S3, T4, E1 the 1120 unit | Closed. `驗收涵蓋 280 個主題主程式。這些程式對應 1120 處內容片段。` and `Acceptance covers 280 topic primary programs across 1120 catalog snippet entries.` |
| S4 desktop row | Closed. The row is now two sentences with the command family named. |
| S5, E3 diagnostics and debugger counts | Closed. 26 and 16 in both languages. |
| S6, E5 one name for the eight checks | Closed. `8 項應用程式內 JDK 檢查` and `All eight in-app JDK checks`. |
| S7, T5, T6 git-state claims | Closed. The files now say `可用`, and the scope sentence says `只涵蓋當時的原始碼`. |
| S8, E2 host JDK build | Closed. `OpenJDK 17.0.20.1` in the WSL row. |
| S9, E8 command parity | Closed. All three run `flutter analyze`, `flutter test` and `flutter run -d DEVICE_ID`. |
| T1 Traditional parity | Closed for content. The platform table is now three columns in all three files with the same five rows. |
| T3 Mainland phrasing | Closed. `執行`, `重新安裝`, `同層級`, `以點開頭的目錄`. |
| T7 card wording | Closed. `9 張 Java 卡片` and `9 張通用卡片`. |
| E4 2026-09-30 system | Closed. `OpenHarmony 6.1.1.125`. |
| E6 network wording | Closed. `JDI 使用本機回環連線` and `JDI uses a local loopback connection.` |
| E7 parity blocks | Closed. Tutorials, card counts, timeout, output limit, catalog command, three device entries, iOS and Web, Spring Boot, all present in English. |
| T9 Traditional label | Closed in revision 5. Line 3 now reads `[簡體中文](README.md)`. |

Two new claims appeared in snapshot B. Both check out.

- `练习答案的完整验收尚未完成。`: supported by
  `java-exercises-jdk17-readiness-20261024.json`, whose status is
  `FROZEN_SOURCE_READY_RUNTIME_UNRUN` with `ohosExecution = UNRUN`.
- `本项目要求 Dart `^3.11.5`。`: matches `pubspec.yaml` `sdk: ^3.11.5`.

Snapshot B also adds `flutter run -t lib/main.dart -d DEVICE_ID` to restore the
normal entry. The target argument form matches the other three entries.

Remaining cosmetic differences, not rule violations:

- The Simplified and Traditional titles use full-width parentheses, and the
  English title uses half-width parentheses.
- `本機回環連線` is understandable in Traditional text. Taiwan usage is usually
  `迴路` or `回送`. Keep it only if the project prefers one form across products.
- `更高版本的主機 JDK 通過不證明目標設備通過。` reads more easily with a comma
  after `通過`. The Traditional line has the same shape.

Revision 4 confirms the same set and adds no finding. Revision 5 closes T9.


| README claim | Evidence file | Field |
| --- | --- | --- |
| 280 unique programs across 1120 entries, HarmonyOS 2026-10-22 | `research/java-ohos-x64-catalog-final.json` | `inventory.counts`, `passedPayloads`, `snippetCount`, `startedAt`, `osArch` |
| HarmonyOS 26 diagnostics and 16 debugger checks | `research/java-ohos-x64-runtime-acceptance.json` | `diagnostics.checks`, `debugger.checks` |
| Desktop OpenJDK 17.0.20.1, 280 unique programs | `research/java-final-host17-rerun.json` | `javacVersionProbe`, `passedPayloads`, `wslDistribution` |
| 235 app tests, clean analysis on the 2026-10-22 source | `research/java-final-full-test.log`, `research/java-final-analysis.log` | final lines |
| HarmonyOS 7.0.0.107, API 26, Mate90Pro | `research/java-final-handoff.md` | "Host/Target" paragraph |
| 2026-09-30 and 2026-10-02 eight checks | `native/openjdk/README.md` | verification sections |
| Nine plus nine tool cards | `test/java_tools_wiring_test.dart` | lines 94-95 |

## Notes and risks for root

1. `scripts/ste-lint-zh.py` is now committed at `d61c8ca`, so a published
   checkout can run the controlled-Chinese gate that
   `.trellis/spec/guides/readme-localization.md` documents. Closed.
2. `test/test_java_ohos_binding.py`, `tools/verify_java_ohos_binding.py`,
   `lib/java_studio_debugger.dart` and `tools/java_studio_debug_smoke.dart` are
   untracked. The README set now cites none of them, which is correct. Do not
   restore such a citation until the files are committed.
3. `HEAD acb3d5a` on 2026-10-24 changed `EntryAbility.ets`, `main_pages.json`
   and added `test/native_entry_ability_test.cjs`. The 235-test count and the
   catalog run predate that commit, so neither covers the remote-route refusal.
   The files now say later source changes need fresh validation. Consider naming
   the tested source date in each row.
4. The remote-route refusal is proved by four host tests only. The commit message
   states that ArkTS and installed-HAP verification remain pending. Do not let a
   future edit turn `原生入口拒绝远程路由` into a device-verified claim.
5. The 60-second compile timeout and the 512 KiB limit are `JavaProgramRunner`
   defaults. The host and device harnesses run with their own limits, including
   `outputLimitBytesPerStream: 1048576`. Keep those numbers out of the app-claim
   sentences.
6. Physical ARM64 execution is unverified for both mobile platforms. The files
   say so. A successful package build must not become a runtime claim.
7. Two independent reviewers are reading these files. This report owns only
   `readme-review-20261025.md`.

## Review outcome

Blocking: none. Every blocking item from revision 1 through T9 is closed.

Should fix: none outstanding.

Minor: S8 title parenthesis width, T3 `回環` preference, T2 `通過不證明` comma.
These do not block release.

Status: PASS. Mechanical gates pass on the final versions. The one-action rule,
the one-term-per-concept rule, the code-block rule and the three-file parity
rule pass on manual review.

Final hashes:

- `README.md` `6935fd0a6a082e548c5d58deadae97302a9c638fe998a6c6c6d78820f6e043cd`
- `README.zh-TW.md` `5b6bfd55f12b3fcc8fd351f0e8abae40d7dbfa5d7536f2dbe77c432e1f13541c`
- `README.en.md` `d52c431822315a873adab60f7ae6f79dbc73839d977f2797a9bcd23638d74b25`

This reviewer did not run an analyzer, test, build or device gate. Every test,
analysis and runtime row quotes an existing evidence file.

Review assignment released. Root owns publication.
