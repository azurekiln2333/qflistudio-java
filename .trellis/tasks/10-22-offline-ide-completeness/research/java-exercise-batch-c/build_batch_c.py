#!/usr/bin/env python3
"""Author batch C (IDs 123-129,131-133) source-only contextual exercise cases.

Pure Python, standard library only. No JDK, no build, no device.
Reads the authoritative remaining-contexts snapshot, applies declared exact
assembly operations to each recorded primary source, writes complete Java 17
programs plus a manifest. It does NOT compile or run anything.

Run:
    python build_batch_c.py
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

ASSIGNED = ["123", "124", "125", "126", "127", "128", "129", "131", "132", "133"]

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


CASE_123 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": CLASS_ANCHOR,
            "new": "public class Main {\n" + HELPER,
        },
        rep(
            '        List<String> fixed = Arrays.asList("a", "b", "c");\n',
            '        List<String> fixed = Arrays.asList("a", "b", "c");\n'
            "        int[] arr = {3, -1, 7, 0};\n"
            "        List<Integer> list = Arrays.stream(arr).boxed()"
            ".collect(java.util.stream.Collectors.toList());\n"
            '        require(list.equals(List.of(3, -1, 7, 0)), "exercise123 boxed list keeps values including negatives");\n'
            '        list.add(42);\n'
            '        require(list.size() == 5, "exercise123 boxed list can grow");\n'
            '        arr[0] = 99;\n'
            '        require(list.get(0) == 3, "exercise123 boxed list is independent of the source array");\n',
        ),
        rep(
            "        try {\n"
            '            immutable.add("z");\n'
            "        } catch (UnsupportedOperationException e) {\n"
            '            System.out.println("immutableAddRejected=" + (e.getCause() == null));\n'
            "        }\n",
            "        boolean rejected = false;\n"
            "        try {\n"
            '            immutable.add("z");\n'
            "        } catch (UnsupportedOperationException e) {\n"
            "            rejected = true;\n"
            '            System.out.println("immutableAddRejected=" + rejected);\n'
            "        }\n"
            '        require(rejected, "exercise123 the immutable list rejects add with UnsupportedOperationException");\n'
            '        require(immutable.equals(List.of("x", "y")), '
            '"exercise123 the immutable list is unchanged after the rejection");\n',
        ),
    ],
    "assertions": [
        "Boxed list keeps 3, -1, 7, 0 including the negative value.",
        "The boxed list grows with add, unlike Arrays.asList and List.of.",
        "Mutating the source int[] afterwards does not change the boxed list.",
        "The immutable list rejects add; an explicit rejected flag records the catch, not a cause == null proxy.",
        "The immutable list is unchanged after the rejection.",
    ],
    "expectedStdout": (
        "fixed=[A, b, c]\n"
        "immutable=[x, y]\n"
        "mutable=[A, b, c, d]\n"
        "immutableAddRejected=true\n"
        "fixedAddRejected=true\n"
    ),
    "decisions": [
        "The plan adds arr and the boxed list inside main. Assertions only, so legacy stdout is unchanged.",
        "The legacy e.getCause() == null proxy is replaced by an explicit rejected flag. The printed line stays immutableAddRejected=true.",
    ],
    "candidatePrimaryCodeCorrection": {
        "target": "primary_source",
        "originalSnippet": '            System.out.println("immutableAddRejected=" + (e.getCause() == null));\n',
        "candidateSnippet": "            rejected = true;\n"
        '            System.out.println("immutableAddRejected=" + rejected);\n',
        "reason": "The cause == null proxy asserts a property of the exception, not that the rejection happened.",
        "appliedToCore": False,
    },
    "candidateTaskRepairs": {},
    "fieldConsistency": "prompt and answer agree; the defect is in the primary code",
    "wordingRepairs": [],
}

CASE_124 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": CLASS_ANCHOR,
            "new": "public class Main {\n" + HELPER,
        },
        rep(
            "        Collections.sort(numbers);\n",
            "        Collections.sort(numbers, java.util.Comparator.reverseOrder());\n"
            '        require(numbers.equals(List.of(9, 7, 5, 3, 1)), "exercise124 descending order");\n'
            "        List<Integer> duplicateTie = new ArrayList<>(List.of(2, 4, 2));\n"
            "        Collections.sort(duplicateTie, java.util.Comparator.reverseOrder());\n"
            '        require(duplicateTie.equals(List.of(4, 2, 2)), "exercise124 descending sort keeps duplicates");\n'
            '        require(numbers instanceof ArrayList, "exercise124 keeps the original list type");\n',
        ),
        rep(
            '        System.out.println("indexOf7=" + Collections.binarySearch(numbers, 7));\n'
            '        System.out.println("missing4=" + Collections.binarySearch(numbers, 4));\n',
            "        List<Integer> ascending = new ArrayList<>(numbers);\n"
            "        Collections.sort(ascending);\n"
            '        System.out.println("ascending=" + ascending);\n'
            '        System.out.println("indexOf7=" + Collections.binarySearch(ascending, 7));\n'
            '        System.out.println("missing4=" + Collections.binarySearch(ascending, 4));\n'
            '        require(ascending.equals(List.of(1, 3, 5, 7, 9)), '
            '"exercise124 the binary-search copy is explicitly ascending");\n'
            '        require(Collections.binarySearch(ascending, 7) == 3, '
            '"exercise124 binarySearch finds 7 at index 3");\n'
            '        require(Collections.binarySearch(ascending, 4) < 0, '
            '"exercise124 binarySearch reports 4 as absent");\n'
            '        require(numbers.equals(List.of(9, 7, 5, 3, 1)), '
            '"exercise124 the descending list is unchanged by the ascending copy");\n',
        ),
    ],
    "assertions": [
        "Descending order is 9, 7, 5, 3, 1.",
        "A duplicate fixture keeps 4, 2, 2 after the descending sort.",
        "The list stays an ArrayList, so the original list type is preserved.",
        "The binarySearch demo runs on an explicitly ascending copy, because binary search requires ascending order.",
        "The descending exercise list is unchanged by the copy demo.",
    ],
    "expectedStdout": (
        "sorted=[9, 7, 5, 3, 1]\n"
        "ascending=[1, 3, 5, 7, 9]\n"
        "indexOf7=3\n"
        "missing4=-3\n"
        "swapped=[1, 7, 5, 3, 9]\n"
        "reversed=[9, 3, 5, 7, 1]\n"
        "max=9\n"
        "min=1\n"
    ),
    "decisions": [
        "The reviewer keeps the binarySearch demo, so it moves to an explicitly ascending copy instead of being deleted.",
        "The descending list is left untouched by the copy demo, so the descending behaviour stays intact.",
    ],
    "candidateTaskRepairs": {},
    "fieldConsistency": "prompt and answer agree; the binary-search demo needs an ascending copy",
    "wordingRepairs": [
        "旧内容在降序列表上做 binarySearch。降序列表不满足二分前提。本批改用升序副本。原查找演示保留。本批断言副本为升序。降序练习列表保持不变。",
    ],
}

CASE_125 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": CLASS_ANCHOR,
            "new": "public class Main {\n" + HELPER,
        },
        rep(
            "            return songs;\n",
            "            return new ArrayList<>(songs);\n",
        ),
        rep(
            "        try {\n"
            '            playlist.songs().add("extra");\n'
            "        } catch (UnsupportedOperationException e) {\n"
            '            System.out.println("playlistIsImmutable=true");\n'
            "        }\n",
            "        List<String> view = playlist.songs();\n"
            '        view.add("extra");\n'
            '        require(view.size() == 3, "exercise125 returned list is mutable");\n'
            '        require(playlist.describe().equals("mix:2:[intro, verse]"), '
            '"exercise125 playlist is isolated from the returned list");\n'
            '        require(source.equals(List.of("intro", "verse", "outro")), '
            '"exercise125 the original source list is unchanged");\n'
            '        require(playlist.songs() != playlist.songs(), "exercise125 each call returns a fresh copy");\n',
        ),
    ],
    "assertions": [
        "The returned list is mutable, so add succeeds.",
        "Mutating the returned list leaves the Playlist contents unchanged.",
        "The original source list stays intro, verse, outro.",
        "Each songs() call returns a distinct copy.",
    ],
    "expectedStdout": (
        "source=[intro, verse, outro]\n"
        "playlist=mix:2:[intro, verse]\n"
    ),
    "decisions": [
        "The constructor keeps List.copyOf, so the Playlist stays isolated from the source list.",
        "The old immutability check is replaced by copy-isolation assertions.",
    ],
    "wordingRepairs": [
        "原提示假定 songs() 返回不可变列表。新答案返回可变副本。旧断言 playlistIsImmutable 不再成立。本批删除该断言。本批改为副本隔离断言。",
    ],
}

CASE_126 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": CLASS_ANCHOR,
            "new": "public class Main {\n" + HELPER,
        },
        rep(
            "        for (Level level : samples) {\n"
            "            counts.merge(level, 1, Integer::sum);\n"
            "        }\n",
            "        for (Level level : samples) {\n"
            "            counts.merge(level, 1, Integer::sum);\n"
            "        }\n"
            "        Map<Level, Integer> heavy = new EnumMap<>(Level.class);\n"
            "        counts.forEach((k, v) -> { if (v > 1) { heavy.put(k, v); } });\n"
            '        require(heavy.equals(Map.of(Level.HIGH, 3)), "exercise126 only HIGH has a count above 1");\n'
            '        require(!heavy.containsKey(Level.LOW) && !heavy.containsKey(Level.MEDIUM), '
            '"exercise126 count 1 entries are excluded");\n'
            "        Map<Level, Integer> allOne = new EnumMap<>(Level.class);\n"
            "        allOne.put(Level.LOW, 1);\n"
            "        Map<Level, Integer> emptyHeavy = new EnumMap<>(Level.class);\n"
            "        allOne.forEach((k, v) -> { if (v > 1) { emptyHeavy.put(k, v); } });\n"
            '        require(emptyHeavy.isEmpty(), "exercise126 no entry above 1 yields an empty map");\n',
        ),
    ],
    "assertions": [
        "heavy holds only HIGH=3.",
        "LOW and MEDIUM, both count 1, are excluded.",
        "A source map with no count above 1 yields an empty heavy map.",
    ],
    "expectedStdout": (
        "{LOW=1, MEDIUM=1, HIGH=3}\n"
        "high=3\n"
        "low=1\n"
        "keys=[LOW, MEDIUM, HIGH]\n"
        "hasMedium=true\n"
    ),
    "decisions": [
        "The literal answer creates a new map named heavy and leaves counts unchanged. The case follows the answer.",
        "EnumMap keeps enum declaration order, so LOW, MEDIUM, HIGH is stable.",
        "The reviewer supplies the final candidate prompt because the original prompt says replace counts, which the answer does not do.",
    ],
    "candidateTaskRepairs": {
        "prompt": "新建 heavy 映射。复制 counts 中计数大于 1 的条目。保留 counts。",
        "changedFields": ["prompt"],
    },
    "fieldConsistency": "candidate prompt repairs the counts-replacement wording to match the new-heavy-map answer",
    "wordingRepairs": [
        "提示说把 counts 换成新映射。答案是新建 heavy 映射。counts 保持不变。父任务已决定改写提示。候选提示共三句。首句新建 heavy 映射。次句复制计数大于 1 的条目。末句保留 counts。",
    ],
}

CASE_127 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": CLASS_ANCHOR,
            "new": "public class Main {\n" + HELPER,
        },
        rep(
            "        LruCache cache = new LruCache(3);\n",
            "        LruCache cache = new LruCache(2);\n",
        ),
        rep(
            '        System.out.println("size=" + cache.size());\n',
            '        System.out.println("size=" + cache.size());\n'
            '        require(cache.size() <= 2, "exercise127 capacity bound holds");\n'
            '        require(cache.keySet().equals(java.util.Set.of("c", "d")), '
            '"exercise127 keys are c and d after the fourth put");\n'
            '        require(cache.get("a") == null, "exercise127 a was evicted on the third put");\n'
            '        require(cache.get("b") == null, "exercise127 b was evicted on the fourth put");\n',
        ),
    ],
    "assertions": [
        "After a, b, c the keys are b and c, because a is evicted.",
        "get(a) returns null after the third put.",
        "After d the keys are c and d.",
        "Size never exceeds the capacity 2.",
    ],
    "expectedStdout": (
        "filled={b=2, c=3}\n"
        "hit=null\n"
        "afterHit={b=2, c=3}\n"
        "afterPut={c=3, d=4}\n"
        "evictedB=true\n"
        "size=2\n"
    ),
    "decisions": [
        "Access order is on, so the eldest entry is the least recently used key.",
        "A miss on get(a) does not reorder the map.",
    ],
    "wordingRepairs": [
        "提示要求预测第三次 put 后的内容。答案是容量改为 2。容量 2 时第三次 put 淘汰最久未用键。本批断言完整时间线。",
    ],
}

CASE_128 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": CLASS_ANCHOR,
            "new": "public class Main {\n" + HELPER,
        },
        rep(
            '        events.put(55, "logout");\n',
            '        events.put(55, "logout");\n'
            "        System.out.println(events.subMap(20, true, 50, true).size());\n"
            '        require(events.subMap(20, true, 50, true).size() == 2, "exercise128 range holds 25 and 40");\n'
            '        require(!events.subMap(20, true, 50, true).containsKey(10), "exercise128 10 is outside the range");\n'
            '        require(!events.subMap(20, true, 50, true).containsKey(55), "exercise128 55 is outside the range");\n'
            "        TreeMap<Integer, String> boundary = new TreeMap<>();\n"
            '        boundary.put(10, "below");\n'
            '        boundary.put(20, "lowEdge");\n'
            '        boundary.put(35, "middle");\n'
            '        boundary.put(50, "highEdge");\n'
            '        boundary.put(60, "above");\n'
            '        require(boundary.subMap(20, true, 50, true).size() == 3, "exercise128 inclusive 20 and 50");\n'
            '        require(boundary.subMap(20, false, 50, false).size() == 1, '
            '"exercise128 exclusive edges drop 20 and 50");\n',
        ),
    ],
    "assertions": [
        "The 20..50 range holds 25 and 40, so the count is 2.",
        "Keys 10 and 55 are outside the range.",
        "With keys 20 and 50 present, inclusive bounds count 3 entries.",
        "Exclusive bounds drop both edges and count 1 entry.",
    ],
    "expectedStdout": (
        "2\n"
        "all={10=login, 25=view, 40=edit, 55=logout}\n"
        "upto40={10=login, 25=view, 40=edit}\n"
        "from40={55=logout}\n"
        "window={25=view, 40=edit}\n"
        "floor30=view\n"
        "ceiling30=edit\n"
        "first=10=login\n"
        "windowSize=2\n"
    ),
    "decisions": [
        "The count prints before the legacy lines, because it runs right after population.",
        "The count runs before any later mutation of the backing map.",
    ],
    "wordingRepairs": [],
}

CASE_129 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": CLASS_ANCHOR,
            "new": "public class Main {\n" + HELPER,
        },
        rep(
            "        PriorityQueue<Integer> heap = new PriorityQueue<>();\n",
            "        PriorityQueue<Integer> heap = new PriorityQueue<>(Collections.reverseOrder());\n",
        ),
        rep(
            '        System.out.println("topZero=" + topK(scores, 0));\n',
            '        System.out.println("topZero=" + topK(scores, 0));\n'
            '        require(new java.util.HashSet<>(topK(scores, 3)).equals(java.util.Set.of(62, 70, 88)), '
            '"exercise129 smallest three membership");\n'
            '        require(topK(scores, 3).equals(List.of(88, 70, 62)), '
            '"exercise129 returned order stays descending");\n'
            '        require(topK(scores, 0).isEmpty(), "exercise129 k=0 returns an empty list");\n'
            '        require(topK(new int[0], 3).isEmpty(), "exercise129 empty input returns an empty list");\n',
        ),
    ],
    "assertions": [
        "The kept set is the three smallest values 62, 70, 88.",
        "The returned order stays 88, 70, 62 under the existing descending sort.",
        "k=0 returns an empty list because every offer is immediately polled.",
        "An empty input array returns an empty list.",
    ],
    "expectedStdout": (
        "top3=[88, 70, 62]\n"
        "top1=[62]\n"
        "topAll=[99, 95, 91, 88, 70, 62]\n"
        "topZero=[]\n"
    ),
    "decisions": [
        "A max-heap keeps the k smallest values, because poll removes the largest.",
        "The final descending sort is kept, so membership and output order differ.",
        "k=0 policy is explicit: the result is empty, not an exception.",
    ],
    "wordingRepairs": [],
}

CASE_131 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": CLASS_ANCHOR,
            "new": "public class Main {\n" + HELPER,
        },
        rep(
            "            while (!index.isEmpty() && values[index.peekLast()] <= values[i]) {\n",
            "            while (!index.isEmpty() && values[index.peekLast()] >= values[i]) {\n",
        ),
        rep(
            "        System.out.println(Arrays.toString(maxWindow(values, 0)));\n",
            "        System.out.println(Arrays.toString(maxWindow(values, 0)));\n"
            '        require(Arrays.equals(maxWindow(values, 3), new int[] {-1, -3, -3, -3, 3, 3}), '
            '"exercise131 k=3 minima");\n'
            '        require(Arrays.equals(maxWindow(new int[] {2, 2, 2}, 2), new int[] {2, 2}), '
            '"exercise131 equal elements");\n'
            '        require(Arrays.equals(maxWindow(values, 1), new int[] {1, 3, -1, -3, 5, 3, 6, 7}), '
            '"exercise131 k=1 keeps every value");\n'
            '        require(maxWindow(values, -1).length == 0, "exercise131 invalid k returns empty");\n'
            '        require(maxWindow(new int[0], 3).length == 0, "exercise131 empty input returns empty");\n',
        ),
    ],
    "assertions": [
        "k=3 minima are -1, -3, -3, -3, 3, 3.",
        "Equal elements keep one index, so 2, 2, 2 with k=2 yields 2, 2.",
        "k=1 keeps every value.",
        "Invalid k and empty input return an empty array.",
    ],
    "expectedStdout": (
        "[-1, -3, -3, -3, 3, 3]\n"
        "[1, 3, -1, -3, 5, 3, 6, 7]\n"
        "[-3]\n"
        "[]\n"
    ),
    "decisions": [
        "The expiry check and k validation stay unchanged; only the monotonic tail comparison flips.",
        "The historic method name maxWindow is kept even though it now returns minima.",
    ],
    "wordingRepairs": [
        "方法名 maxWindow 保留历史名称。答案改为求窗口最小值。本批保留方法名。本批断言改为最小值。",
    ],
}

CASE_132 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": CLASS_ANCHOR,
            "new": "public class Main {\n" + HELPER,
        },
        rep(
            '        System.out.println("removeIf=" + safe);\n',
            '        System.out.println("removeIf=" + safe);\n'
            "        List<Integer> list = new ArrayList<>(List.of(1, 2, 3, 4, 5, 6));\n"
            "        list.removeIf(value -> value < 3);\n"
            '        require(list.equals(List.of(3, 4, 5, 6)), "exercise132 removes all values below 3");\n'
            '        require(list.contains(3), "exercise132 3 is retained");\n'
            "        List<Integer> emptyList = new ArrayList<>();\n"
            "        emptyList.removeIf(value -> value < 3);\n"
            '        require(emptyList.isEmpty(), "exercise132 empty list stays empty");\n',
        ),
    ],
    "assertions": [
        "removeIf deletes 1 and 2 and keeps 3, 4, 5, 6.",
        "Value 3 is retained, so the bound is strict.",
        "The call raises no ConcurrentModificationException.",
        "An empty list stays empty.",
    ],
    "expectedStdout": (
        "afterIterator=[1, 3, 5]\n"
        "cmeCaught=true\n"
        "afterFailure=[1, 3]\n"
        "removeIf=[1, 3]\n"
    ),
    "decisions": [
        "The plan asks for an explicit mutable fixture. The case adds list and leaves numbers, failing and safe untouched.",
    ],
    "wordingRepairs": [],
}

CASE_133 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": CLASS_ANCHOR,
            "new": "public class Main {\n" + HELPER,
        },
        rep(
            '        System.out.println("afterCompute=" + new TreeMap<>(stock));\n',
            '        System.out.println("afterCompute=" + new TreeMap<>(stock));\n'
            '        List<String> words = List.of("a", "b", "a", "c", "a", "b");\n'
            "        Map<String, Integer> counts = new HashMap<>();\n"
            "        for (String word : words) {\n"
            "            counts.merge(word, 1, Integer::sum);\n"
            "        }\n"
            '        require(counts.equals(Map.of("a", 3, "b", 2, "c", 1)), "exercise133 exact frequency map");\n'
            '        require(counts.get("c") == 1, "exercise133 missing key starts at 1");\n'
            "        Map<String, Integer> single = new HashMap<>();\n"
            '        single.merge("solo", 1, Integer::sum);\n'
            '        single.merge("solo", 1, Integer::sum);\n'
            '        require(single.get("solo") == 2, "exercise133 repeated word increments");\n',
        ),
    ],
    "assertions": [
        "The exact frequency map is a=3, b=2, c=1.",
        "A key seen once keeps the value 1.",
        "A repeated word increments through the merge remapping function.",
    ],
    "expectedStdout": (
        "names=[ANN, BOB]\n"
        "stock={book=5, pen=5}\n"
        "afterCompute={book=5, pen=4}\n"
    ),
    "decisions": [
        "The source has no counts map, so the case adds a concrete word list and a fresh counts map.",
        "The existing stock map stays untouched and keeps its own meaning.",
    ],
    "wordingRepairs": [],
}


CASES = {
    "123": CASE_123,
    "124": CASE_124,
    "125": CASE_125,
    "126": CASE_126,
    "127": CASE_127,
    "128": CASE_128,
    "129": CASE_129,
    "131": CASE_131,
    "132": CASE_132,
    "133": CASE_133,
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

        candidate_task = dict(spec.get("candidateTaskRepairs") or {})
        if candidate_task:
            candidate_task["originalPrompt"] = rec["task"]["prompt"]
            candidate_task["originalPromptSha256"] = sha256_text(rec["task"]["prompt"])
            candidate_task["candidatePromptSha256"] = sha256_text(candidate_task["prompt"])
            candidate_task.setdefault("changedFields", ["prompt"])
            candidate_task["appliedToCore"] = False

        candidate_primary = dict(spec.get("candidatePrimaryCodeCorrection") or {})
        if candidate_primary:
            candidate_primary["originalSnippetSha256"] = sha256_text(candidate_primary["originalSnippet"])
            candidate_primary["candidateSnippetSha256"] = sha256_text(candidate_primary["candidateSnippet"])
            candidate_primary["appliedToCore"] = False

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
                "originalAnswerFragment": rec["task"]["answer"],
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
                "candidateTaskRepairs": candidate_task,
                "candidatePrimaryCodeCorrection": candidate_primary,
                "fieldConsistency": spec.get("fieldConsistency", ""),
                "expectedCompileExit": 0,
                "expectedRuntimeExit": 0,
                "runtimeExecutionAllowed": True,
                "javaValidityProved": False,
            }
        )

    manifest = {
        "schemaVersion": 1,
        "batch": "java-exercise-batch-c",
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