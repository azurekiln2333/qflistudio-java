"""Negative controls for validate_batch_i.

Mutates a deep copy of the real batch context and proves the validator rejects
each defect. Pure Python: no Java, Dart, SDK, WSL, build or device command.
"""

from __future__ import annotations

import copy

import validate_batch_i as validator


def mutate(ctx, fn):
    clone = copy.deepcopy(ctx)
    fn(clone)
    return clone


def case_of(ctx, topic):
    for case in ctx["manifest"]["cases"]:
        if case["topicId"] == topic:
            return case
    raise AssertionError("missing case %r" % topic)


def repair_of(ctx, topic):
    for repair in ctx["manifest"]["candidateTaskRepairs"]:
        if repair["topicId"].endswith(str(topic)):
            return repair
    raise AssertionError("missing repair %r" % topic)


def run_one(label, mutate_fn, needle, total):
    ctx = mutate(BASE, mutate_fn)
    failures = validator.run_checks(ctx)
    total[0] += 1
    if not failures:
        raise AssertionError("control %s was not rejected" % label)
    if not any(needle in message for message in failures):
        raise AssertionError("control %s rejected for the wrong reason: %r" % (label, failures))
    print("  rejected %-42s -> %s" % (label, next(m for m in failures if needle in m)))


def main() -> int:
    failures = validator.run_checks(BASE)
    if failures:
        raise AssertionError("baseline context failed: %r" % failures)
    print("baseline context accepted with 0 problems")

    total = [0]
    checks = [
        ("status flipped", lambda c: c["manifest"].__setitem__("status", "RUNNING"),
         "status is not SOURCE_READY_UNRUN"),
        ("compile gate claimed", lambda c: c["manifest"]["execution"].__setitem__("compile", "PASS"),
         "gate compile is not UNRUN"),
        ("ohos gate claimed", lambda c: c["manifest"]["execution"].__setitem__("ohos", "PASS"),
         "gate ohos is not UNRUN"),
        ("runtime gate claimed", lambda c: c["manifest"]["execution"].__setitem__("runtime", "PASS"),
         "gate runtime is not UNRUN"),
        ("java allocation claimed", lambda c: c["manifest"].__setitem__("javaAllocation", {}),
         "javaAllocation must stay null"),
        ("javac args drifted", lambda c: c["manifest"].__setitem__("javacArgs", []),
         "javacArgs drifted"),
        ("case count inflated", lambda c: c["manifest"].__setitem__("caseCount", 11),
         "caseCount is not"),
        ("topic list drifted", lambda c: c["manifest"]["topicIds"].pop(),
         "topicIds drifted"),
        ("case dropped", lambda c: c["manifest"]["cases"].pop(),
         "manifest case list length is not"),
        ("duplicate topic", lambda c: c["manifest"]["cases"].append(
            copy.deepcopy(c["manifest"]["cases"][0])), "duplicate case topic"),
        ("source byte changed", lambda c: case_of(c, 203).__setitem__(
            "source", case_of(c, 203)["source"] + "\n"), "assembly replay"),
        ("case file changed", lambda c: c["files"].__setitem__(
            "java-exercise-205", c["files"]["java-exercise-205"] + " "),
         "case file is not the recorded source"),
        ("source hash forged", lambda c: case_of(c, 206).__setitem__("sourceSha256", "0" * 64),
         "sourceSha256 does not match"),
        ("expected stdout changed", lambda c: case_of(c, 208).__setitem__(
            "expectedStdout", case_of(c, 208)["expectedStdout"] + "x\n"),
         "expectedStdoutSha256 drifted"),
        ("expected stdout unterminated", lambda c: case_of(c, 209).__setitem__(
            "expectedStdout", "no newline"), "non-empty and newline terminated"),
        ("runtime allowed claimed", lambda c: case_of(c, 210).__setitem__(
            "runtimeExecutionAllowed", True), "runtimeExecutionAllowed must be false"),
        ("validity proved claimed", lambda c: case_of(c, 212).__setitem__(
            "javaValidityProved", True), "javaValidityProved must be false"),
        ("execution status flipped", lambda c: case_of(c, 219).__setitem__(
            "executionStatus", "PASS"), "executionStatus is not UNRUN"),
        ("actual stdout recorded", lambda c: case_of(c, 227).__setitem__("actualStdout", "x"),
         "actualStdout must stay null"),
        ("assertions dropped", lambda c: case_of(c, 232).__setitem__("assertions", []),
         "needs at least two assertions"),
        ("assertion removed from source", lambda c: c["files"].__setitem__(
            "java-exercise-240",
            c["files"]["java-exercise-240"].replace(
                'require(emptyGreeter240.greet("ann").equals("hello ann"), "exercise240 normal name retained");\n',
                "")), "assertion missing from the case file"),
        ("adaptation removed", lambda c: case_of(c, 267).__setitem__("adaptation", ""),
         "adaptation is not present"),
        ("required assertions removed", lambda c: case_of(c, 203).__setitem__(
            "requiredAssertions", None), "requiredAssertions must be recorded"),
        ("anchor key removed", lambda c: case_of(c, 205).__setitem__("anchorKey", None),
         "anchorKey must be recorded"),
        ("primary hash forged", lambda c: case_of(c, 206).__setitem__(
            "originalPrimarySourceSha256", "0" * 64), "originalPrimarySourceSha256 drifted"),
        ("field hash forged", lambda c: case_of(c, 208).__setitem__(
            "originalFieldSha256", {"prompt": "0" * 64}), "originalFieldSha256 drifted"),
        ("escape placeholder left", lambda c: case_of(c, 210).__setitem__(
            "source", case_of(c, 210)["source"] + "\n// ~"), "escape placeholder"),
        ("brace imbalance", lambda c: case_of(c, 212).__setitem__(
            "source", case_of(c, 212)["source"] + "\n{"), "brace count is unbalanced"),
        ("second class Main", lambda c: case_of(c, 219).__setitem__(
            "source", case_of(c, 219)["source"] + "\nclass Main {"), "exactly one class Main"),
        ("require helper removed", lambda c: case_of(c, 227).__setitem__(
            "source", case_of(c, 227)["source"].replace("static void require(", "static void helper(")),
         "exactly one require helper"),
        ("System.exit injected", lambda c: case_of(c, 232).__setitem__(
            "source", case_of(c, 232)["source"] + "\n// System.exit"),
         "must not call System.exit"),
        ("205 dot escape broken", lambda c: c["files"].__setitem__(
            "java-exercise-205", c["files"]["java-exercise-205"].replace('split("\\\\.")', 'split(".")')),
         "escape the dot in split"),
        ("206 dotall dropped", lambda c: c["files"].__setitem__(
            "java-exercise-206", c["files"]["java-exercise-206"].replace(
                "MULTILINE | Pattern.DOTALL", "MULTILINE")), "combine MULTILINE with DOTALL"),
        ("core guard forged", lambda c: case_of(c, 240)["coreGuards"][0].__setitem__(
            "fileSha256", "0" * 64), "core file"),
        ("inventory hash forged", lambda c: c["manifest"].__setitem__(
            "baseInventorySha256", "0" * 64), "does not match _sources.json"),
        ("combined digest forged", lambda c: c.__setitem__("digest", "0" * 64),
         "combined manifest and case digest drifted"),
        ("209 day count regressed to 1461", lambda c: case_of(c, 209).__setitem__(
            "expectedStdout", case_of(c, 209)["expectedStdout"].replace("totalDays=1462", "totalDays=1461")),
         "must not contain 'totalDays=1461'"),
        ("203 lowercase pattern reintroduced", lambda c: case_of(c, 203).__setitem__("source",
            case_of(c, 203)["source"].replace('p203.matcher("7 usd")',
                'Pattern.compile("\\\\d+(?=\\\\s[a-z]{3})").matcher(text)')), "[a-z]{3}"),
        ("267 unsafe int cursor reintroduced", lambda c: case_of(c, 267).__setitem__(
            "source", case_of(c, 267)["source"].replace(
                "private long cursor = (long) end - 1L", "private int current = end - 1;")),
         "private int current = end - 1;"),
        ("232 empty-list observation dropped", lambda c: case_of(c, 232).__setitem__(
            "expectedStdout", "maxLength=bbb\nexercise232=OK\n"), "must contain 'emptyThrows=true'"),
        ("repair oldField forged", lambda c: repair_of(c, 206).__setitem__("oldField", "x"),
         "oldField drifted"),
        ("repair corrected hash forged", lambda c: repair_of(c, 232).__setitem__(
            "correctedFieldSha256", "0" * 64), "correctedFieldSha256 drifted"),
        ("repair fragment not unique", lambda c: repair_of(c, 206).__setitem__("from", " "),
         "fragment is not unique"),
        ("repair keeps forbidden token", lambda c: repair_of(c, 206).__setitem__(
            "to", "\u4e24\u884c\u6587\u672c\u4e0e\u4e09\u884c\u6587\u672c"), "kept forbidden token"),
        ("repair reason removed", lambda c: repair_of(c, 267).__setitem__("reason", ""),
         "has no reason"),
        ("repair dropped", lambda c: c["manifest"]["candidateTaskRepairs"].pop(),
         "repair topics are not"),
        ("repairs digest forged", lambda c: c["manifest"].__setitem__("repairsSha256", "0" * 64),
         "repairsSha256 does not match"),
    ]

    for label, fn, needle in checks:
        run_one(label, fn, needle, total)

    print("total %d negative controls, 0 failed; ALL CONTROL TESTS PASSED" % total[0])
    print("no Java, no Dart, no SDK, no WSL, no build, no device")
    return 0


BASE = validator.load_context()

if __name__ == "__main__":
    raise SystemExit(main())