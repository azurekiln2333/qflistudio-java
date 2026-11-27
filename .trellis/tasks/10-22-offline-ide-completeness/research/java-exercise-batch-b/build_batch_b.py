#!/usr/bin/env python3
"""Author batch B (IDs 111,113,114,116,117,118,119,120,121,122) source-only cases.

Pure Python, standard library only. No JDK, no build, no device.
Reads the authoritative remaining-contexts snapshot, applies declared exact
assembly operations to each recorded primary source, writes complete Java 17
programs plus a manifest. It does NOT compile or run anything.

Run:
    python build_batch_b.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TASK_RESEARCH = os.path.dirname(HERE)
INVENTORY = os.path.join(TASK_RESEARCH, "java-exercise-remaining-contexts-20261024.json")
BATCH_A = os.path.join(TASK_RESEARCH, "java-exercise-batch-a")
CORE = "D:/MyNewProjects/qfli_studio_core"
V1_DIR = os.path.join(TASK_RESEARCH, "java-exercise-semantic-cases")

ASSIGNED = ["111", "113", "114", "116", "117", "118", "119", "120", "121", "122"]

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


CASE_111 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": "            if (!Character.isLetterOrDigit(a)) {\n",
            "new": "            if (!Character.isDigit(a)) {\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "            } else if (!Character.isLetterOrDigit(b)) {\n",
            "new": "            } else if (!Character.isDigit(b)) {\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("empty=" + isPalindrome(""));\n',
            "new": (
                '        System.out.println("empty=" + isPalindrome(""));\n'
                '        require(isPalindrome("12a21"), "exercise111 letters inside a digit string are skipped on both sides");\n'
                '        require(isPalindrome("1221!"), "exercise111 a trailing non-digit is skipped from the right");\n'
                '        require(isPalindrome("!1221"), "exercise111 a leading non-digit is skipped from the left");\n'
                '        require(!isPalindrome("1231"), "exercise111 differing digits are not a palindrome");\n'
                '        require(!isPalindrome("12x31"), "exercise111 a skipped inner character does not rescue a mismatch");\n'
                '        require(isPalindrome("abc"), "exercise111 a string with no digits is skipped entirely under the digit-only policy");\n'
                '        require(!Character.isDigit(\'a\') && Character.isDigit(\'7\'), "exercise111 the predicate is digit-only");\n'
            ),
        },
    ],
    "assertions": [
        "Non-digits are skipped on both sides: isPalindrome(12a21), isPalindrome(1221!) and isPalindrome(!1221) are true.",
        "Differing digits fail: isPalindrome(1231) and isPalindrome(12x31) are false.",
        "A string with no digits, such as abc, is skipped entirely and returns true under the digit-only policy.",
    ],
    "expectedStdout": "plain=true\nsentence=true\nnegative=true\nsingle=true\nempty=true\n",
    "decisions": [
        "Both skip branches change from isLetterOrDigit to isDigit, mirroring the left branch shown in the answer.",
        "The legacy demonstrations contain no digits, so all five legacy lines now print true. The authored digit fixtures distinguish the policy.",
        "The skip policy is digit-only. A string with no digits is skipped on both sides and returns true; this is recorded, not silently hidden.",
    ],
}

CASE_113 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '    static final Pattern LINE = Pattern.compile("(?<level>[A-Z]+) (?<time>[0-9]{2}:[0-9]{2}) (?<msg>.+)");\n',
            "new": '    static final Pattern LINE = Pattern.compile("(?<level>[A-Z]+) (?<time>[0-9]{2}:[0-9]{2}) (?<msg>.*)");\n',
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("groups=" + LINE.matcher("WARN 11:59 slow").groupCount());\n',
            "new": (
                '        System.out.println("groups=" + LINE.matcher("WARN 11:59 slow").groupCount());\n'
                '        require(parse("INFO 09:30 ").equals("INFO/09:30/"), "exercise113 an empty message after the required space matches");\n'
                '        require(parse("INFO 09:30").equals("invalid: INFO 09:30"), "exercise113 the required space before the message is not optional");\n'
                '        require(parse("WARN 11:59 slow").equals("WARN/11:59/slow"), "exercise113 a nonempty message is preserved");\n'
                '        require(parse("debug 10:02 short level").startsWith("invalid: "), "exercise113 a lowercase level is rejected");\n'
                '        require(parse("INFO 9:03 bad time").startsWith("invalid: "), "exercise113 a one-digit hour is rejected");\n'
                '        require(LINE.matcher("WARN 11:59 ").groupCount() == 3, "exercise113 named groups stay three");\n'
            ),
        },
    ],
    "assertions": [
        "Only .+ becomes .*; the level, the two-digit time and the literal separator spaces are unchanged.",
        "An empty message still needs its separating space, so INFO 09:30 without the trailing space stays invalid.",
        "A nonempty message is preserved and the named group count stays three.",
    ],
    "expectedStdout": "INFO/09:30/service started\nERROR/10:01/disk full\ninvalid: debug 10:02 short level\ninvalid: INFO 9:03 bad time\ngroups=3\n",
    "decisions": [
        "Only the msg quantifier becomes .*, matching the answer field exactly; the declaration and terminator stay.",
        "The empty-message fixture keeps the required separator space, so .* is not changed into an optional whole suffix.",
    ],
}

CASE_114 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": "    static List<Integer> search(String text, String pattern) {\n",
            "new": (
                "    static int search(String text, String pattern) {\n"
                "        if (pattern.isEmpty()) {\n"
                "            return 0;\n"
                "        }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": "        List<Integer> hits = new ArrayList<>();\n",
            "new": "",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "            if (matched == pattern.length()) {\n"
                "                hits.add(i - pattern.length() + 1);\n"
                "                matched = table[matched - 1];\n"
                "            }\n"
                "        }\n"
                "        return hits;\n"
                "    }\n"
            ),
            "new": (
                "            if (matched == pattern.length()) {\n"
                "                return i - pattern.length() + 1;\n"
                "            }\n"
                "        }\n"
                "        return -1;\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println(search("abc", "z"));\n',
            "new": (
                '        System.out.println(search("abc", "z"));\n'
                '        require(search("ababababaca", "ababaca") == 4, "exercise114 the only occurrence is index 4");\n'
                '        require(search("aaaaa", "aa") == 0, "exercise114 the first of repeated overlapping matches is index 0");\n'
                '        require(search("abcabc", "cab") == 2, "exercise114 an interior match is found");\n'
                '        require(search("abc", "z") == -1, "exercise114 an absent pattern returns -1");\n'
                '        require(search("abc", "") == 0, "exercise114 an empty pattern follows the String.indexOf policy of index 0");\n'
                '        require(search("", "a") == -1, "exercise114 an empty text has no nonempty pattern");\n'
            ),
        },
    ],
    "assertions": [
        "The return type becomes int; the hits collection and the reset after a match are removed.",
        "The method returns the first index only, so repeated and overlapping matches keep index 0.",
        "An absent pattern returns -1, and the empty-pattern policy is index 0, matching String.indexOf.",
        "The prefix-function demonstration is unchanged.",
    ],
    "expectedStdout": "[0, 0, 1, 2, 3, 0, 1]\n4\n0\n-1\n",
    "decisions": [
        "The existing method is changed in place, not duplicated, so the int return type replaces List<Integer>.",
        "Empty-pattern policy: return 0, matching String.indexOf(\"\") == 0. This is documented because the original would throw on an empty pattern.",
        "The two now-unused java.util imports are left in place; unused imports are legal Java and do not change stdout.",
    ],
    "taskWordingClarification": [
        "The plan says the return type must become int and the no-match value is -1. The empty-pattern case is not stated in the prompt; the authored case fixes it to index 0 and records the choice.",
    ],
}

CASE_116 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": "    public static void main(String[] args) {\n",
            "new": (
                "    public static void main(String[] args) {\n"
                '        String a = "agbdba";\n'
                "        int best = buildTable(a, new StringBuilder(a).reverse().toString())[a.length()][a.length()];\n"
                '        require(best == 5, "exercise116 the LPS length of agbdba is 5 as a subsequence");\n'
                '        require(buildTable("abcde", "edcba")[5][5] == 1, "exercise116 a distinct-character string has LPS 1");\n'
                '        require(buildTable("", "")[0][0] == 0, "exercise116 the empty string has LPS 0");\n'
                '        require(buildTable("aab", "baa")[3][3] == 2, "exercise116 aab has LPS 2");\n'
            ),
        },
    ],
    "assertions": [
        "The LCS length of a and reverse(a) is the longest palindromic subsequence length.",
        "agbdba has LPS length 5; a distinct-character string has 1; the empty string has 0; aab has 2.",
        "Subsequence is not substring: agbdba has LPS 5 while its longest palindromic substring is bdb of length 3.",
    ],
    "expectedStdout": "length=4\nlcs=GTAB\nnone=\nself=java\n",
    "decisions": [
        "A local fixture named a is added in main, as the plan requires, because a previously existed only as a method parameter.",
        "Subsequence versus substring is stated as a discriminator: agbdba has LPS 5 and a longest palindromic substring of 3, so the two readings differ on the same fixture.",
        "The answer is asserted, not printed, so the legacy stdout is unchanged.",
    ],
}

CASE_117 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n"
            + helper_block(
                "    static int longestLength(String text) {\n"
                "        return longest(text).length();\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("single=" + longest("x"));\n',
            "new": (
                '        System.out.println("single=" + longest("x"));\n'
                '        require(longestLength("") == 0, "exercise117 the empty string has palindrome length 0");\n'
                '        require(longestLength("babad") == 3, "exercise117 an odd palindrome has length 3");\n'
                '        require(longestLength("cbbd") == 2, "exercise117 an even palindrome has length 2");\n'
                '        require(longestLength("x") == 1, "exercise117 a single character has length 1");\n'
                '        require(longestLength("babad") == longest("babad").length(), "exercise117 the length wrapper agrees with the substring helper");\n'
            ),
        },
    ],
    "assertions": [
        "The new method returns the length of the existing longest substring result.",
        "Empty text returns 0, odd and even palindromes return their lengths, and a single character returns 1.",
        "No assumption is made about tied text: babad has both bab and aba, so only the length is asserted.",
    ],
    "expectedStdout": "babad=bab\ncbbd=bb\naba=aba\nsingle=x\n",
    "decisions": [
        "longestLength is added at class level next to the require helper, not nested inside main.",
        "Only the length is asserted, because babad has two length-3 palindromes and the helper's tie choice is not part of the requirement.",
    ],
}

CASE_118 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": "    static final long BASE = 131;\n",
            "new": "    static final long BASE = 31;\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println(search("abc", "abcd"));\n',
            "new": (
                '        System.out.println(search("abc", "abcd"));\n'
                '        require(BASE == 31, "exercise118 BASE is now 31");\n'
                '        require(search("abracadabra", "abra").equals(List.of(0, 7)), "exercise118 BASE 31 keeps both non-overlapping hits");\n'
                '        require(search("aaaa", "aa").equals(List.of(0, 1, 2)), "exercise118 BASE 31 keeps overlapping hits");\n'
                '        require(search("abc", "d").isEmpty(), "exercise118 an absent pattern has no hits");\n'
                '        require(search("abc", "abcd").isEmpty(), "exercise118 a longer pattern has no hits");\n'
            ),
        },
    ],
    "assertions": [
        "Only the BASE value changes; the MOD constant and the candidate text verification stay.",
        "The occurrence indexes are unchanged because a hash match still requires regionMatches.",
        "Duplicate overlapping hits and an absent pattern keep the same results.",
    ],
    "expectedStdout": "[0, 7]\n[0, 1, 2]\n[]\n[]\n",
    "decisions": [
        "The existing BASE field is replaced in place rather than duplicated.",
        "Correctness does not depend on the hash alone, so the same indexes are asserted explicitly under BASE 31.",
    ],
}

CASE_119 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "    static String keyOf(String word) {\n"
                "        char[] letters = word.toCharArray();\n"
                "        Arrays.sort(letters);\n"
                "        return new String(letters);\n"
                "    }\n"
            ),
            "new": (
                "    static String keyOf(String word) {\n"
                "        int[] count = new int[26];\n"
                "        for (char c : word.toCharArray()) {\n"
                "            count[c - 97]++;\n"
                "        }\n"
                "        StringBuilder key = new StringBuilder();\n"
                "        for (int i = 0; i < 26; i++) {\n"
                "            if (count[i] > 0) {\n"
                "                key.append((char) ('a' + i)).append(count[i]);\n"
                "            }\n"
                "        }\n"
                "        return key.toString();\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("oneGroup=" + grouped.get("aet"));\n',
            "new": (
                '        System.out.println("oneGroup=" + grouped.get(keyOf("eat")));\n'
                '        require(keyOf("eat").equals(keyOf("tea")), "exercise119 the count key groups anagrams");\n'
                '        require(!keyOf("eat").equals(keyOf("tan")), "exercise119 the count key separates non-anagrams");\n'
                '        require(!keyOf("a").equals(keyOf("aaaaaaaaaa")), "exercise119 count 1 and count 10 produce different keys");\n'
                '        require(keyOf("aab").equals(keyOf("aba")), "exercise119 repeated letters are counted, not sorted");\n'
                '        require(grouped.get(keyOf("eat")).equals(List.of("eat", "tea", "ate")), "exercise119 the eat group keeps first-appearance order");\n'
            ),
        },
    ],
    "assertions": [
        "keyOf uses a 26-slot count array and never sorts letters.",
        "Each nonzero count is prefixed by its letter, so count 1 and count 10 produce different keys.",
        "Anagrams still share a key and non-anagrams keep separate keys; the eat group keeps first-appearance order.",
    ],
    "expectedStdout": "groups={a1e1t1=[eat, tea, ate], a1n1t1=[tan, nat], a1b1t1=[bat]}\nkeys=[a1b1t1, a1e1t1, a1n1t1]\ncount=3\noneGroup=[eat, tea, ate]\n",
    "decisions": [
        "The recorded answer fragment lacks the String return and a key encoding, so a complete key is authored.",
        "The key encodes letter plus count for each nonzero slot, which avoids ambiguous count concatenation such as 10 versus 1.",
        "The key domain is lowercase a..z, matching the fixed fixture; count[c - 97] would throw for any other character.",
        "The legacy oneGroup lookup is updated from the sorted literal aet to keyOf(\"eat\"), because the key encoding changed with the method.",
    ],
    "taskWordingClarification": [
        "The prompt asks for a count-based key but does not define the key encoding. The authored case defines it as letter-plus-count pairs and records it.",
    ],
}

CASE_120 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("ordered=" + ordered);\n',
            "new": (
                "        java.util.List<String> firstThree = new java.util.ArrayList<>(ordered).subList(0, 3);\n"
                "        System.out.println(firstThree);\n"
                '        require(firstThree.equals(java.util.List.of("home", "search", "detail")), "exercise120 the first three pages keep first-appearance order");\n'
                "        java.util.List<String> small = new java.util.ArrayList<>(java.util.List.of(\"home\", \"search\"));\n"
                '        require(small.subList(0, Math.min(3, small.size())).equals(java.util.List.of("home", "search")), "exercise120 the fewer-than-three policy caps the end at the size");\n'
                '        System.out.println("ordered=" + ordered);\n'
            ),
        },
    ],
    "assertions": [
        "The first three unique pages in first-appearance order are home, search and detail.",
        "The fixed fixture has exactly three unique pages, so subList(0, 3) is in range.",
        "The fewer-than-three policy is explicit: the end index is capped with Math.min(3, size).",
    ],
    "expectedStdout": "[home, search, detail]\nordered=[home, search, detail]\nrepeats=3\nsize=3\nsorted=[detail, home, search]\nduplicateAdd=false\n",
    "decisions": [
        "The new print is inserted after the visit loop, as the plan requires, before the legacy ordered print.",
        "The plan assumes at least three unique items. The case pins the fixed fixture order and adds a Math.min cap to state the fewer-than-three policy explicitly.",
        "The legacy lines are unchanged except for the added first line.",
    ],
}

CASE_121 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n" + helper_block(),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        middle.set(0, "B");\n',
            "new": (
                "        List<String> part = new ArrayList<>(all.subList(1, 3));\n"
                '        require(part.equals(List.of("b", "c")), "exercise121 the copied slice holds b,c before mutation");\n'
                '        middle.set(0, "B");\n'
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("copySize=" + copy.size());\n',
            "new": (
                '        System.out.println("copySize=" + copy.size());\n'
                '        require(part.equals(List.of("b", "c")), "exercise121 the copy is independent of later source mutations");\n'
                '        part.add("z");\n'
                '        require(all.indexOf("z") < 0, "exercise121 mutating the copy does not change the source list");\n'
            ),
        },
    ],
    "assertions": [
        "The independent copy is taken before the destructive view mutations, while all is still a,b,c,d,e.",
        "The copy keeps b,c after the source list is mutated by set, remove and add.",
        "Mutating the copy does not change the source list.",
    ],
    "expectedStdout": "view=[b, c, d]\nafterSet=[a, B, c, d, e]\nafterRemove=[a, B, c, e]\ncopy=[a, B]\ncopySize=2\n",
    "decisions": [
        "The copied slice is inserted immediately before middle.set, because timing matters once the source list is mutated.",
        "The copy is asserted both before and after the later mutations to show independence.",
    ],
}

CASE_122 = {
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": "public class Main {\n",
            "new": "public class Main {\n"
            + helper_block(
                "    static final class Node {\n"
                "        final String name;\n"
                "\n"
                "        Node(String name) {\n"
                "            this.name = name;\n"
                "        }\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("size=" + stack.size());\n',
            "new": (
                '        System.out.println("size=" + stack.size());\n'
                "        Deque<Node> nodes = new LinkedList<>();\n"
                '        Node first = new Node("first");\n'
                '        Node second = new Node("second");\n'
                "        nodes.offerLast(first);\n"
                "        nodes.offerLast(second);\n"
                "        Node next = nodes.pollFirst();\n"
                '        require(next == first, "exercise122 pollFirst returns the identity enqueued first");\n'
                '        require(nodes.pollFirst() == second, "exercise122 FIFO order keeps second after first");\n'
                '        require(nodes.pollFirst() == null, "exercise122 an empty queue polls null");\n'
            ),
        },
    ],
    "assertions": [
        "A Deque<Node> FIFO queue is built with offerLast and pollFirst.",
        "The polled node is the same object identity that was enqueued first, then second.",
        "Polling an empty queue returns null.",
    ],
    "expectedStdout": "queue=[zero, first, second]\nhead=zero\npolled=zero\nremaining=[first, second]\nstack=[3, 2, 1]\npopped=3\nsize=2\n",
    "decisions": [
        "A separate Node queue fixture is built, because the existing queue is Deque<String> and the answer uses Node.",
        "Node is added as a static nested class at class level next to the require helper.",
        "Identity is checked with == so order and identity are both covered; the existing String queue and stack demonstrations are unchanged.",
    ],
}


CASES = {
    "111": CASE_111,
    "113": CASE_113,
    "114": CASE_114,
    "116": CASE_116,
    "117": CASE_117,
    "118": CASE_118,
    "119": CASE_119,
    "120": CASE_120,
    "121": CASE_121,
    "122": CASE_122,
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


def frozen_batch_a_hashes():
    """Record the repaired batch A bytes as an observation guard; A is not edited here.

    Under the authorized D1-D4 repairs, batch A's manifest and cases 001, 101 and
    104 changed. These guards were refreshed to the repaired actual bytes after
    batch A's own validator passed. The last refresh was taken at the latest
    stable batch A state, whose validator reported 306 checks and
    ALL INTEGRITY CHECKS PASSED. The guard is not weakened or removed.
    """
    manifest = os.path.join(BATCH_A, "manifest.json")
    data = {"manifest.json": sha256_file(manifest)}
    with open(manifest, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    for case in payload["cases"]:
        rel = case["source"]
        data["batch-a/" + rel] = sha256_file(os.path.join(BATCH_A, rel))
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
            "taskWordingClarification": spec.get("taskWordingClarification", []),
            "expectedCompileExit": 0,
            "expectedRuntimeExit": 0,
            "runtimeExecutionAllowed": True,
            "javaValidityProved": False,
            "appliedToCore": False,
        }
        cases_out.append(case)

    manifest = {
        "schemaVersion": 1,
        "batch": "java-exercise-batch-b",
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
        "appliedToCore": False,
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
        "frozenBatchA": frozen_batch_a_hashes(),
        "frozenBatchAContext": {
            "note": (
                "Batch A is p3-owned and is not edited here. These guards were refreshed to the "
                "repaired actual batch A bytes after the authorized D1-D4 repairs changed A's "
                "manifest and cases 001, 101 and 104. The last refresh was taken at the latest "
                "stable batch A state, whose validator reported 306 checks and passed. The guard "
                "is neither weakened nor removed."
            ),
            "aValidatorChecks": 306,
            "aValidatorResult": "ALL INTEGRITY CHECKS PASSED",
            "aRepairedCaseIds": ["001", "101", "104"],
            "aRepairedManifest": True,
            "aUnrunUnchanged": True,
        },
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