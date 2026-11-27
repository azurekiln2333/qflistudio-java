#!/usr/bin/env python3
"""Author batch A (IDs 001,101-106,108-110) source-only contextual exercise cases.

Pure Python, standard library only. No JDK, no build, no device.
Reads the authoritative remaining-contexts snapshot, applies declared exact
assembly operations to each recorded primary source, writes complete Java 17
programs plus a manifest. It does NOT compile or run anything.

Run:
    python build_batch_a.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TASK_RESEARCH = os.path.dirname(HERE)
INVENTORY = os.path.join(TASK_RESEARCH, "java-exercise-remaining-contexts-20261024.json")
CORE = "D:/MyNewProjects/qfli_studio_core"
V1_DIR = os.path.join(TASK_RESEARCH, "java-exercise-semantic-cases")

ASSIGNED = ["001", "101", "102", "103", "104", "105", "106", "108", "109", "110"]

CORE_FILES = {
    "legacy": CORE + "/assets/tutorials/java.json",
    "aggregate": CORE + "/assets/content/tutorials.json",
    "java_topics.dart": CORE + "/tool/java_content/java_topics.dart",
    "java_topics_collections.dart": CORE + "/tool/java_content/java_topics_collections.dart",
    "java_topics_io_time.dart": CORE + "/tool/java_content/java_topics_io_time.dart",
    "java_topics_language.dart": CORE + "/tool/java_content/java_topics_language.dart",
}


def sha256_text(text: str) -> str:
    """Hash the UTF-8 bytes of the exact decoded string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


REGEX_FILTER = "cp -> cp > 0xFFFF"

CAPTURE_METHOD = (
    "    static String capture(Runnable action) {\n"
    "        java.io.PrintStream real = System.out;\n"
    "        java.io.ByteArrayOutputStream buffer = new java.io.ByteArrayOutputStream();\n"
    "        System.setOut(new java.io.PrintStream(buffer, true, java.nio.charset.StandardCharsets.UTF_8));\n"
    "        try {\n"
    "            action.run();\n"
    "        } finally {\n"
    "            System.setOut(real);\n"
    "        }\n"
    "        return buffer.toString(java.nio.charset.StandardCharsets.UTF_8);\n"
    "    }\n"
)


def helper_block(methods_after: str = "") -> str:
    require = (
        "    static void require(boolean condition, String message) {\n"
        "        if (!condition) {\n"
        "            throw new AssertionError(message);\n"
        "        }\n"
        "    }\n"
    )
    if methods_after:
        return require + "\n" + methods_after + "\n"
    return require + "\n"


CASE_001 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("Hello, Java!");\n',
            "new": '        System.out.println("你的名字");\n',
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("接着上一行");\n',
            "new": (
                '        System.out.println("接着上一行");\n'
                '        String originalGreeting = "Hello, Java!";\n'
                '        require("你的名字".length() == 4, "exercise001 name is four code units");\n'
                '        require(!"你的名字".equals(originalGreeting), "exercise001 printed literal is not the original greeting");\n'
            ),
        },
    ],
    "assertions": [
        "The exact original answer statement System.out.println(\"你的名字\"); is a standalone line in the fixture.",
        "The name literal is four code units.",
        "The printed literal is not the original Hello, Java! greeting.",
    ],
    "expectedStdout": "你的名字\n这一行接着上一行\n",
    "decisions": [
        "The plan asks whether other original lines stay. Decision: keep both, so the answer only replaces the first println.",
        "The exact answer statement is kept verbatim instead of the earlier variable-based rewrite.",
    ],
    "correctionNote": "Candidate correction: the fixture now runs the exact original answer statement.",
}

CASE_101 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        String joined = "ja" + "v".concat("a");\n',
            "new": (
                '        String joined = "ja" + "v".concat("a");\n'
                "        boolean beforeIntern = joined == literal;\n"
                '        require(!beforeIntern, "exercise101 joined is a distinct instance before intern()");\n'
                "        System.out.println(joined.intern() == literal);\n"
                '        require(joined.intern() == literal, "exercise101 the exact answer prints true");\n'
                "        boolean afterInternCall = joined == literal;\n"
                '        require(!afterInternCall, "exercise101 joined reference is unchanged by the intern() call");\n'
            ),
        },
    ],
    "assertions": [
        "joined is a distinct instance before intern(), so joined == literal is false.",
        "The exact original answer statement System.out.println(joined.intern() == literal); is a standalone line and prints true.",
        "intern() is called on the answer line only, so the joined reference is unchanged and the legacy joinedEq line prints false.",
    ],
    "expectedStdout": (
        "original=hello\n"
        "upper=HELLO\n"
        "literalEqCreated=false\n"
        "equals=true\n"
        "internEq=true\n"
        "foldedEq=true\n"
        "true\n"
        "joinedEq=false\n"
    ),
    "decisions": [
        "Reviewer N1 removed the fabricated joined = joined.intern() reassignment.",
        "The answer runs on the non-interned reference, so the legacy joinedEq line stays false as in the original program.",
        "The intern() call is not stored, so the joined reference is unchanged and the fixture does not fabricate state.",
    ],
    "correctionNote": "Candidate correction: the fixture runs the exact original answer statement on the non-interned reference.",
}

CASE_102 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": "        words.sort(Comparator.comparingInt(String::length));\n",
            "new": (
                "        words.sort(Comparator.comparingInt(String::length).reversed()"
                ".thenComparing(Comparator.naturalOrder()));\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("equalsIgnoreCase=" + "Java".equalsIgnoreCase("JAVA"));\n',
            "new": (
                '        System.out.println("equalsIgnoreCase=" + "Java".equalsIgnoreCase("JAVA"));\n'
                "        List<String> ties = new ArrayList<>(List.of(\"bb\", \"aa\", \"Bb\"));\n"
                "        ties.sort(Comparator.comparingInt(String::length).reversed()"
                ".thenComparing(Comparator.naturalOrder()));\n"
                '        require(ties.equals(List.of("Bb", "aa", "bb")), "exercise102 equal lengths fall back to case-sensitive natural order");\n'
                "        List<String> empty = new ArrayList<>();\n"
                "        empty.sort(Comparator.comparingInt(String::length).reversed()"
                ".thenComparing(Comparator.naturalOrder()));\n"
                '        require(empty.isEmpty(), "exercise102 empty list stays empty");\n'
            ),
        },
    ],
    "assertions": [
        "The replacement sort orders by descending length: Banana(6), apple(5), pear(4).",
        "Equal-length ties fall back to case-sensitive natural order: Bb before aa before bb.",
        "An empty list stays empty after the sort.",
    ],
    "expectedStdout": (
        "natural=[Banana, apple, pear]\n"
        "ignoreCase=[apple, Banana, pear]\n"
        "byLength=[Banana, apple, pear]\n"
        "compare=-1\n"
        "equalsIgnoreCase=true\n"
    ),
    "decisions": [
        "The original byLength label stays even though the replacement comparator sorts in descending length.",
    ],
}

CASE_103 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        String mixed = "Java😀";\n',
            "new": (
                '        String mixed = "Java😀";\n'
                "        System.out.println(mixed.codePointCount(0, mixed.length()));\n"
                '        require(mixed.codePointCount(0, mixed.length()) == 5, "exercise103 mixed has five code points");\n'
                '        require(mixed.length() == 6, "exercise103 mixed has six UTF-16 units");\n'
                '        require("".codePointCount(0, 0) == 0, "exercise103 empty has zero code points");\n'
                '        require("😀".codePointCount(0, "😀".length()) == 1, "exercise103 one supplementary character is one code point");\n'
            ),
        },
    ],
    "assertions": [
        "Java😀 has 5 code points and 6 UTF-16 units.",
        "The supplementary emoji alone is 1 code point and 2 UTF-16 units.",
        "Empty string has 0 code points.",
    ],
    "expectedStdout": (
        "5\n"
        "emojiLength=2\n"
        "mixedLength=6\n"
        "codePoints=5\n"
        "charAt4=55357\n"
        "codePointAt4=128512\n"
        "highSurrogate=true\n"
        "lowSurrogate=true\n"
    ),
    "decisions": [
        "The raw count prints before the legacy demonstrations, because the plan appends after the mixed declaration.",
    ],
}

CASE_104 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block() + CAPTURE_METHOD + "\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        String text = "a中😀";\n',
            "new": (
                '        String text = "a中😀";\n'
                "        String printed = capture(() -> text.codePoints().filter(cp -> cp > 0xFFFF)"
                ".forEach(cp -> System.out.print(new String(Character.toChars(cp)))));\n"
                "        System.out.println(printed);\n"
                '        require(printed.equals("😀"), '
                '"exercise104 printed output is the supplementary emoji character");\n'
                "        int decimalCodepoint = text.codePoints().filter(cp -> cp > 0xFFFF).findFirst().orElse(-1);\n"
                '        require(decimalCodepoint == 128512, '
                '"exercise104 decimalCodepoint=128512 is a separate decimal check, not the printed answer");\n'
            ),
        },
    ],
    "assertions": [
        "The candidate answer prints characters with new String(Character.toChars(cp)).",
        "The captured printed output equals the supplementary emoji character.",
        "The decimal code point 128512 is checked separately under the name decimalCodepoint.",
        "Only the supplementary emoji passes the cp > 0xFFFF filter.",
    ],
    "expectedStdout": (
        "😀\n"
        "[U+61, U+4E2D, U+1F600]\n"
        "reversed=😀中a\n"
        "brokenLength=3\n"
        "brokenCodePoints=3\n"
        "danglingHigh=true\n"
    ),
    "candidateTaskRepairs": {
        "prompt": "把 text 中码点大于 U+FFFF 的字符过滤出来。打印这些字符。",
        "hint": "用 codePoints().filter(cp -> cp > 0xFFFF)，再用 new String(Character.toChars(cp)) 打印字符。",
        "answer": "text.codePoints().filter(cp -> cp > 0xFFFF).forEach(cp -> System.out.print(new String(Character.toChars(cp))));",
    },
    "correctionNote": "Candidate correction: the original answer printed the decimal code point. The repair keeps the original character request and prints the character.",
    "decisions": [
        "The plan allows adding the filter after the text declaration or replacing the chosen pipeline. Decision: insert the filter, so legacy lines stay.",
        "The printed answer is the character form; the decimal value is checked separately and is not the exercise output.",
    ],
}

CASE_105 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n"
            + helper_block(
                "    static boolean same(String a, String b) {\n"
                "        return Normalizer.normalize(a, Normalizer.Form.NFD)"
                ".equals(Normalizer.normalize(b, Normalizer.Form.NFD));\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("nfdEquals=" + nfd.equals(decomposed));\n',
            "new": (
                '        System.out.println("nfdEquals=" + nfd.equals(decomposed));\n'
                '        require(same(composed, decomposed), "exercise105 composed and decomposed café are NFD equal");\n'
                '        require(!same(composed, "cafe"), "exercise105 a base-only string is not NFD equal");\n'
                "        boolean nullRejected;\n"
                "        try {\n"
                '            same(null, "a");\n'
                "            nullRejected = false;\n"
                "        } catch (NullPointerException expected) {\n"
                "            nullRejected = true;\n"
                "        }\n"
                '        require(nullRejected, "exercise105 a null argument is rejected with NullPointerException");\n'
            ),
        },
    ],
    "assertions": [
        "NFD of composed café equals NFD of decomposed cafe+U+0301.",
        "A base-only string is not NFD equal.",
        "Null policy: a null argument raises NullPointerException.",
    ],
    "expectedStdout": (
        "equals=false\n"
        "nfcEquals=true\n"
        "composedLength=4\n"
        "decomposedLength=5\n"
        "nfdLength=5\n"
        "nfdEquals=true\n"
    ),
    "decisions": [
        "The plan requires the method at class level. The method is added next to the require helper, not nested in main.",
        "Null policy is defined explicitly: null arguments are rejected with NullPointerException.",
    ],
}

CASE_106 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        Locale turkish = Locale.forLanguageTag("tr");\n',
            "new": (
                '        Locale turkish = Locale.forLanguageTag("tr");\n'
                '        String raw = "istanbul";\n'
                "        Locale previousDefault = Locale.getDefault();\n"
                "        Locale.setDefault(turkish);\n"
                "        String key = raw.toUpperCase(Locale.ROOT);\n"
                "        Locale.setDefault(previousDefault);\n"
                '        require(key.equals("ISTANBUL"), "exercise106 Locale.ROOT uppercase is stable");\n'
                '        require(!key.equals(raw.toUpperCase(turkish)), "exercise106 Locale.ROOT differs from Turkish default");\n'
                '        require("".toUpperCase(Locale.ROOT).isEmpty(), "exercise106 empty string stays empty");\n'
                '        require("i".toUpperCase(Locale.ROOT).equals("I"), "exercise106 dotted i uppercases to I under ROOT");\n'
                '        require("i".toUpperCase(turkish).equals("\\u0130"), "exercise106 dotted i uppercases to dotted capital I under Turkish");\n'
            ),
        },
    ],
    "assertions": [
        "Locale.ROOT uppercase of istanbul is ISTANBUL even while the default locale is Turkish.",
        "The Turkish default produces dotted capital I, so the two results differ.",
        "Empty string stays empty, and dotted i maps to I under ROOT.",
    ],
    "expectedStdout": (
        "root=ISTANBUL\n"
        "turkish=İSTANBUL\n"
        "turkishLower=ı\n"
        "rootLower=i\n"
        "turkishDotless=I\n"
    ),
    "decisions": [
        "The default locale is set and restored inside main so the legacy explicit-locale output is unchanged.",
    ],
}

CASE_108 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        String padded = "  hi  ";\n',
            "new": (
                '        String padded = "  hi  ";\n'
                "        String input = null;\n"
                "        boolean empty = input == null || input.strip().isEmpty();\n"
                '        require(empty, "exercise108 null short-circuits to empty");\n'
                '        input = "";\n'
                '        require(input == null || input.strip().isEmpty(), "exercise108 empty string is empty");\n'
                '        input = "   ";\n'
                '        require(input.strip().isEmpty(), "exercise108 ASCII spaces are blank");\n'
                '        input = "\\u2003\\u3000";\n'
                '        require(input.strip().isEmpty(), "exercise108 Unicode spaces are blank after strip");\n'
                '        input = "x";\n'
                '        require(!(input == null || input.strip().isEmpty()), "exercise108 nonblank input is not empty");\n'
            ),
        },
    ],
    "assertions": [
        "null short-circuits to empty without a NullPointerException.",
        "Empty string and ASCII spaces are empty after the expression.",
        "Unicode spaces U+2003 and U+3000 are blank after strip.",
        "A nonblank input is not empty.",
    ],
    "expectedStdout": (
        "[hi]\n"
        "[  hi]\n"
        "blank=true\n"
        "emptyBlank=true\n"
        "repeat=ababab\n"
        "lines=2\n"
        "emptyLines=0\n"
    ),
    "decisions": [
        "Unicode whitespace fixtures use the Java escapes for U+2003 and U+3000 so the source file stays ASCII.",
        "No-break space U+00A0 is excluded, because Character.isWhitespace reports it false and strip would not remove it.",
    ],
}

CASE_109 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                '        List<String> parts = List.of(csv.split(","));\n'
                '        System.out.println("size=" + parts.size());\n'
            ),
            "new": (
                '        String[] parts = csv.split(",", -1);\n'
                '        System.out.println("size=" + parts.length);\n'
                '        require(parts.length == 4, "exercise109 a,b,,c splits into four entries");\n'
                '        require(parts[2].isEmpty(), "exercise109 the middle empty field is retained");\n'
                '        String[] trailing = "a,b,,".split(",", -1);\n'
                '        require(trailing.length == 4, "exercise109 negative limit retains trailing empties");\n'
                '        require(trailing[2].isEmpty() && trailing[3].isEmpty(), "exercise109 both trailing fields are empty");\n'
                '        require("a,b,,".split(",").length == 2, "exercise109 default split drops trailing empties");\n'
            ),
        },
    ],
    "assertions": [
        "a,b,,c splits into four entries with the middle empty field.",
        "A negative limit retains both trailing empty fields of a,b,,.",
        "The default split drops trailing empties and yields two entries.",
    ],
    "expectedStdout": (
        "[a, b, , c]\n"
        "[a, b, , c]\n"
        "[a, b,,c]\n"
        "x|y|z\n"
        "[1,2]\n"
        "size=4\n"
    ),
    "decisions": [
        "The existing List<String> parts declaration is replaced, not duplicated, and its later size call becomes parts.length.",
    ],
}

CASE_110 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        String raw = "a1b22c333";\n',
            "new": (
                '        String raw = "a1b22c333";\n'
                '        String masked = raw.replaceAll("[0-9]+", "#");\n'
                '        require(masked.equals("a#b#c#"), "exercise110 a1b22c333 becomes a#b#c#");\n'
                '        require("a12b".replaceAll("[0-9]+", "#").equals("a#b"), "exercise110 digit runs coalesce into one hash");\n'
                '        require(!"a12b".replaceAll("[0-9]+", "#").equals("a##b"), "exercise110 a per-digit replacement would insert two hashes");\n'
                '        require("abc".replaceAll("[0-9]+", "#").equals("abc"), "exercise110 text without digits is unchanged");\n'
            ),
        },
    ],
    "assertions": [
        "a1b22c333 becomes a#b#c# because each digit run becomes one hash.",
        "a12b becomes a#b, not a##b, which discriminates the run quantifier.",
        "Text without digits is unchanged.",
    ],
    "expectedStdout": (
        "digits=a#b##c###\n"
        "first=a#b22c333\n"
        "literal=a1b-c333\n"
        "literalDot=a*b\n"
        "regexDot=***\n"
        "same=a*b\n"
    ),
    "decisions": [
        "The plan says print or assert masked. Decision: assert only, so the legacy stdout is unchanged.",
    ],
}


CASES = {
    "001": CASE_001,
    "101": CASE_101,
    "102": CASE_102,
    "103": CASE_103,
    "104": CASE_104,
    "105": CASE_105,
    "106": CASE_106,
    "108": CASE_108,
    "109": CASE_109,
    "110": CASE_110,
}


def apply_ops(primary: str, ops) -> str:
    text = primary
    for op in ops:
        old = op["old"]
        new = op["new"]
        count = text.count(old)
        if count != 1:
            raise SystemExit(f"anchor count {count} != 1 for {old!r}")
        text = text.replace(old, new)
    return text


def frozen_v1_hashes():
    manifest = os.path.join(V1_DIR, "manifest.json")
    data = {"manifest.json": sha256_file(manifest)}
    with open(manifest, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    for case in payload["cases"]:
        rel = case["source"]
        data[rel] = sha256_file(os.path.join(TASK_RESEARCH, rel))
    return data


def main() -> int:
    with open(INVENTORY, "r", encoding="utf-8") as handle:
        inventory = json.load(handle)
    records = {r["id"].split("-")[-1]: r for r in inventory["remaining95"]}

    cases_out = []
    for cid in ASSIGNED:
        rec = records[cid]
        primary = rec["primary_source"]
        if sha256_text(primary) != rec["primary_source_sha256"]:
            raise SystemExit(f"primary hash mismatch for {cid}")
        spec = CASES[cid]
        transformed = apply_ops(primary, spec["ops"])
        rel = f"cases/java-exercise-{cid}/Main.java"
        out_path = os.path.join(HERE, rel)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(transformed)
        case = {
            "caseId": f"java-exercise-{cid}",
            "topicId": rec["id"],
            "topicIndex": rec["topic"],
            "taskIndex": 0,
            "kind": "positive-runtime",
            "executionStatus": "UNRUN",
            "actualCompileExit": None,
            "actualRuntimeExit": None,
            "actualStdout": None,
            "actualStderr": None,
            "source": rel,
            "sourceSha256": sha256_text(transformed),
            "originalPrimarySource": primary,
            "originalPrimarySourceSha256": rec["primary_source_sha256"],
            "originalTaskSha256": rec["task_sha256"],
            "originalFieldSha256": rec["field_sha256"],
            "originalAnswerFragment": rec["task"]["answer"],
            "solutionFragment": rec["task"]["answer"],
            "solutionFragmentSha256": sha256_text(rec["task"]["answer"]),
            "solutionFragmentInSource": rec["task"]["answer"] in transformed,
            "anchorKey": rec["anchor_key"],
            "anchorLine": rec["existing_source_context_anchor"]["exact_line"],
            "anchorPrimarySourceLine": rec["existing_source_context_anchor"]["primary_source_line"],
            "contextInsertionPlan": rec["context_insertion_plan"],
            "prerequisitesCompletenessGaps": rec["prerequisites_completeness_gaps"],
            "inventoryRequiredAssertions": rec["required_assertions"],
            "authoring": rec["authoring"],
            "legacy": rec["legacy"],
            "aggregate": rec["aggregate"],
            "assembly": spec["ops"],
            "assertions": spec["assertions"],
            "expectedStdout": spec["expectedStdout"],
            "decisions": spec["decisions"],
            "candidateTaskRepairs": spec.get("candidateTaskRepairs", {}),
            "correctionNote": spec.get("correctionNote", ""),
            "appliedToCore": False,
            "expectedCompileExit": 0,
            "expectedRuntimeExit": 0,
            "runtimeExecutionAllowed": True,
            "javaValidityProved": False,
        }
        cases_out.append(case)

    manifest = {
        "schemaVersion": 1,
        "batch": "java-exercise-batch-a",
        "scope": "internal/source-only",
        "note": "Authored transformed Java 17 programs and expected stdout. Nothing compiled or executed.",
        "baseInventory": "java-exercise-remaining-contexts-20261024.json",
        "baseInventorySha256": sha256_file(INVENTORY),
        "assignedIds": ASSIGNED,
        "caseCount": len(cases_out),
        "candidateCorrections": ["001", "101", "104"],
        "appliedToCore": False,
        "executionStatus": "UNRUN",
        "hostGatePassed": False,
        "ohosGatePassed": False,
        "javaValidityProved": False,
        "sourceOnlyDisclaimer": (
            "Assembly integrity and hash binding only. This manifest does not prove the Java compiles, "
            "runs, or produces the listed stdout. All compile/runtime/OHOS fields are UNRUN."
        ),
        "requiredExecution": {
            "javaMajor": 17,
            "javacMajor": 17,
            "compileFlags": ["--release", "17", "-encoding", "UTF-8", "-proc:none"],
            "runtimeAssertions": "Explicit require throws; Java -ea is not required",
            "stdoutComparison": "Exact UTF-8 after CRLF-to-LF normalization only",
            "hostDoesNotEstablishOhos": True,
            "boundedProcessesAndConfirmedCleanupRequired": True,
        },
        "coreSourceFiles": [
            {"name": name, "path": path, "sha256": sha256_file(path)}
            for name, path in CORE_FILES.items()
        ],
        "frozenV1": frozen_v1_hashes(),
        "cases": cases_out,
    }
    manifest_path = os.path.join(HERE, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=1, sort_keys=False)
        handle.write("\n")

    print(f"wrote {len(cases_out)} cases")
    print(f"manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())