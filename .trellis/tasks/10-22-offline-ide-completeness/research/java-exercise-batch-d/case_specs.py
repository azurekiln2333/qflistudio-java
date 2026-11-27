"""Batch D case specifications (IDs 134-143).

Each spec is a set of `unique-exact-replacement` operations applied to the exact
primary source recorded in the frozen inventory. Nothing here compiles or runs
Java.

`stdoutModel` states how the expected stdout lines arise. A loop that prints once
per element contributes several lines from one `println` call, so the validator
checks `println count <= expected line count` rather than equality.
"""

ASSIGNED = ["134", "135", "136", "137", "138", "139", "140", "141", "142", "143"]

HELPER_ANCHOR = "public class Main {\n"

SPECS = {}

SPECS["134"] = {
    "stdoutModel": "one println inside a four-element loop, then one println for missing",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "        staff.sort(Comparator.comparing(Employee::team)\n"
                "            .thenComparing(Employee::score, Comparator.nullsLast(Comparator.<Integer>reverseOrder()))\n"
                "            .thenComparing(Employee::name));\n"
            ),
            "new": (
                "        staff.sort(Comparator.comparing(Employee::score, "
                "Comparator.nullsFirst(Comparator.<Integer>reverseOrder())));\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("missing=" + missing);\n',
            "new": (
                '        System.out.println("missing=" + missing);\n'
                '        require(staff.get(0).score() == null, "exercise134 a null score sorts first");\n'
                '        require(staff.get(1).score() == 90 && staff.get(2).score() == 90 && staff.get(3).score() == 75, "exercise134 scores descend 90,90,75 after the null");\n'
                '        require(staff.get(1).name().equals("Ann") && staff.get(2).name().equals("Cara"), "exercise134 equal scores keep insertion order through stable List.sort");\n'
                '        require(missing == 1, "exercise134 one employee has no score");\n'
            ),
        },
    ],
    "assertions": [
        "The null score sorts first, so the leading row is Dan with a null score.",
        "Scores then descend as 90, 90, 75.",
        "Equal scores keep insertion order (Ann before Cara) because List.sort is stable and the answer drops the tie comparators.",
        "One employee has no score.",
    ],
    "expectedStdout": (
        "apps Dan null\n"
        "core Ann 90\n"
        "apps Cara 90\n"
        "core Bob 75\n"
        "missing=1\n"
    ),
    "decisions": [
        "The complete three-line comparator chain is replaced by the answer line, as the plan requires.",
        "The answer keeps no team or name tie-breaker, so equal scores now rely on the documented stability of List.sort. The authored check asserts that order and records the dependency.",
        "Dan keeps team apps and a null score, so the printed row is apps Dan null.",
    ],
    "taskWordingClarification": [],
}

SPECS["135"] = {
    "stdoutModel": "four legacy println lines plus one added distinct-count println",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "        Map<String, Long> counts = orders.stream()\n",
            "new": (
                "        Map<String, Integer> distinct = orders.stream()\n"
                "            .collect(Collectors.groupingBy(Order::customer, Collectors.mapping(Order::product, "
                "Collectors.collectingAndThen(Collectors.toSet(), java.util.Set::size))));\n"
                '        System.out.println("distinct=" + new TreeMap<>(distinct));\n'
                "        Map<String, Long> counts = orders.stream()\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("annPens=" + byProduct.get("ann").get("pen"));\n',
            "new": (
                '        System.out.println("annPens=" + byProduct.get("ann").get("pen"));\n'
                '        require(distinct.get("ann") == 2, "exercise135 ann has two distinct products despite two pen orders");\n'
                '        require(distinct.get("bob") == 2, "exercise135 bob has two distinct products");\n'
                '        require(distinct.size() == 2, "exercise135 both customers are present");\n'
            ),
        },
    ],
    "assertions": [
        "ann has two distinct products even though ann placed two pen orders, so duplicates do not increment the count.",
        "bob has two distinct products.",
        "Both customers are present in the result map.",
    ],
    "expectedStdout": (
        "totals={ann=12, bob=3}\n"
        "byProduct={ann={book=5, pen=7}, bob={book=2, pen=1}}\n"
        "distinct={ann=2, bob=2}\n"
        "counts={ann=3, bob=2}\n"
        "annPens=7\n"
    ),
    "decisions": [
        "The answer has no map supplier, so the result is captured in a new Map<String, Integer> variable rather than forced into the legacy Map<String, Long>.",
        "The legacy counts pipeline stays, so the existing three-result demonstration is unchanged.",
        "The new result is printed through a TreeMap wrapper to make the order deterministic.",
        "java.util.Set::size is written fully qualified because java.util.Set is not imported in the primary source.",
    ],
    "taskWordingClarification": [
        "The prompt asks for distinct product kinds per customer. The answer's declared type is not stated; the authored case fixes it as Map<String, Integer> and records that choice.",
    ],
}

SPECS["136"] = {
    "stdoutModel": "six legacy println lines, unchanged count",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "        Map<Boolean, Long> counts = scores.stream()\n"
                "            .collect(Collectors.partitioningBy(score -> score >= 60, Collectors.counting()));\n"
            ),
            "new": (
                "        Map<Boolean, Long> counts = scores.stream()\n"
                "            .collect(Collectors.partitioningBy(score -> score >= 75, Collectors.counting()));\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("keys=" + split.keySet());\n',
            "new": (
                '        System.out.println("keys=" + new java.util.TreeSet<>(split.keySet()));\n'
                '        require(counts.get(true) == 3, "exercise136 three scores reach the 75 line");\n'
                '        require(counts.get(false) == 3, "exercise136 three scores fall below the 75 line");\n'
                '        require(counts.get(true) + counts.get(false) == scores.size(), "exercise136 every score is partitioned exactly once");\n'
                '        require(List.of(75, 74).stream().collect(Collectors.partitioningBy(score -> score >= 75)).get(true).equals(List.of(75)), "exercise136 the 75 threshold is inclusive");\n'
                '        require(split.get(true).equals(List.of(88, 95, 61, 77)), "exercise136 the legacy split view keeps its own 60 threshold");\n'
                '        require(split.keySet().size() == 2, "exercise136 partitioning keeps both boolean keys");\n'
            ),
        },
    ],
    "assertions": [
        "Three scores reach the inclusive 75 line: 88, 95 and 77.",
        "Three scores fall below it: 42, 61 and 30.",
        "The two counts add up to the six inputs, so every score is partitioned once.",
        "The legacy split view still uses 60, so its true list stays [88, 95, 61, 77]; the change is deliberately limited to the counts pipeline.",
        "Both boolean keys are present.",
        "The printed key view is wrapped in TreeSet, so the order is false then true.",
    ],
    "expectedStdout": (
        "pass=[88, 95, 61, 77]\n"
        "fail=[42, 30]\n"
        "counts={false=3, true=3}\n"
        "avgPass=80.25\n"
        "avgFail=36.0\n"
        "keys=[false, true]\n"
    ),
    "decisions": [
        "Only the counts pipeline changes threshold, because the prompt asks to recount people; the split and averages views keep 60 and that is asserted.",
        "The 75 threshold is inclusive, matching score >= 75 in the answer.",
        "The printed key line is a deliberate fixture adaptation: the legacy line printed split.keySet() directly, whose order follows the JDK Collectors.Partition entry set (true first, then false). The authored case wraps it in new java.util.TreeSet<>(...) so the order is deterministic at false then true, and records the adaptation. The answer fragment is untouched.",
    ],
    "taskWordingClarification": [
        "The prompt does not say whether the pass list and the averages should also move to 75. The authored case limits the change to the counts pipeline and asserts the untouched 60 views.",
        "The keys print line is a fixture adaptation for deterministic output, not a task answer. It changes no partitioning predicate and no result value.",
    ],
}

SPECS["137"] = {
    "stdoutModel": "four legacy println lines, unchanged count",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "        Map<String, Integer> merged = items.stream()\n"
                "            .collect(Collectors.toMap(Item::sku, Item::qty, Integer::sum, TreeMap::new));\n"
            ),
            "new": (
                "        Map<String, Integer> merged = items.stream()\n"
                "            .collect(Collectors.toMap(Item::sku, Item::qty, Integer::max, TreeMap::new));\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("unique=" + unique);\n',
            "new": (
                '        System.out.println("unique=" + unique);\n'
                '        require(merged.get("a") == 3, "exercise137 the duplicate a keeps the larger quantity 3");\n'
                '        require(merged.get("a") != 5, "exercise137 the sum rule would give 5 and must be rejected");\n'
                '        require(merged.get("b") == 1, "exercise137 the single b quantity is unchanged");\n'
                '        Map<String, Integer> negatives = List.of(new Item("n", -2), new Item("n", -7)).stream()\n'
                "            .collect(Collectors.toMap(Item::sku, Item::qty, Integer::max, TreeMap::new));\n"
                '        require(negatives.get("n") == -2, "exercise137 max keeps -2 over -7 for negative quantities");\n'
            ),
        },
    ],
    "assertions": [
        "The duplicate sku a merges to 3, the larger of 2 and 3.",
        "The sum rule would give 5, so the check explicitly rejects 5.",
        "The unique sku b stays 1.",
        "Negative quantities merge by value, so -2 beats -7 and the result is not zero-clamped.",
    ],
    "expectedStdout": (
        "merged={a=3, b=1}\n"
        "joined={a=q2+q3, b=q1}\n"
        "duplicateRejected=true\n"
        "unique={x=5}\n"
    ),
    "decisions": [
        "The answer omits the map supplier. The authored case keeps TreeMap::new so the printed order stays deterministic, which the gap text explicitly allows.",
        "The joined-string merge and the duplicate-rejection demonstration are unchanged.",
    ],
    "taskWordingClarification": [],
}

SPECS["138"] = {
    "stdoutModel": "three legacy println lines plus one added count:max println",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("average=" + average);\n',
            "new": (
                '        System.out.println("average=" + average);\n'
                "        String countAndMax = values.stream()\n"
                "            .collect(Collectors.teeing(Collectors.counting(), "
                "Collectors.maxBy(Integer::compareTo), (count, max) -> count + \":\" + max.orElse(0)));\n"
                '        System.out.println("countAndMax=" + countAndMax);\n'
                '        require(countAndMax.equals("6:42"), "exercise138 six values give count 6 and max 42");\n'
                '        require(List.<Integer>of().stream().collect(Collectors.teeing(Collectors.counting(), '
                'Collectors.maxBy(Integer::compareTo), (count, max) -> count + ":" + max.orElse(0))).equals("0:0"), '
                '"exercise138 an empty stream gives 0:0");\n'
                '        require(List.of(-5, -9).stream().collect(Collectors.teeing(Collectors.counting(), '
                'Collectors.maxBy(Integer::compareTo), (count, max) -> count + ":" + max.orElse(0))).equals("2:-9"), '
                '"exercise138 all-negative values keep -9 and do not become 0");\n'
            ),
        },
    ],
    "assertions": [
        "The six values give count 6 and max 42.",
        "An empty stream gives 0:0 through max.orElse(0).",
        "All-negative values give 2:-9, so the maximum is not clamped to zero.",
    ],
    "expectedStdout": (
        "count=6 sum=108\n"
        "range=4..42\n"
        "average=18.0\n"
        "countAndMax=6:42\n"
    ),
    "decisions": [
        "The answer returns a String, so the result is captured in a new String variable; it is never assigned to the existing Stats record.",
        "The existing Stats, range and average teeing demonstrations are unchanged.",
    ],
    "taskWordingClarification": [],
}

SPECS["139"] = {
    "stdoutModel": "seven legacy println lines plus one added total println",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("evens=" + IntStream.rangeClosed(1, 6).filter(value -> value % 2 == 0).count());\n',
            "new": (
                '        System.out.println("evens=" + IntStream.rangeClosed(1, 6).filter(value -> value % 2 == 0).count());\n'
                "        int total = IntStream.rangeClosed(1, 100).filter(v -> v % 3 == 0).sum();\n"
                '        System.out.println("total=" + total);\n'
                '        require(total == 1683, "exercise139 multiples of three from 1 to 100 sum to 1683");\n'
                '        require(IntStream.rangeClosed(1, 99).filter(v -> v % 3 == 0).sum() == total, '
                '"exercise139 ending the range at 99 does not change the sum because 100 is not a multiple of three");\n'
                '        require(IntStream.rangeClosed(1, 100).filter(v -> v % 3 == 0).max().orElse(-1) == 99, '
                '"exercise139 the largest kept multiple is 99");\n'
                '        require(IntStream.rangeClosed(1, 100).filter(v -> v % 3 == 0).count() == 33, '
                '"exercise139 thirty-three multiples are kept");\n'
            ),
        },
    ],
    "assertions": [
        "rangeClosed(1, 100) is inclusive, and the multiples of three sum to 1683.",
        "Ending the range at 99 leaves the sum unchanged, so the 100 endpoint adds nothing: 100 is not a multiple of three.",
        "The largest kept multiple is 99 and exactly 33 multiples are kept.",
    ],
    "expectedStdout": (
        "sum=15\n"
        "range=[0, 1, 2]\n"
        "count=6 min=4 max=42\n"
        "sumAll=108\n"
        "average=18.0\n"
        "squares=[1, 4, 9, 16]\n"
        "evens=3\n"
        "total=1683\n"
    ),
    "decisions": [
        "The answer declares a local int total; it is added at the end of main, after the seven legacy demonstrations.",
        "The 100 endpoint is excluded by the predicate, not by the range bound; both readings are checked.",
    ],
    "taskWordingClarification": [],
}

SPECS["140"] = {
    "stdoutModel": "four legacy println lines plus one added tens println",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("constant=" + constant);\n',
            "new": (
                '        System.out.println("constant=" + constant);\n'
                "        List<Integer> tens = Stream.iterate(10, v -> v + 10).limit(5).collect(Collectors.toList());\n"
                '        System.out.println("tens=" + tens);\n'
                '        require(tens.equals(List.of(10, 20, 30, 40, 50)), '
                '"exercise140 the first five multiples of ten are 10,20,30,40,50");\n'
                '        require(tens.size() == 5, "exercise140 limit(5) keeps exactly five elements");\n'
                '        require(Stream.iterate(10, v -> v + 10).limit(6).collect(Collectors.toList()).get(5) == 60, '
                '"exercise140 a sixth element would appear without limit(5)");\n'
            ),
        },
    ],
    "assertions": [
        "The generated stream is exactly 10, 20, 30, 40, 50.",
        "limit(5) keeps exactly five elements, and a limit(6) run would add 60, so the bit after the fifth element is cut off.",
    ],
    "expectedStdout": (
        "fibonacci=[0, 1, 1, 2, 3, 5, 8, 13]\n"
        "powers=[1, 2, 4, 8, 16, 32]\n"
        "bounded=[1, 3, 9]\n"
        "constant=[7, 7, 7, 7]\n"
        "tens=[10, 20, 30, 40, 50]\n"
    ),
    "decisions": [
        "The answer collection is captured in a new List<Integer> named tens, so no legacy variable is retyped.",
        "Stream and Collectors are already imported, as the gap text notes; the infinite iterate is terminated with limit.",
    ],
    "taskWordingClarification": [],
}

SPECS["141"] = {
    "stdoutModel": "four legacy println lines plus one added negativePrefix println",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("body=" + lines.stream().dropWhile(line -> line.equals("header")).takeWhile(line -> !line.equals("footer")).collect(Collectors.toList()));\n',
            "new": (
                '        System.out.println("body=" + lines.stream().dropWhile(line -> line.equals("header")).takeWhile(line -> !line.equals("footer")).collect(Collectors.toList()));\n'
                "        List<Integer> numbers = List.of(-3, -1, 2, -5);\n"
                "        List<Integer> negativePrefix = numbers.stream().takeWhile(value -> value < 0).collect(Collectors.toList());\n"
                '        System.out.println("negativePrefix=" + negativePrefix);\n'
                '        require(negativePrefix.equals(List.of(-3, -1)), "exercise141 takeWhile keeps only the leading negative run");\n'
                '        require(numbers.stream().filter(value -> value < 0).collect(Collectors.toList()).equals(List.of(-3, -1, -5)), '
                '"exercise141 filter would wrongly retain -5");\n'
            ),
        },
    ],
    "assertions": [
        "numbers is supplied as -3, -1, 2, -5, which the existing positive fixture cannot test.",
        "takeWhile stops at the first non-negative, so only -3 and -1 are kept.",
        "A filter with the same predicate would retain -5, which shows the difference between takeWhile and filter.",
    ],
    "expectedStdout": (
        "takeWhile=[2, 4, 6]\n"
        "dropWhile=[7, 8, 10]\n"
        "filter=[2, 4, 6, 8, 10]\n"
        "body=[data1, data2]\n"
        "negativePrefix=[-3, -1]\n"
    ),
    "decisions": [
        "A numbers fixture is supplied because numbers is absent from the primary source.",
        "The negative prefix is captured in a new variable so the legacy values list is untouched.",
    ],
    "taskWordingClarification": [],
}

SPECS["142"] = {
    "stdoutModel": "four legacy println lines plus two added println lines",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("shortCircuit=" + shortCircuit);\n',
            "new": (
                '        System.out.println("shortCircuit=" + shortCircuit);\n'
                "        List<String> fresh = new ArrayList<>();\n"
                "        boolean hit = lazy.stream().peek(value -> fresh.add(\"p\" + value)).anyMatch(value -> value == 2);\n"
                '        System.out.println("hit=" + hit);\n'
                '        System.out.println("fresh=" + fresh);\n'
                '        require(hit, "exercise142 anyMatch finds 2");\n'
                '        require(fresh.equals(List.of("p1", "p2")), "exercise142 short-circuit visits only 1 and 2, not 3 and 4");\n'
                '        require(fresh.size() == 2, "exercise142 the peek side effect ran exactly twice");\n'
            ),
        },
    ],
    "assertions": [
        "anyMatch returns true for the value 2.",
        "The observed peek side effects are exactly p1 and p2; 3 and 4 are never visited.",
        "A fresh log is used because the legacy log is already populated by the earlier pipeline, as the gap text requires.",
    ],
    "expectedStdout": (
        "beforeTerminal=[]\n"
        "afterTerminal=[peek1, peek2, peek3, peek4]\n"
        "result=[10, 20, 30, 40]\n"
        "shortCircuit=[p1, p2]\n"
        "hit=true\n"
        "fresh=[p1, p2]\n"
    ),
    "decisions": [
        "The answer writes into log, but log already holds the earlier pipeline traces. The authored case uses a fresh list instead and records the guard-required deviation, keeping the legacy log output unchanged.",
        "The peek is observed through anyMatch, which short-circuits as soon as the match is found.",
    ],
    "taskWordingClarification": [
        "The answer names log as the side-effect sink although log is already populated at that point. The authored case uses a fresh list so the observation stays clean.",
    ],
}

SPECS["143"] = {
    "stdoutModel": "eight legacy println lines plus one added safe println",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("anyGreaterThan10=" + values.stream().anyMatch(value -> value > 10));\n',
            "new": (
                '        System.out.println("anyGreaterThan10=" + values.stream().anyMatch(value -> value > 10));\n'
                "        boolean safe = values.stream().noneMatch(value -> value < 0);\n"
                '        System.out.println("safe=" + safe);\n'
                '        require(safe, "exercise143 the fixture has no negative value");\n'
                '        require(!List.of(3, -1).stream().noneMatch(value -> value < 0), "exercise143 one negative value makes noneMatch false");\n'
                '        require(List.<Integer>of().stream().noneMatch(value -> value < 0), "exercise143 an empty stream is vacuously safe");\n'
            ),
        },
    ],
    "assertions": [
        "noneMatch is true for the non-negative fixture.",
        "A list containing one negative value makes noneMatch false.",
        "An empty list is vacuously safe, so noneMatch is true.",
    ],
    "expectedStdout": (
        "anyEven=true\n"
        "allEven=false\n"
        "noneNegative=true\n"
        "allPositive=true\n"
        "emptyAny=false\n"
        "emptyAll=true\n"
        "emptyNone=true\n"
        "anyGreaterThan10=true\n"
        "safe=true\n"
    ),
    "decisions": [
        "safe is added at the end of main, after the eight legacy demonstrations. The plan requires the calculation, not a position.",
        "The empty-list case uses an explicit Integer type argument so the stream type is unambiguous.",
    ],
    "taskWordingClarification": [],
}

