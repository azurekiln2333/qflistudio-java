"""Batch F case specifications (IDs 156-160, 162-166).

Each spec is a set of `unique-exact-replacement` operations applied to the exact
primary source recorded in the frozen inventory. Nothing here compiles or runs
Java.

`stdoutModel` states how the expected stdout lines arise. A loop that prints once
per element contributes several lines from one `println` call, so the validator
checks `println count <= expected line count` rather than equality.

Batch F deliberately has no cross-batch freeze guards: it depends only on the
inventory and the live core source hashes.
"""

ASSIGNED = ["156", "157", "158", "159", "160", "162", "163", "164", "165", "166"]

HELPER_ANCHOR = "public class Main {\n"

SPECS = {}

SPECS["156"] = {
    "stdoutModel": "four legacy println lines plus two added println lines",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "        int max = Arrays.stream(values).max().orElse(0);\n",
            "new": (
                "        int max = Arrays.stream(values).max().orElse(0);\n"
                "        if (max > 10000) {\n"
                "            return values.clone();\n"
                "        }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println(Arrays.toString(countingSort(new int[] {5, 5, 5})));\n',
            "new": (
                '        System.out.println(Arrays.toString(countingSort(new int[] {5, 5, 5})));\n'
                "        int[] unchanged = countingSort(new int[] {10001, 3, 7});\n"
                '        System.out.println("overThreshold=" + Arrays.toString(unchanged));\n'
                "        int[] boundary = countingSort(new int[] {10000, 0, 5});\n"
                '        System.out.println("boundary=" + boundary.length + " last=" + boundary[boundary.length - 1]);\n'
                "        int[] source = new int[] {10001, 3};\n"
                "        int[] clone = countingSort(source);\n"
                "        clone[0] = -1;\n"
                '        require(source[0] == 10001, "exercise156 the returned clone does not share storage with the input");\n'
                '        require(Arrays.equals(unchanged, new int[] {10001, 3, 7}), "exercise156 a max above the threshold keeps the original order");\n'
                '        require(boundary[boundary.length - 1] == 10000, "exercise156 a max equal to the threshold still sorts");\n'
                '        require(countingSort(new int[] {}).length == 0, "exercise156 the empty array still returns empty");\n'
            ),
        },
    ],
    "assertions": [
        "A maximum above 10000 is returned as an unchanged clone, so order stays 10001, 3, 7 rather than sorted.",
        "A maximum equal to 10000 is not over the threshold, so the array still sorts and ends at 10000.",
        "Mutating the returned clone leaves the input array untouched, so the clone is independent storage.",
        "The empty array still returns an empty array through the existing early return.",
    ],
    "expectedStdout": (
        "[1, 2, 2, 3, 3, 4, 8]\n"
        "[0]\n"
        "[]\n"
        "[5, 5, 5]\n"
        "overThreshold=[10001, 3, 7]\n"
        "boundary=3 last=10000\n"
    ),
    "decisions": [
        "The guard is inserted immediately after max and before the counts allocation, as the plan requires.",
        "The threshold comparison is strictly greater than 10000, so exactly 10000 still sorts; the boundary case is asserted.",
        "The clone is checked for storage independence by mutating the result and re-reading the input.",
    ],
    "taskWordingClarification": [
        "The prompt says to return the original array when the maximum is over the threshold. The answer returns values.clone(), so the returned array is a copy, not the same array object. The case asserts copy semantics and records that the guard never returns the identical array instance.",
    ],
}

SPECS["157"] = {
    "stdoutModel": "eight legacy println lines, unchanged count; differentRoot is false because nodes 0 and 3 sit in two disjoint components",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": ("            groups--;\n" "            return true;\n" "        }\n" "    }\n"),
            "new": (
                "            groups--;\n"
                "            return true;\n"
                "        }\n"
                "\n"
                "        public int groups() {\n"
                "            return groups;\n"
                "        }\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("groups=" + set.groups);\n',
            "new": (
                '        System.out.println("groups=" + set.groups);\n'
                "        require(set.groups() == 3, \"exercise157 three successful unions leave three components\");\n"
                '        require(set.groups() == set.groups, "exercise157 the getter agrees with the tracked field");\n'
                "        int beforeDuplicate = set.groups();\n"
                "        boolean duplicate = set.union(0, 2);\n"
                '        require(!duplicate && set.groups() == beforeDuplicate, "exercise157 a repeated union does not decrement the count");\n'
                "        DisjointSet fresh = new DisjointSet(4);\n"
                '        require(fresh.groups() == 4, "exercise157 a fresh set starts with one component per node");\n'
                '        require(set.find(0) == set.find(2), "exercise157 nodes 0 and 2 share one component after the unions");\n'
                '        require(set.find(0) != set.find(3), "exercise157 nodes 0 and 3 stay in disjoint components");\n'
                '        require(!(set.find(0) == set.find(3)), "exercise157 the printed differentRoot expression is false");\n'
            ),
        },
    ],
    "assertions": [
        "Six nodes start as six components.",
        "The three successful unions of the legacy sequence leave three components.",
        "The public getter returns the same value as the tracked field, which the enclosing class can read directly.",
        "A repeated union returns false and does not decrement the component count again.",
        "A fresh set of four nodes starts at four components.",
        "Nodes 0 and 2 share one component, so sameRoot prints true.",
        "Nodes 0 and 3 stay in disjoint components, so find(0) == find(3) is false and differentRoot prints false.",
    ],
    "expectedStdout": (
        "initialGroups=6\n"
        "union01=true\n"
        "union12=true\n"
        "union01Again=false\n"
        "union34=true\n"
        "sameRoot=true\n"
        "differentRoot=false\n"
        "groups=3\n"
    ),
    "stdoutFacts": [
        {"label": "initialGroups=", "value": "6"},
        {"label": "union01=", "value": "true"},
        {"label": "union12=", "value": "true"},
        {"label": "union01Again=", "value": "false"},
        {"label": "union34=", "value": "true"},
        {"label": "sameRoot=", "value": "true"},
        {"label": "differentRoot=", "value": "false"},
        {"label": "groups=", "value": "3"},
    ],
    "decisions": [
        "The getter is added inside DisjointSet after union, so the private field is exposed without changing existing behaviour.",
        "The union logic already decrements exactly once per successful union, so the getter is added and the union body is left untouched.",
        "The getter-versus-field check is allowed because the enclosing class can read the nested class private field, and the legacy code already prints it.",
        "A review defect was fixed here: the legacy line prints (find(0) == find(3)), and nodes 0 and 3 sit in two disjoint components, so the value is false. The expected line now records false, and explicit requires assert that the roots agree for 0 and 2 and differ for 0 and 3. The authored expression is unchanged.",
        "The stdoutFacts list records each deterministic legacy value separately from the expected stdout text, so a wrong expected value can be rejected mechanically instead of only by comparing labels.",
    ],
    "taskWordingClarification": [],
}

SPECS["158"] = {
    "stdoutModel": "six legacy println lines plus one added total println",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("average=" + (prefix[values.length] / (double) values.length));\n',
            "new": (
                '        System.out.println("average=" + (prefix[values.length] / (double) values.length));\n'
                "        int total = range(prefix, 2, 6);\n"
                '        System.out.println("total=" + total);\n'
                '        require(total == 19, "exercise158 indices 2 through 5 sum to 19");\n'
                '        require(total == range(prefix, 2, 5) + values[5], "exercise158 the half-open end 6 keeps index 5");\n'
                '        require(range(prefix, 3, 3) == 0, "exercise158 an empty range sums to zero");\n'
            ),
        },
    ],
    "assertions": [
        "The inclusive range 2 through 5 is expressed as the half-open range 2 to 6 and sums to 19.",
        "Ending at 5 instead of 6 drops index 5, which shows the right end is exclusive.",
        "An empty range with equal ends sums to zero.",
    ],
    "expectedStdout": (
        "prefix=[0, 3, 4, 8, 9, 14, 23, 25]\n"
        "sum0to7=25\n"
        "sum1to4=6\n"
        "sum0to0=0\n"
        "full=25\n"
        "average=3.5714285714285716\n"
        "total=19\n"
    ),
    "decisions": [
        "The plan says to add range(prefix, 2, 6) after prefix creation. The block is added at the end of main instead, because prefix is equally available there and the six legacy lines keep their order.",
        "The inclusive 2..5 request maps to the exclusive upper bound 6, and the mapping is asserted from both sides.",
    ],
    "taskWordingClarification": [],
}

SPECS["159"] = {
    "stdoutModel": "six legacy println lines, now printing substrings instead of lengths",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "    static int longestUnique(String text) {\n"
                "        Map<Character, Integer> lastSeen = new HashMap<>();\n"
                "        int best = 0;\n"
                "        int left = 0;\n"
                "        for (int right = 0; right < text.length(); right++) {\n"
                "            char c = text.charAt(right);\n"
                "            Integer previous = lastSeen.get(c);\n"
                "            if (previous != null && previous >= left) {\n"
                "                left = previous + 1;\n"
                "            }\n"
                "            lastSeen.put(c, right);\n"
                "            best = Math.max(best, right - left + 1);\n"
                "        }\n"
                "        return best;\n"
                "    }\n"
            ),
            "new": (
                "    static String longestUnique(String text) {\n"
                "        Map<Character, Integer> lastSeen = new HashMap<>();\n"
                "        int bestStart = 0;\n"
                "        int bestLength = 0;\n"
                "        int left = 0;\n"
                "        for (int right = 0; right < text.length(); right++) {\n"
                "            char c = text.charAt(right);\n"
                "            Integer previous = lastSeen.get(c);\n"
                "            if (previous != null && previous >= left) {\n"
                "                left = previous + 1;\n"
                "            }\n"
                "            lastSeen.put(c, right);\n"
                "            if (right - left + 1 > bestLength) {\n"
                "                bestLength = right - left + 1;\n"
                "                bestStart = left;\n"
                "            }\n"
                "        }\n"
                "        return text.substring(bestStart, bestStart + bestLength);\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("allUnique=" + longestUnique("abcdef"));\n',
            "new": (
                '        System.out.println("allUnique=" + longestUnique("abcdef"));\n'
                '        require(longestUnique("abcabcbb").equals("abc"), "exercise159 the first maximal window is abc");\n'
                '        require(longestUnique("pwwkew").equals("wke"), "exercise159 the maximal window is wke");\n'
                '        require(longestUnique("").isEmpty(), "exercise159 the empty text returns the empty string");\n'
                '        require(longestUnique("abcdef").equals("abcdef"), "exercise159 an all-unique text returns the whole text");\n'
                '        require("abcabcbb".contains(longestUnique("abcabcbb")), "exercise159 the returned window is contiguous in the source");\n'
                '        String window = longestUnique("abcabcbb");\n'
                '        require(window.chars().distinct().count() == window.length(), "exercise159 the returned window has no repeated character");\n'
            ),
        },
    ],
    "assertions": [
        "The helper now returns the substring itself, so every legacy line prints text rather than a length.",
        "abcabcbb yields abc, pwwkew yields wke, an all-unique text yields the whole text, and the empty text yields the empty string.",
        "The returned window is contiguous in the source text and has no repeated character.",
        "Tie policy: the comparison is strictly greater, so the first window that reaches the maximal length is kept.",
    ],
    "expectedStdout": (
        "abcabcbb=abc\n"
        "bbbbb=b\n"
        "pwwkew=wke\n"
        "empty=\n"
        "single=a\n"
        "allUnique=abcdef\n"
    ),
    "decisions": [
        "The existing method is rewritten in place: the int length becomes trackable bestStart and bestLength locals and the return becomes the answer substring.",
        "Ties keep the first maximal window because the length comparison is strictly greater than the current best.",
        "The empty text needs no special branch: bestLength stays 0, so substring(0, 0) is the empty string.",
        "The main call sites are unchanged because String concatenation already works for the new return type.",
    ],
    "taskWordingClarification": [
        "The prompt asks for the substring instead of the length but does not state the tie policy. The case fixes first-maximal-window and records it.",
    ],
}

SPECS["160"] = {
    "stdoutModel": "seven legacy println lines, now printing document texts instead of ids",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "    static List<Integer> search(Map<String, TreeSet<Integer>> index, String... words) {\n",
            "new": (
                "    static List<String> search(Map<String, TreeSet<Integer>> index, List<String> documents, String... words) {\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": "        return result == null ? List.of() : new ArrayList<>(result);\n",
            "new": (
                "        return result == null ? List.of() : result.stream().map(documents::get)"
                ".collect(java.util.stream.Collectors.toList());\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                '        System.out.println("javaAndMap=" + search(index, "java", "map"));\n'
                '        System.out.println("collectionsAndJava=" + search(index, "collections", "java"));\n'
                '        System.out.println("missing=" + search(index, "java", "python"));\n'
            ),
            "new": (
                '        System.out.println("javaAndMap=" + search(index, documents, "java", "map"));\n'
                '        System.out.println("collectionsAndJava=" + search(index, documents, "collections", "java"));\n'
                '        System.out.println("missing=" + search(index, documents, "java", "python"));\n'
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("docCount=" + documents.size());\n',
            "new": (
                '        System.out.println("docCount=" + documents.size());\n'
                '        require(search(index, documents, "java", "map").equals(List.of("java collections map", "java streams map filter")), '
                '"exercise160 the two matching documents come back in id order");\n'
                '        require(search(index, documents, "collections", "java").equals(List.of("java collections map")), '
                '"exercise160 the multiword intersection narrows to one document");\n'
                '        require(search(index, documents, "java", "python").isEmpty(), "exercise160 a missing word yields no document");\n'
                '        require(search(index, documents).isEmpty(), "exercise160 a query with no words yields no document");\n'
                '        require(search(index, documents, "Java").isEmpty(), "exercise160 the index is lowercase only");\n'
            ),
        },
    ],
    "assertions": [
        "The result maps document ids back to the exact document texts.",
        "The two-word query returns both matching documents in id order.",
        "A multiword intersection narrows to the single document containing both words.",
        "A word that is absent returns no document, so the empty return is preserved.",
        "A query with no words returns no document because the accumulated result stays null.",
        "The index stores lowercase words only, so a mixed-case query finds nothing.",
    ],
    "expectedStdout": (
        "words=[collections, filter, java, kotlin, map, streams]\n"
        "java=[0, 1]\n"
        "map=[0, 1]\n"
        "javaAndMap=[java collections map, java streams map filter]\n"
        "collectionsAndJava=[java collections map]\n"
        "missing=[]\n"
        "docCount=3\n"
    ),
    "decisions": [
        "documents is main-local, so the plan's required extra parameter is added to search and all three call sites are updated.",
        "The null-result guard is kept, so a query with no words still returns an empty list instead of throwing.",
        "The id sets stay TreeSet, so the mapped documents come back in ascending id order.",
        "java.util.stream.Collectors is fully qualified, matching the answer text, so no new import is needed.",
    ],
    "taskWordingClarification": [],
}

SPECS["162"] = {
    "stdoutModel": "three println lines after the replacement loop",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                '            Files.writeString(target, "version=1\\n", StandardCharsets.UTF_8);\n'
                '            Files.writeString(staging, "version=2\\nmode=offline\\n", StandardCharsets.UTF_8);\n'
                "            Files.move(staging, target, StandardCopyOption.ATOMIC_MOVE,\n"
                "                    StandardCopyOption.REPLACE_EXISTING);\n"
                '            System.out.println("stagingExists=" + Files.exists(staging));\n'
                '            System.out.println("lines=" + Files.readAllLines(target, StandardCharsets.UTF_8).size());\n'
                '            System.out.println("first=" + Files.readAllLines(target, StandardCharsets.UTF_8).get(0));\n'
                '            System.out.println("second=" + Files.readAllLines(target, StandardCharsets.UTF_8).get(1));\n'
            ),
            "new": (
                "            for (int v = 1; v <= 3; v++) {\n"
                '                Files.writeString(staging, "v" + v);\n'
                "                Files.move(staging, target, StandardCopyOption.ATOMIC_MOVE,\n"
                "                        StandardCopyOption.REPLACE_EXISTING);\n"
                "            }\n"
                '            System.out.println("stagingExists=" + Files.exists(staging));\n'
                '            System.out.println("lines=" + Files.readAllLines(target, StandardCharsets.UTF_8).size());\n'
                '            System.out.println("first=" + Files.readAllLines(target, StandardCharsets.UTF_8).get(0));\n'
                '            require(!Files.exists(staging), "exercise162 the staging file is gone after the final move");\n'
                '            require(Files.readString(target, StandardCharsets.UTF_8).equals("v3"), '
                '"exercise162 the third replacement is the content that remains");\n'
                '            require(Files.readAllLines(target, StandardCharsets.UTF_8).size() == 1, '
                '"exercise162 v3 is a single line");\n'
            ),
        },
    ],
    "assertions": [
        "Three successive staging writes are each published with one atomic move, so the target ends at v3.",
        "The staging file does not exist after the final move.",
        "v3 is a single line, which is why the legacy second-line read is removed.",
        "Cleanup still runs in the finally block.",
    ],
    "expectedStdout": "stagingExists=false\nlines=1\nfirst=v3\n",
    "decisions": [
        "The staging write, move and print block is replaced by the answer loop, followed by the final content prints.",
        "The legacy second= read is removed: v3 has one line, so readAllLines(...).get(1) would throw IndexOutOfBoundsException. That is a proven defect, not a style change.",
        "The answer writes staging with the two-argument writeString, which is documented to use UTF-8; the result equals the previous explicit charset behaviour.",
        "ATOMIC_MOVE availability is not guaranteed on every file system. No silent non-atomic fallback is added. If a platform throws AtomicMoveNotSupportedException the case would fail, and that platform behaviour stays UNRUN here.",
    ],
    "taskWordingClarification": [
        "The prompt asks for three replacements and a final content print but does not say what to do with the legacy second-line read. The case removes that read because it cannot succeed on the v3 content.",
    ],
}

SPECS["163"] = {
    "stdoutModel": "four legacy println lines plus one added bare mismatch println",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '            System.out.println("copyStill=" + Files.readString(copy));\n',
            "new": (
                '            System.out.println("copyStill=" + Files.readString(copy));\n'
                '            Files.writeString(source, "abXdef"); System.out.println(Files.mismatch(source, copy)); // 2\n'
                '            require(Files.mismatch(source, copy) == 2L, "exercise163 the first differing byte is index 2");\n'
                '            require(Files.readString(copy).equals("abcdef"), "exercise163 the copy keeps the pre-copy content");\n'
                '            require(Files.readString(source).equals("abXdef"), "exercise163 the source now holds abXdef");\n'
            ),
        },
    ],
    "assertions": [
        "Changing the third byte of the source, index 2, makes mismatch report 2.",
        "The copy still holds abcdef, so the copy is independent of the later source write.",
        "The source holds abXdef at the end.",
    ],
    "expectedStdout": (
        "identical=true\n"
        "sameTime=true\n"
        "sizeDiffers=true\n"
        "copyStill=abcdef\n"
        "2\n"
    ),
    "decisions": [
        "The plan says to insert the mutation after the copy and before the later source truncation, but the required assertions demand that the source end as abXdef. The legacy abc truncation would overwrite abXdef, so the mutation is inserted after that truncation instead and the four legacy lines stay unchanged.",
        "The answer statement is kept verbatim, including its trailing // 2 comment, and it prints the bare mismatch value rather than a labelled value.",
        "The copy is re-read after the mutation to show it still holds abcdef.",
    ],
    "taskWordingClarification": [
        "The plan position and the required assertions conflict: inserting before the truncation cannot leave the source as abXdef. The case follows the required assertions and records the deviation from the plan position.",
    ],
}

SPECS["164"] = {
    "stdoutModel": "one println for entries, one println per entry in a six-entry loop, one println for depth, two added printlns",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                '            try (Stream<Path> shallow = Files.walk(root, 1)) {\n'
                '                System.out.println("depth1=" + shallow.count());\n'
                "            }\n"
            ),
            "new": (
                '            try (Stream<Path> shallow = Files.walk(root, 1)) {\n'
                '                System.out.println("depth1=" + shallow.count());\n'
                "            }\n"
                "            try (Stream<Path> textWalk = Files.walk(root)) {\n"
                "                List<String> textNames = textWalk\n"
                "                        .filter(Files::isRegularFile)\n"
                '                        .filter(path -> path.toString().endsWith(".txt"))\n'
                "                        .map(path -> root.relativize(path).toString().replace('\\\\', '/'))\n"
                "                        .sorted()\n"
                "                        .collect(Collectors.toList());\n"
                '                System.out.println("textNames=" + textNames);\n'
                '                require(textNames.equals(List.of("a/b/deep.txt", "readme.txt")), '
                '"exercise164 only the two text files are listed");\n'
                "            }\n"
                "            try (Stream<Path> sizeWalk = Files.walk(root)) {\n"
                "                long totalBytes = sizeWalk\n"
                "                        .filter(Files::isRegularFile)\n"
                '                        .filter(path -> path.toString().endsWith(".txt"))\n'
                "                        .mapToLong(path -> {\n"
                "                            try {\n"
                "                                return Files.size(path);\n"
                "                            } catch (IOException error) {\n"
                "                                return 0;\n"
                "                            }\n"
                "                        })\n"
                "                        .sum();\n"
                '                System.out.println("textBytes=" + totalBytes);\n'
                '                require(totalBytes == 8L, "exercise164 the two text files hold eight bytes");\n'
                "            }\n"
            ),
        },
    ],
    "assertions": [
        "Only readme.txt and a/b/deep.txt end with .txt; the bin file is filtered out.",
        "The text files hold four plus four bytes, eight in total.",
        "Regular-file filtering keeps directories out of both the name list and the byte total.",
        "Each Files.walk stream is opened in its own try-with-resources block, because a stream is consumed once.",
    ],
    "expectedStdout": (
        "entries=6\n"
        " - a\n"
        " - a/b\n"
        " - a/b/deep.txt\n"
        " - c\n"
        " - c/data.bin\n"
        " - readme.txt\n"
        "depth1=4\n"
        "textNames=[a/b/deep.txt, readme.txt]\n"
        "textBytes=8\n"
    ),
    "decisions": [
        "The answer computes a sum without printing the requested names, so the authored case adds both a name list and the byte total, as the gap text requires.",
        "Two separate walk streams are used instead of one, because a stream is consumed once.",
        "Names are sorted as relativized strings, not as Path objects, so the order does not depend on the platform Path comparison.",
        "The size error policy is explicit and matches the answer: a Files.size failure contributes 0 bytes instead of throwing.",
    ],
    "taskWordingClarification": [
        "The answer returns only a byte sum, but the prompt also asks to output the matching files. The case prints the names as well and records that addition.",
    ],
}

SPECS["165"] = {
    "stdoutModel": "two legacy println lines, unchanged count",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "                public FileVisitResult preVisitDirectory(Path dir, BasicFileAttributes attrs) {\n"
                "                    if (!dir.equals(root)) {\n"
            ),
            "new": (
                "                public FileVisitResult preVisitDirectory(Path dir, BasicFileAttributes attrs) {\n"
                '                    if ("main".equals(String.valueOf(dir.getFileName()))) {\n'
                "                        return FileVisitResult.SKIP_SUBTREE;\n"
                "                    }\n"
                "                    if (!dir.equals(root)) {\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '            System.out.println("files=" + files);\n',
            "new": (
                '            System.out.println("files=" + files);\n'
                '            require(dirs.equals(List.of("src")), "exercise165 main is not listed because the skip happens before the add");\n'
                '            require(files.equals(List.of("build.gradle:10")), "exercise165 the skipped subtree contributes no file");\n'
                '            require(files.stream().noneMatch(entry -> entry.startsWith("src/main/App.java")), '
                '"exercise165 App.java is never visited");\n'
            ),
        },
    ],
    "assertions": [
        "The skip check runs before dirs.add, so the chosen insertion point excludes main itself from dirs.",
        "dirs is [src] and files is [build.gradle:10].",
        "App.java is never visited, so it contributes no file entry.",
    ],
    "expectedStdout": "dirs=[src]\nfiles=[build.gradle:10]\n",
    "decisions": [
        "The insertion point is chosen before the root check and before dirs.add. Therefore main is skipped without being recorded, and the gap note about before/after ordering is resolved explicitly.",
        "The answer text is kept verbatim, including String.valueOf on a non-null file name.",
    ],
    "taskWordingClarification": [
        "The prompt asks to observe how dirs changes but does not say whether main itself should be listed. The case fixes main as not listed and records that choice.",
    ],
}

SPECS["166"] = {
    "stdoutModel": "four legacy println lines plus one added firstLine println",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "import java.util.Comparator;\n",
            "new": "import java.util.Comparator;\nimport java.util.List;\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "    static void cleanup(Path root) {\n",
            "new": (
                "    static int firstDifferingLine(List<String> a, List<String> b) {\n"
                "        for (int i = 0; i < Math.min(a.size(), b.size()); i++) {\n"
                "            if (!a.get(i).equals(b.get(i))) {\n"
                "                return i + 1;\n"
                "            }\n"
                "        }\n"
                "        return a.size() == b.size() ? -1 : Math.min(a.size(), b.size()) + 1;\n"
                "    }\n"
                "\n"
                "    static void cleanup(Path root) {\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '            System.out.println("shorterCase=" + Files.mismatch(left, right));\n',
            "new": (
                '            System.out.println("shorterCase=" + Files.mismatch(left, right));\n'
                '            Files.writeString(left, "a\\nb\\nc\\n");\n'
                '            Files.writeString(right, "a\\nb\\nx\\n");\n'
                "            int firstLine = firstDifferingLine(Files.readAllLines(left), Files.readAllLines(right));\n"
                '            System.out.println("firstLine=" + firstLine);\n'
                '            require(firstLine == 3, "exercise166 the third line is the first difference");\n'
                '            require(firstDifferingLine(List.of(), List.of()) == -1, "exercise166 two empty line lists are equal");\n'
                '            require(firstDifferingLine(List.of(), List.of("x")) == 1, "exercise166 an empty left list reports line 1");\n'
                '            require(firstDifferingLine(List.of("a", "b"), List.of("a", "b", "c")) == 3, '
                '"exercise166 a longer right list reports the next line index");\n'
                '            require(firstDifferingLine(List.of("a", "x"), List.of("a", "y")) == 2, '
                '"exercise166 a difference on line 2 reports 2");\n'
                '            require(firstDifferingLine(List.of("a", "b"), List.of("a")) == 2, '
                '"exercise166 a longer left list reports the next line index");\n'
            ),
        },
    ],
    "assertions": [
        "A line-list helper returns the 1-based number of the first differing line.",
        "Equal lists return -1, and a difference on line 2 returns 2.",
        "When one list is a prefix of the other, the helper returns the next line index past the shared prefix.",
        "Two empty lists are equal, and an empty left list against one line reports line 1.",
        "The file-based demo reads both files with readAllLines and reports line 3.",
    ],
    "expectedStdout": (
        "equal=true\n"
        "sameLength=5\n"
        "prefixCase=11\n"
        "shorterCase=3\n"
        "firstLine=3\n"
    ),
    "decisions": [
        "The answer returns from inside an int helper, so a static helper firstDifferingLine is added and the answer body is placed in it verbatim.",
        "java.util.List is not imported in the primary source, so the List import is added; the gap text requires it.",
        "The file-based demo runs after the legacy mismatch cases, so the four legacy lines keep their order and values.",
        "Line numbers are 1-based, matching the answer's i + 1.",
    ],
    "taskWordingClarification": [],
}

