#!/usr/bin/env python3
"""Author batch E (IDs 144,145,146,148,149,150,151,153,154,155).

Pure Python, standard library only. No JDK, no build, no device.
Reads the authoritative remaining-contexts snapshot, applies declared exact
assembly operations to each recorded primary source, writes complete Java 17
programs plus a manifest. It does NOT compile or run anything.

Run:
    python build_batch_e.py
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

ASSIGNED = ["144", "145", "146", "148", "149", "150", "151", "153", "154", "155"]

CORE_FILES = {
    "legacy": CORE + "/assets/tutorials/java.json",
    "aggregate": CORE + "/assets/content/tutorials.json",
    "java_topics.dart": CORE + "/tool/java_content/java_topics.dart",
    "java_topics_collections.dart": CORE + "/tool/java_content/java_topics_collections.dart",
    "java_topics_io_time.dart": CORE + "/tool/java_content/java_topics_io_time.dart",
    "java_topics_language.dart": CORE + "/tool/java_content/java_topics_language.dart",
}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


HELPER = (
    "    static void require(boolean condition, String message) {\n"
    "        if (!condition) {\n"
    "            throw new AssertionError(message);\n"
    "        }\n"
    "    }\n\n"
)

CLASS_ANCHOR = "public class Main {\n"


def rep(old, new):
    return {"operation": "unique-exact-replacement", "old": old, "new": new}


CASE_144 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            "        List<Integer> values = List.of(3, 5, 7, 9);\n",
            "        List<Integer> values = List.of(3, 5, 7, 9);\n"
            '        List<String> words = List.of("a", "bb", "ccc");\n'
            "        int length = words.stream().map(String::length).reduce(0, Integer::sum);\n"
            '        require(length == 6, "exercise144 reduced length is 1 + 2 + 3");\n'
            "        int emptyLength = List.<String>of().stream().map(String::length).reduce(0, Integer::sum);\n"
            '        require(emptyLength == 0, "exercise144 the identity 0 folds an empty stream to 0");\n'
            '        List<String> unicode = List.of("\U0001F600");\n'
            "        int unicodeLength = unicode.stream().map(String::length).reduce(0, Integer::sum);\n"
            '        require(unicodeLength == 2, "exercise144 String::length counts UTF-16 units, so one emoji is 2");\n'
            '        require(unicode.get(0).codePointCount(0, unicode.get(0).length()) == 1, '
            '"exercise144 the same text is one code point");\n',
        ),
    ],
    "assertions": [
        "The reduced length of a, bb, ccc is 1 + 2 + 3 = 6.",
        "An empty stream folds to the identity 0.",
        "String::length counts UTF-16 units, so one supplementary emoji contributes 2.",
        "The same emoji is one code point, so the length policy is UTF-16 and not code points.",
    ],
    "expectedStdout": (
        "sum=24\n"
        "withIdentity=124\n"
        "max=9\n"
        "joined=3579\n"
        "emptyPresent=false\n"
        "emptyIdentity=0\n"
    ),
    "decisions": [
        "The case adds a String list because the primary values list is Integer.",
        "The answer is assigned to length and asserted, so no legacy line is printed twice.",
    ],
    "wordingRepairs": [],
}

CASE_145 = {
    "answerForm": "expression",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            '        System.out.println("letters=" + letters);\n',
            '        System.out.println("letters=" + letters);\n'
            "        List<String> unique = teams.stream().flatMap(team -> team.members().stream())"
            ".distinct().sorted().collect(Collectors.toList());\n"
            '        require(unique.equals(List.of("ann", "bob", "cara")), '
            '"exercise145 flattened names are sorted and unique");\n'
            "        List<Team> overlapping = List.of(\n"
            '            new Team("core", List.of("ann", "bob")),\n'
            '            new Team("apps", List.of("bob", "cara")));\n'
            "        List<String> uniqueOverlap = overlapping.stream()"
            ".flatMap(team -> team.members().stream())"
            ".distinct().sorted().collect(Collectors.toList());\n"
            '        require(uniqueOverlap.equals(List.of("ann", "bob", "cara")), '
            '"exercise145 distinct removes the duplicate bob");\n'
            "        require(overlapping.stream().flatMap(team -> team.members().stream()).count() == 4, "
            '"exercise145 the overlapping fixture yields four raw names");\n'
            '        require(teams.get(0).members().equals(List.of("ann", "bob")) '
            '&& teams.get(1).members().equals(List.of("cara")), '
            '"exercise145 the original Team lists are unchanged");\n',
        ),
    ],
    "assertions": [
        "The flattened unique names are ann, bob, cara in sorted order.",
        "An overlapping fixture with two bobs yields three unique names from four raw names.",
        "distinct is what removes the duplicate, so the count drops from 4 to 3.",
        "The original Team member lists stay unchanged.",
    ],
    "expectedStdout": (
        "members=[ann, bob, cara]\n"
        "count=3\n"
        "present=[x, y]\n"
        "letters=[a, b, c, d]\n"
    ),
    "decisions": [
        "The primary teams list has no duplicate, so the case adds an overlapping fixture instead of editing teams.",
        "Editing teams would move the legacy members and count lines, so it is avoided.",
    ],
    "wordingRepairs": [],
}

CASE_146 = {
    "answerForm": "expression",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            '        System.out.println("count=" + words.stream().distinct().count());\n',
            '        System.out.println("count=" + words.stream().distinct().count());\n'
            "        List<String> descendingByLength = words.stream().distinct()"
            ".sorted(Comparator.comparingInt(String::length).reversed())"
            ".collect(Collectors.toList());\n"
            '        require(descendingByLength.equals(List.of("apple", "pear", "fig")), '
            '"exercise146 distinct words ordered by length descending");\n'
            '        require(descendingByLength.indexOf("pear") < descendingByLength.indexOf("fig"), '
            '"exercise146 no alphabetical tie-break is invented");\n'
            '        List<String> tied = List.of("bb", "aa", "cc");\n'
            "        List<String> tiedResult = tied.stream().distinct()"
            ".sorted(Comparator.comparingInt(String::length).reversed())"
            ".collect(Collectors.toList());\n"
            '        require(tiedResult.equals(List.of("bb", "aa", "cc")), '
            '"exercise146 equal lengths keep encounter order because Stream.sorted is stable");\n',
        ),
    ],
    "assertions": [
        "Distinct words by descending length are apple, pear, fig.",
        "pear comes before fig, so no alphabetical tie-break was added to the answer.",
        "Equal-length words keep encounter order, because Stream.sorted is stable.",
    ],
    "expectedStdout": (
        "distinct=[pear, apple, fig]\n"
        "sorted=[apple, fig, pear]\n"
        "byLength=[fig, pear, apple]\n"
        "reversed=[pear, fig, apple]\n"
        "count=3\n"
    ),
    "decisions": [
        "The answer has no tie-break, so the case asserts stability instead of inventing an order.",
        "The legacy byLength line keeps its own thenComparing chain and is not reused.",
    ],
    "wordingRepairs": [],
}

CASE_148 = {
    "answerForm": "expression",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            "        List<String> numbered = IntStream.range(0, names.size())\n"
            "            .mapToObj(index -> (index + 1) + \".\" + names.get(index))\n"
            "            .collect(Collectors.toList());\n",
            "        List<String> numbered = IntStream.range(0, names.size())"
            '.mapToObj(i -> names.get(i) + ":" + names.get(i).length()).collect(Collectors.toList());\n'
            '        require(numbered.equals(List.of("ann:3", "bob:3", "cara:4")), '
            '"exercise148 each name carries its own length");\n'
            '        require(!numbered.get(0).contains("1."), "exercise148 no index prefix remains");\n'
            "        List<String> none = List.of();\n"
            "        List<String> noneMapped = IntStream.range(0, none.size())"
            '.mapToObj(i -> none.get(i) + ":" + none.get(i).length()).collect(Collectors.toList());\n'
            '        require(noneMapped.isEmpty(), "exercise148 an empty list yields an empty result");\n',
        ),
    ],
    "assertions": [
        "The mapped output is ann:3, bob:3, cara:4.",
        "No index prefix such as 1. survives.",
        "An empty list yields an empty result.",
    ],
    "expectedStdout": (
        "[ann:3, bob:3, cara:4]\n"
        "evenIndex=[ann, cara]\n"
        "joined=ANN/BOB/CARA\n"
        "lastIndex=2\n"
    ),
    "decisions": [
        "The plan replaces the numbered mapping, so the first legacy line changes by design.",
        "The answer is kept on one line so the recorded expression stays verbatim.",
    ],
    "wordingRepairs": [],
}

CASE_149 = {
    "answerForm": "expression",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            '        System.out.println("trimmed=" + trimmed);\n',
            '        System.out.println("trimmed=" + trimmed);\n'
            "        String priceCsv = products.stream()"
            '.map(product -> String.valueOf(product.price())).collect(Collectors.joining(","));\n'
            '        System.out.println("priceCsv=" + priceCsv);\n'
            '        require(priceCsv.equals("3,12,25"), "exercise149 exactly 3,12,25 with commas and no spaces");\n'
            '        require(!priceCsv.startsWith(",") && !priceCsv.endsWith(","), "exercise149 no edge commas");\n'
            '        require(priceCsv.split(",").length == 3, "exercise149 exactly three prices");\n'
            "        String emptyCsv = List.<Product>of().stream()"
            '.map(product -> String.valueOf(product.price())).collect(Collectors.joining(","));\n'
            '        require(emptyCsv.isEmpty(), "exercise149 an empty stream joins to an empty string");\n',
        ),
    ],
    "assertions": [
        "The joined prices are exactly 3,12,25.",
        "The separator is a comma with no spaces and no edge commas.",
        "The joined string holds three fields.",
        "An empty stream joins to an empty string.",
    ],
    "expectedStdout": (
        "penbookbag\n"
        "pen, book, bag\n"
        "[pen, book, bag]\n"
        "pen+book+bag\n"
        "csv={pen:3;book:12;bag:25}\n"
        "trimmed=pen\n"
        "priceCsv=3,12,25\n"
    ),
    "decisions": [
        "The case adds priceCsv instead of rewriting the legacy csv line.",
        "The gap warns that replacing only the collector keeps the name:price mapping, so the whole map step is written.",
    ],
    "wordingRepairs": [],
}

CASE_150 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            '        System.out.println("original=" + values);\n',
            '        System.out.println("original=" + values);\n'
            "        List<Integer> result = new ArrayList<>(values.stream().filter(v -> v > 1).toList());\n"
            '        require(result.equals(List.of(3, 2)), '
            '"exercise150 filtered result keeps encounter order 3, 2 and is not sorted");\n'
            "        result.add(7);\n"
            '        require(result.equals(List.of(3, 2, 7)), "exercise150 the copy accepts an append");\n'
            '        require(values.equals(List.of(3, 1, 2)), "exercise150 the original list is unchanged");\n',
        ),
    ],
    "assertions": [
        "The filtered result is 3, 2 in encounter order and is not sorted.",
        "Appending to the copy succeeds.",
        "The original list stays 3, 1, 2.",
    ],
    "expectedStdout": (
        "immutable=[1, 2, 3]\n"
        "collected=[1, 2, 3, 99]\n"
        "copy=[100, 1, 2, 3]\n"
        "immutableRejected=true\n"
        "original=[3, 1, 2]\n"
    ),
    "decisions": [
        "The case keeps input order by filtering without sorted, as the gap requires.",
        "The answer statement is used verbatim, including the ArrayList copy.",
    ],
    "wordingRepairs": [],
}

CASE_151 = {
    "answerForm": "expression",
    "ops": [
        rep(
            "import java.util.Optional;\n",
            "import java.util.ArrayList;\nimport java.util.List;\nimport java.util.Optional;\n",
        ),
        rep(
            CLASS_ANCHOR,
            "public class Main {\n"
            + HELPER
            + "    static int memoryCalls;\n"
            "    static int diskCalls;\n\n"
            "    static Optional<String> memoryProbe() {\n"
            "        memoryCalls++;\n"
            '        return Optional.of("mem");\n'
            "    }\n\n"
            "    static Optional<String> diskProbe() {\n"
            "        diskCalls++;\n"
            "        return Optional.empty();\n"
            "    }\n\n",
        ),
        rep(
            '        System.out.println("emptyOrElseGet=" + empty.orElseGet(() -> expensive("onlyWhenEmpty")));\n',
            '        System.out.println("emptyOrElseGet=" + empty.orElseGet(() -> expensive("onlyWhenEmpty")));\n'
            '        List<String> list = new ArrayList<>(List.of("a"));\n'
            "        List<String> fallback = Optional.ofNullable(list).orElseGet(ArrayList::new);\n"
            '        require(fallback == list, "exercise151 a present list is returned as the same instance");\n'
            '        require(fallback.equals(List.of("a")), "exercise151 the returned list keeps its element");\n'
            "        List<String> created = Optional.<List<String>>ofNullable(null).orElseGet(ArrayList::new);\n"
            '        require(created.isEmpty(), "exercise151 a null value creates an empty list");\n'
            '        created.add("x");\n'
            '        require(created.equals(List.of("x")), '
            '"exercise151 the created fallback is mutable, unlike List.of()");\n'
            '        String probed = memoryProbe().or(Main::diskProbe)'
            '.or(() -> Optional.of("default")).orElse("none");\n'
            '        require(probed.equals("mem"), "exercise151 a present value short-circuits the chain");\n'
            '        require(memoryCalls == 1 && diskCalls == 0, '
            '"exercise151 a present value never calls the fallback supplier");\n'
            '        String missed = Optional.<String>empty().or(Main::diskProbe)'
            '.or(() -> Optional.of("default")).orElse("none");\n'
            '        require(missed.equals("default"), "exercise151 an empty source falls through to the default");\n'
            '        require(diskCalls == 1, "exercise151 the fallback supplier runs exactly once");\n',
        ),
    ],
    "assertions": [
        "A present list is returned as the same instance.",
        "A null value creates an empty list through the ArrayList::new supplier.",
        "The created fallback is mutable, unlike List.of().",
        "A present value short-circuits the chain, so the supplier is not called.",
        "An empty source falls through to the default and the supplier runs once.",
    ],
    "expectedStdout": (
        "mapped=4\n"
        "chained=-1\n"
        "computed fallback\n"
        "withOrElse=java\n"
        "withOrElseGet=java\n"
        "computed onlyWhenEmpty\n"
        "emptyOrElseGet=onlyWhenEmpty\n"
    ),
    "decisions": [
        "The answer statement is kept verbatim as the fallback assignment.",
        "Call counts come from probe methods, so the legacy print lines stay unchanged.",
    ],
    "wordingRepairs": [],
}

CASE_153 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            "        OptionalInt max = IntStream.of(4, 8, 15, 16, 23, 42).max();\n",
            "        OptionalInt max = IntStream.of(4, 8, 15, 16, 23, 42).max();\n"
            "        int[] values = {4, 8, 15, 16, 23, 42};\n"
            "        int maxValue = java.util.Arrays.stream(values).max().orElse(0);\n"
            '        require(maxValue == 42, "exercise153 a non-empty array keeps its maximum");\n',
        ),
        rep(
            '        System.out.println("boxed=" + IntStream.of(2, 4).boxed().map(value -> value + 1).toList());\n',
            '        System.out.println("boxed=" + IntStream.of(2, 4).boxed().map(value -> value + 1).toList());\n'
            "        values = new int[0];\n"
            '        require(java.util.Arrays.stream(values).max().orElse(0) == 0, '
            '"exercise153 an empty array returns the 0 fallback");\n'
            "        values = new int[] {-5, -2, -9};\n"
            '        require(java.util.Arrays.stream(values).max().orElse(0) == -2, '
            '"exercise153 a negative-only array keeps a negative maximum");\n'
            '        require(maxValue == 42, "exercise153 maxValue keeps the first result");\n',
        ),
    ],
    "assertions": [
        "The corrected answer declares maxValue, so OptionalInt max still compiles in the same main scope.",
        "The ordinary maximum of 4, 8, 15, 16, 23, 42 is 42.",
        "An empty array returns the 0 fallback.",
        "A negative-only array keeps a negative maximum, so 0 is not a clamp.",
        "maxValue keeps the first result after values is reassigned.",
    ],
    "expectedStdout": (
        "max=42\n"
        "emptyMax=-1\n"
        "emptyPresent=false\n"
        "average=2.5\n"
        "averageOr=0.0\n"
        "boxed=[3, 5]\n"
    ),
    "decisions": [
        "The raw answer declares int max, which collides with the existing OptionalInt max in the same main scope.",
        "The corrected answer renames the local to maxValue and runs in the original main scope, so OptionalInt max stays in scope.",
        "The empty and negative probes reassign values after the answer line, so the answer line runs once and the probes stay separate.",
    ],
    "candidateTaskRepairs": {
        "answer": "int maxValue = java.util.Arrays.stream(values).max().orElse(0);",
        "changedFields": ["answer"],
        "reason": "The raw answer declares int max, which collides with the existing OptionalInt max and cannot compile in that scope.",
    },
    "wordingRepairs": [
        "原答案声明 int max。源码已有 OptionalInt max。同一作用域重名无法编译。候选答案把局部变量改名为 maxValue。候选答案仍在原 main 作用域。OptionalInt max 保持可见。本批断言普通、空数组与全负三种情形。",
    ],
}

CASE_154 = {
    "answerForm": "expression",
    "ops": [
        rep(
            CLASS_ANCHOR,
            "public class Main {\n"
            + HELPER
            + "    static int memoryCalls;\n"
            "    static int diskCalls;\n\n"
            "    static Optional<String> memoryProbe() {\n"
            "        memoryCalls++;\n"
            '        return Optional.of("mem");\n'
            "    }\n\n"
            "    static Optional<String> diskProbe() {\n"
            "        diskCalls++;\n"
            "        return Optional.empty();\n"
            "    }\n\n",
        ),
        rep(
            '            System.out.println("error=" + e.getMessage());\n'
            "        }\n"
            "    }\n"
            "}",
            '            System.out.println("error=" + e.getMessage());\n'
            "        }\n"
            "        String chained = fromCache().or(Main::fromDisk)"
            '.or(() -> Optional.of("default")).orElse("none");\n'
            '        require(chained.equals("cached"), "exercise154 a memory hit wins the chain");\n'
            '        String probed = memoryProbe().or(Main::diskProbe)'
            '.or(() -> Optional.of("default")).orElse("none");\n'
            '        require(probed.equals("mem"), "exercise154 a present memory value is kept");\n'
            '        require(memoryCalls == 1 && diskCalls == 0, '
            '"exercise154 a memory hit never consults disk");\n'
            '        String missed = Optional.<String>empty().or(Main::diskProbe)'
            '.or(() -> Optional.of("default")).orElse("none");\n'
            '        require(missed.equals("default"), "exercise154 an empty disk falls through to the default");\n'
            '        require(diskCalls == 1, "exercise154 disk is consulted exactly once");\n'
            '        String none = Optional.<String>empty().or(() -> Optional.<String>empty()).orElse("none");\n'
            '        require(none.equals("none"), '
            '"exercise154 orElse supplies the last resort when every source is empty");\n'
            "    }\n"
            "}",
        ),
    ],
    "assertions": [
        "A memory hit wins the chain, so disk is never consulted.",
        "A present memory value is kept and the disk probe is not called.",
        "An empty disk falls through to the default value.",
        "orElse supplies the last resort only when every source is empty.",
        "The corrected chain calls the existing fromCache, with no fabricated alias.",
    ],
    "expectedStdout": (
        "try cache\n"
        "value=cached\n"
        "lazyHit=hit\n"
        "try disk\n"
        "error=all empty\n"
        "try cache\n"
    ),
    "decisions": [
        "The raw answer calls fromMemory, which the primary source does not define, so it cannot compile against the shipped program.",
        "The corrected answer calls the existing fromCache, and the fabricated alias is removed.",
        "The chain tail orElse is unreachable because or always supplies a value, and the case asserts that separately.",
    ],
    "candidateTaskRepairs": {
        "answer": 'fromCache().or(Main::fromDisk).or(() -> Optional.of("default")).orElse("none");',
        "changedFields": ["answer"],
        "reason": "The raw answer calls fromMemory, which the primary source does not define; fromCache is the existing method.",
    },
    "wordingRepairs": [
        "原答案调用 fromMemory。源码只有 fromCache。候选答案改用 fromCache。本批删除伪造别名。链尾 orElse 不会执行。默认值由 or 提供。",
    ],
}

CASE_155 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            "        Arrays.sort(books, Comparator.comparingInt(Book::pages).thenComparing(Book::title));\n",
            "        Arrays.sort(books, Comparator.comparingInt(Book::pages).reversed()"
            ".thenComparing(Book::title));\n",
        ),
        rep(
            '        System.out.println("min=" + books[0].title());\n',
            '        System.out.println("first=" + books[0].title());\n'
            '        require(books[0].pages() == 300 && books[0].title().equals("beta"), '
            '"exercise155 the first book is the 300-page beta");\n'
            '        require(books[1].title().equals("gamma") && books[1].pages() == 300, '
            '"exercise155 equal pages fall back to title ascending");\n'
            '        require(books[2].title().equals("alpha") && books[3].title().equals("delta"), '
            '"exercise155 the remaining order is alpha then delta");\n'
            '        require(books[2].pages() == 120 && books[3].pages() == 80, '
            '"exercise155 pages descend after the tie");\n',
        ),
    ],
    "assertions": [
        "The first book is beta with 300 pages.",
        "gamma also has 300 pages and follows beta, so the tie falls back to title ascending.",
        "alpha with 120 pages comes before delta with 80 pages.",
        "The historic min label no longer describes books[0], so it is renamed to first.",
    ],
    "expectedStdout": (
        "beta 300\n"
        "gamma 300\n"
        "alpha 120\n"
        "delta 80\n"
        "sortedNumbers=[1, 4, 5, 7, 9]\n"
        "index5=2\n"
        "index6=-4\n"
        "first=beta\n"
    ),
    "decisions": [
        "The comparator is replaced by the answer, so the printed book order changes by design.",
        "books[0] becomes the largest page count, so the old min label is renamed.",
        "The first label is the documented expected semantics for books[0] and stays.",
        "The int[] sort and binary search lines are untouched.",
    ],
    "wordingRepairs": [
        "答案改为页数降序。books[0] 由最小页改为最大页。旧标签 min 不再描述首项。本批把标签改为 first。断言改为首项与并列次序。",
    ],
}


CASES = {
    "144": CASE_144,
    "145": CASE_145,
    "146": CASE_146,
    "148": CASE_148,
    "149": CASE_149,
    "150": CASE_150,
    "151": CASE_151,
    "153": CASE_153,
    "154": CASE_154,
    "155": CASE_155,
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


def answer_core(answer: str) -> str:
    return answer.rstrip().rstrip(";")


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

        answer = rec["task"]["answer"]
        candidate = dict(spec.get("candidateTaskRepairs") or {})
        corrected = candidate.get("answer", "")
        effective = corrected if corrected else answer
        needle = effective if spec["answerForm"] == "statement" else answer_core(effective)
        if needle not in transformed:
            raise SystemExit(f"answer not bound verbatim for {cid}")
        if candidate:
            candidate["originalAnswer"] = answer
            candidate["originalAnswerSha256"] = sha256_text(answer)
            candidate["candidateAnswerSha256"] = sha256_text(corrected)
            candidate.setdefault("changedFields", ["answer"])
            candidate["appliedToCore"] = False

        rel = f"cases/java-exercise-{cid}/Main.java"
        out_path = os.path.join(HERE, rel)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(transformed)
        cases_out.append(
            {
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
                "originalAnswerFragment": answer,
                "originalAnswerFragmentSha256": sha256_text(answer),
                "correctedAnswerFragment": corrected,
                "correctedAnswerFragmentSha256": sha256_text(corrected) if corrected else "",
                "candidateTaskRepairs": candidate,
                "answerForm": spec["answerForm"],
                "answerBound": needle,
                "answerProvenance": "corrected" if corrected else "raw",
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
                "taskWordingRepairs": spec["wordingRepairs"],
                "expectedCompileExit": 0,
                "expectedRuntimeExit": 0,
                "runtimeExecutionAllowed": True,
                "javaValidityProved": False,
            }
        )

    manifest = {
        "schemaVersion": 1,
        "batch": "java-exercise-batch-e",
        "scope": "internal/source-only",
        "note": "Authored transformed Java 17 programs and expected stdout. Nothing compiled or executed.",
        "baseInventory": "java-exercise-remaining-contexts-20261024.json",
        "baseInventorySha256": sha256_file(INVENTORY),
        "assignedIds": ASSIGNED,
        "caseCount": len(cases_out),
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
        "cases": cases_out,
    }
    manifest_path = os.path.join(HERE, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=1)
        handle.write("\n")

    print(f"wrote {len(cases_out)} cases")
    print(f"manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
