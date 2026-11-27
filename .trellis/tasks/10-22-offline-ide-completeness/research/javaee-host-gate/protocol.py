"""Source-only JavaEE gate contracts; importing this module starts no process."""
from __future__ import annotations

import importlib.util
import datetime
import json
import math
import os
import pathlib
import sys
import time
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
RESEARCH = HERE.parent
PINNED = {
    "java_windows_job.py": "9648d98dc7fba26a0cdeaa3427491038e1d4b312fed4ea8a0f699c3692218359",
    "run_java_host_window.py": "08b718a3adf915b9d766f3f03996dcc52c82fd89c7cd7ce771165e3b1aaddfa9",
    "java-host-publication-v2/run_integration.py": "2e3ac59adbfb79c17a757f3baa4ea9e389aba7da59fe7e9ec27f4f7fe865402d",
    "java-host-publication-v3/dependency_inventory.py": "54307936ce38888c5cb1b2d238f12691a6b7181c325d8a485b14e0d9ca1f074b",
}
BUDGET = {"total": 180, "payload": 145, "payloadCutoff": 157,
          "workerCleanupCutoff": 163, "workerRehashStartCutoff": 164,
          "workerHard": 169, "outer": 172,
          "rootRelay": 8, "ack": 4, "publisher": 4}
SUITE = "javaee-current"
ROLES = ("config", "bundle", "launcher", "ui", "template", "tools", "http")
HTTP_TEST = "test/java_web_http_test.dart"
TEST_ENVIRONMENT = {"QFLI_JAVAEE_HTTP_TESTS": "1"}
MEMORY_MAX_AGE_SECONDS = 2


def digest(path):
    import hashlib
    value = hashlib.sha256()
    with pathlib.Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def check_pinned():
    changed = [name for name, expected in PINNED.items() if digest(RESEARCH / name) != expected]
    if changed:
        raise ValueError("RETIRE: pinned read-only dependency changed: " + ", ".join(changed))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_pinned()
base = load("javaee_readonly_v2", RESEARCH / "java-host-publication-v2/run_integration.py")
inventory = load("javaee_readonly_inventory", RESEARCH / "java-host-publication-v3/dependency_inventory.py")
REPO, CORE, SDK = base.worker.REPO, base.worker.CORE, base.worker.SDK


def finite(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def sha_identity(value):
    return isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def validate_budget(value):
    if (not isinstance(value, dict) or set(value) != set(BUDGET)
            or any(not finite(number) or number == 0 for number in value.values())
            or value != BUDGET):
        raise ValueError("Only reviewed payload145/hard169/outer172/relay8/total180 is supported")
    return dict(value)


def exact_source_path(repo, name):
    """Reject file/parent reparse aliases and hard links before formatter writes."""
    declared = pathlib.Path(repo).resolve(strict=True) / name
    resolved = declared.resolve(strict=True)
    if os.path.normcase(str(declared)) != os.path.normcase(str(resolved)) or not declared.is_file():
        raise ValueError("Declared source has a physical path alias: " + name)
    current = declared
    while current != pathlib.Path(repo).resolve(strict=True):
        stat = current.lstat()
        if current.is_symlink() or getattr(stat, "st_file_attributes", 0) & 0x400:
            raise ValueError("Declared source has a reparse alias: " + name)
        current = current.parent
    if declared.stat().st_nlink != 1:
        raise ValueError("Declared source has a hard-link alias: " + name)
    return declared


def validate_selection(value, repo=REPO, *, require_files=True):
    if (not isinstance(value, dict) or set(value) != {"schemaVersion", "httpTestsUseProductRunner", "tests", "formatPaths"}
            or type(value.get("schemaVersion")) is not int or value["schemaVersion"] != 1
            or value.get("httpTestsUseProductRunner") is not True):
        raise ValueError("Explicit reviewed product-runner HTTP test selection is required")
    tests = value["tests"]
    if (not isinstance(tests, dict) or not set(ROLES).issubset(tests)
            or set(tests) - set((*ROLES, "additional"))):
        raise ValueError("Exact required test roles plus optional additional role are required")
    if tests["http"] != [HTTP_TEST]:
        raise ValueError("HTTP role must select the root-owned real product-runner test: " + HTTP_TEST)
    identities = {}
    repo = pathlib.Path(repo).resolve()
    for role, names in tests.items():
        if not isinstance(names, list) or (role != "additional" and not names):
            raise ValueError("Every required role needs named tests: " + role)
        for name in names:
            if (not isinstance(name, str) or "\\" in name or not name.startswith("test/")
                    or not name.endswith("_test.dart") or ":" in name or "\x00" in name
                    or any(part in ("", ".", "..") for part in name.split("/"))):
                raise ValueError("Only explicit contained test/*_test.dart files are allowed")
            identity = name.casefold()
            if identity in identities and identities[identity] != name:
                raise ValueError("Ambiguous case-alias test selection")
            identities[identity] = name
            if require_files:
                path = (repo / name).resolve(strict=True)
                if not path.is_relative_to(repo / "test") or not path.is_file():
                    raise ValueError("Selected test escapes the owned test tree")
    formats = value["formatPaths"]
    if not isinstance(formats, list) or len(formats) > 48:
        raise ValueError("At most48 explicitly declared formatter paths are allowed")
    exact_products = {"lib/java_runner.dart", "lib/spring_boot_bundle.dart", "lib/java_tools_page.dart"}
    chosen_tests = {name for names in tests.values() for name in names}
    for name in formats:
        if (not isinstance(name, str) or "\\" in name or ":" in name or "\x00" in name
                or any(char in name for char in "*?[]") or not name.endswith(".dart")
                or "debugger" in name.casefold() or "diagnostic" in name.casefold() or name.casefold() == "lib/main.dart"
                or any(part in ("", ".", "..") for part in name.split("/"))
                or not (name in exact_products or name in chosen_tests
                        or name.startswith(("lib/java_web_", "lib/javaee_", "tools/java_web_", "tools/javaee_")))):
            raise ValueError("Formatter path is outside the declared JavaEE ownership boundary")
        if require_files:
            exact_source_path(repo, name)
        if name.casefold() in identities and identities[name.casefold()] != name:
            raise ValueError("Ambiguous case-alias formatter path")
        identities[name.casefold()] = name
    return {"schemaVersion": 1, "httpTestsUseProductRunner": True,
            "formatPaths": sorted(set(formats)),
            "tests": {role: sorted(set(tests.get(role, []))) for role in (*ROLES, "additional")}}


def selected_files(selection):
    return sorted({name for names in selection["tests"].values() for name in names})


def frozen_inputs(selection_path):
    check_pinned()
    selection_path = pathlib.Path(selection_path).resolve(strict=True)
    selection = validate_selection(json.loads(selection_path.read_text(encoding="utf-8-sig")))
    result = inventory.full_dependency_inputs(
        REPO, REPO / ".dart_tool/package_config.json", external_fonts=[
            ("MaterialIcons", SDK / "bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf"),
            ("NotoSansSC", pathlib.Path("C:/Windows/Fonts/NotoSansSC-VF.ttf")),
        ])
    package_config = REPO / ".dart_tool/package_config.json"
    packages = json.loads(package_config.read_text(encoding="utf-8-sig"))["packages"]
    app = [package for package in packages if package["name"] == "qfli_java"]
    if len(app) != 1 or inventory.resolve_local(package_config, app[0]["rootUri"]) != REPO.resolve():
        raise ValueError("Resolved qfli_java package must be the owned repository")
    library = inventory.resolve_local(package_config, urllib.parse.urljoin(
        REPO.resolve().as_uri().rstrip("/") + "/", app[0].get("packageUri", "lib/")))
    if library != (REPO / "lib").resolve():
        raise ValueError("Resolved qfli_java library must match the formatted source tree")

    def add(path, key):
        result[key] = digest(path)

    for project, root in (("java", REPO), ("core", CORE)):
        directories = ("lib", "test", "tools") if project == "java" else ("lib", "tool")
        for directory in directories:
            tree = root / directory
            physical = tree.resolve(strict=True)
            for path in sorted(tree.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                    if not path.resolve(strict=True).is_relative_to(physical):
                        raise ValueError("Source input escapes its owned tree")
                    add(path, f"source/{project}/{path.relative_to(root).as_posix()}")
        for name in ("pubspec.yaml", "pubspec.lock", "pubspec_overrides.yaml", "analysis_options.yaml",
                     "dart_test.yaml", ".dart_tool/package_config.json"):
            path = root / name
            result[f"config/{project}/{name}/@presence"] = inventory.metadata_digest(path.is_file())
            if path.is_file():
                add(path, f"config/{project}/{name}")
    for name in ("tools/spring_boot.lock.json", "tools/javaee8.lock.json", "assets/javaee8/manifest.json"):
        if not (REPO / name).is_file():
            raise ValueError("Required environment input missing: " + name)
        add(REPO / name, "required/" + name)
    for name in PINNED:
        add(RESEARCH / name, "protocol/read-only/" + name)
    for path in sorted(HERE.iterdir()):
        if path.is_file() and (path.suffix == ".py" or path.name in ("README.md", "selection-template.json")):
            add(path, "protocol/javaee/" + path.name)
    add(selection_path, "protocol/selection")
    return selection, result


def verify_readiness(ready, selection, current):
    if (not isinstance(ready, dict) or ready.get("suite") != SUITE
            or ready.get("budget") != BUDGET or ready.get("selection") != selection
            or ready.get("sourceHashes") != current
            or type(ready.get("sourceCount")) is not int or ready["sourceCount"] != len(current)
            or ready.get("sourceManifestSha256") != base.canonical_digest(current)):
        raise ValueError("RETIRE: frozen suite/selection/source identities changed; no ACK/SDK")


def format_transition(before, after, paths):
    """Allow byte changes only at exact declared files and their known aliases."""
    allowed, before_hashes, after_hashes, errors = set(), {}, {}, []
    if set(before) != set(after):
        errors.append("Formatter added or removed an inventoried identity")
    for name in paths:
        key = "source/java/" + name
        if key not in before or key not in after:
            errors.append("Declared formatter source absent: " + name)
        before_hashes[name], after_hashes[name] = before.get(key), after.get(key)
        allowed.add(key)
        if name.startswith("lib/"):
            alias = "full/package/qfli_java/lib/" + name[4:]
            allowed.add(alias)
            if (before.get(alias) != before.get(key) or after.get(alias) != after.get(key)):
                errors.append("Formatter library aliases disagree: " + name)
    changed = [key for key in sorted(before.keys() | after.keys()) if before.get(key) != after.get(key)]
    foreign = [key for key in changed if key not in allowed]
    if foreign:
        errors.append("Undeclared formatter drift: " + ", ".join(foreign))
    return {"passed": not errors, "declaredPaths": paths, "changedKeys": changed,
            "beforeHashes": before_hashes, "afterHashes": after_hashes, "errors": errors}


def never_resumed(state):
    return (isinstance(state, dict) and (state.get("rootCreated") is False
            or (state.get("rootCreated") is True and state.get("createdSuspended") is True
                and state.get("assignedBeforeResume") is False
                and ("resumed" not in state or state["resumed"] is False))))


def cleanup_terminal(state):
    if base.terminal_job(state):
        return True
    if (not isinstance(state, dict) or not never_resumed(state)
            or state.get("rootTerminal") is not True or state.get("rootIdentityVerified") is not True
            or state.get("terminalConfirmed") is not True or type(state.get("jobActiveProcesses")) is not int
            or state["jobActiveProcesses"] != 0):
        return False
    if state["rootCreated"] is False:
        return (state.get("assignedBeforeResume") is False
                and all(state.get(key) is None for key in ("pid", "creationFiletime100ns", "processHandle", "exitCode")))
    return (type(state.get("pid")) is int and state["pid"] > 0
            and base.positive_identity(state.get("creationFiletime100ns"))
            and base.positive_identity(state.get("processHandle"))
            and type(state.get("exitCode")) is int and state["exitCode"] >= 0)


def close_terminal_handles(job):
    """Never call the pinned helper: its failure path closes unproven Jobs."""
    if not getattr(job, "_javaee_terminal_proof", False):
        if not cleanup_terminal(job.snapshot()):
            raise RuntimeError("Refuse handle closure without exact terminal/empty proof")
        job._javaee_terminal_proof = True
    for name in ("job", "process"):
        handle = getattr(job, name)
        if handle is not None:
            job.check(job.k.CloseHandle(handle))
            setattr(job, name, None)


def close_jobs(jobs, deadline, *, custodians=None, on_hold=None):
    """Retain custody until proven safe, even when the bounded window fails.

    Custodian Jobs are NEVER terminated. Their callback must also prove their
    inner handles settled. Payload termination may be retried; an unproven
    payload never loses its handles or owner. No new process is created here.
    """
    custodians = {} if custodians is None else custodians
    errors, states, closed = [], {}, set()

    def record_error(message):
        if message not in errors:
            errors.append(message)

    while len(closed) < len(jobs):
        for index, (role, job) in enumerate(jobs):
            if index in closed:
                continue
            state = dict(job.record, terminalConfirmed=False)
            try:
                state = (states[index] if getattr(job, "_javaee_terminal_proof", False) else job.snapshot())
                if not cleanup_terminal(state) and (role not in custodians or never_resumed(state)):
                    job.terminate()
                    state = base.wait_owned(job, min(deadline, time.monotonic() + 1))
                safe = cleanup_terminal(state)
                if role in custodians and not never_resumed(state):
                    safe = safe and custodians[role](state)
                if safe:
                    close_terminal_handles(job)
                    closed.add(index)
            except BaseException as error:
                record_error(f"{role} cleanup: {type(error).__name__}: {error}")
            states[index] = dict(state, role=role, handlesClosed=index in closed)
        if len(closed) < len(jobs):
            record_error("HOLD: exact owned handles retained; cleanup/custodian proof pending")
            if time.monotonic() >= deadline:
                record_error("Cleanup deadline exceeded; HOLD retains original custody")
            if on_hold is not None:
                try:
                    on_hold([states[index] for index in range(len(jobs))], list(errors))
                except BaseException as error:
                    record_error(f"HOLD publication: {type(error).__name__}: {error}")
            # Interrupts must not exit the process that retains KILL_ON_JOB_CLOSE.
            try:
                time.sleep(0.25)
            except BaseException as error:
                record_error(f"Custody wait: {type(error).__name__}: {error}")
    return [states[index] for index in range(len(jobs))], errors


def worker_cleanup_proven(evidence, outer, worker_state):
    basic = (isinstance(evidence, dict)
            and type(evidence.get("runnerPid")) is int and evidence["runnerPid"] == worker_state.get("pid")
            and evidence.get("runnerCreationFiletime100ns") == worker_state.get("creationFiletime100ns")
            and evidence.get("suite") == SUITE and evidence.get("budget") == BUDGET
            and all(evidence.get(key) == outer.get(key) for key in ("grant", "nextOwner", "readinessSha256"))
            and evidence.get("outerTerminalClaimed") is False
            and evidence.get("finalReleasePublished") is False
            and evidence.get("handlesClosed") is True
            and isinstance(evidence.get("processes"), list)
            and all(closed_terminal(job) for job in evidence["processes"])
            and evidence.get("allOwnedJobsTerminal") is True)
    if not basic:
        return False
    if evidence.get("sourceIdentityVerified") is True:
        return all(evidence.get(key) == outer.get(key) for key in ("sourceManifestSha256", "selection"))
    return (evidence.get("sourceIdentityVerified") is False and evidence.get("sdkCommandAttempted") is False
            and evidence.get("status") == "PRE_SDK_RETIRED_PENDING_OUTER"
            and evidence["processes"] == [] and evidence.get("commands") == []
            and evidence.get("passed") is False and isinstance(evidence.get("errors"), list)
            and bool(evidence["errors"]))


def observe_memory():
    """Read native point-in-time counters; no capacity/scheduling guarantee."""
    import ctypes as c
    from ctypes import wintypes as w

    class MemoryStatus(c.Structure):
        _fields_ = [("length", w.DWORD), ("load", w.DWORD)] + [
            (name, c.c_ulonglong) for name in ("totalPhysical", "availablePhysical", "totalPageFile",
                                             "availablePageFile", "totalVirtual", "availableVirtual", "extended")]

    class Performance(c.Structure):
        _fields_ = [("size", w.DWORD)] + [(name, c.c_size_t) for name in (
            "commitTotal", "commitLimit", "commitPeak", "physicalTotal", "physicalAvailable", "systemCache",
            "kernelTotal", "kernelPaged", "kernelNonpaged", "pageSize")] + [
            (name, w.DWORD) for name in ("handles", "processes", "threads")]

    kernel, psapi = c.WinDLL("kernel32", use_last_error=True), c.WinDLL("psapi", use_last_error=True)
    kernel.GlobalMemoryStatusEx.argtypes, kernel.GlobalMemoryStatusEx.restype = [c.POINTER(MemoryStatus)], w.BOOL
    psapi.GetPerformanceInfo.argtypes, psapi.GetPerformanceInfo.restype = [c.POINTER(Performance), w.DWORD], w.BOOL
    memory, performance = MemoryStatus(), Performance()
    memory.length, performance.size = c.sizeof(memory), c.sizeof(performance)
    start = time.monotonic()
    if not kernel.GlobalMemoryStatusEx(c.byref(memory)) or not psapi.GetPerformanceInfo(c.byref(performance), performance.size):
        raise c.WinError(c.get_last_error())
    committed, limit = performance.commitTotal * performance.pageSize, performance.commitLimit * performance.pageSize
    return {"committedBytes": committed, "commitLimitBytes": limit, "commitHeadroomBytes": limit - committed,
            "availablePhysicalBytes": memory.availablePhysical, "totalPhysicalBytes": memory.totalPhysical,
            "observedUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "sampleStartedMonotonic": start, "observedMonotonic": time.monotonic(),
            "pointObservationOnly": True, "capacityGuaranteed": False,
            "source": "GlobalMemoryStatusEx+GetPerformanceInfo"}


def validate_memory_point(value, now=None):
    now = time.monotonic() if now is None else now
    if not isinstance(value, dict):
        raise ValueError("Fresh pre-ACK native memory observation required")
    for key in ("committedBytes", "commitLimitBytes", "commitHeadroomBytes", "availablePhysicalBytes", "totalPhysicalBytes"):
        if type(value.get(key)) is not int or value[key] < 0:
            raise ValueError("Invalid native memory counter: " + key)
    if (value["commitLimitBytes"] <= 0 or value["totalPhysicalBytes"] <= 0
            or value["committedBytes"] > value["commitLimitBytes"]
            or value["commitHeadroomBytes"] != value["commitLimitBytes"] - value["committedBytes"]
            or value["availablePhysicalBytes"] > value["totalPhysicalBytes"]
            or value.get("pointObservationOnly") is not True or value.get("capacityGuaranteed") is not False
            or value.get("source") != "GlobalMemoryStatusEx+GetPerformanceInfo"
            or not finite(now) or not finite(value.get("observedMonotonic"))
            or not finite(value.get("sampleStartedMonotonic"))
            or not 0 <= now - value["sampleStartedMonotonic"] <= MEMORY_MAX_AGE_SECONDS
            or not value["sampleStartedMonotonic"] <= value["observedMonotonic"] <= now):
        raise ValueError("Invalid/stale pre-ACK native memory observation")
    try:
        utc = datetime.datetime.fromisoformat(value["observedUtc"])
        if utc.utcoffset() != datetime.timedelta(0):
            raise ValueError("UTC required")
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Invalid memory observation UTC timestamp") from error
    return value


def claim_grant(report, claims=None):
    """O_EXCL is the admission point. A failed/partial claim is never removed."""
    import hashlib
    grant, successor = report.get("grant"), report.get("nextOwner")
    if (not isinstance(grant, str) or not grant.strip() or grant != grant.strip()
            or not isinstance(successor, str) or not successor.strip()
            or type(report.get("outerPid")) is not int or report["outerPid"] <= 0
            or not base.positive_identity(report.get("outerCreationFiletime100ns"))
            or not sha_identity(report.get("readinessSha256"))
            or not sha_identity(report.get("sourceManifestSha256"))):
        raise ValueError("Fresh grant must bind exact readiness/source/successor/outer identity")
    selection = validate_selection(report.get("selection"), require_files=False)
    if selection != report["selection"]:
        raise ValueError("Grant selection must be canonical")
    folder = HERE / "grant-claims" if claims is None else pathlib.Path(claims)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (hashlib.sha256(grant.encode("utf-8")).hexdigest() + ".json")
    value = {key: report[key] for key in ("grant", "nextOwner", "outerPid", "outerCreationFiletime100ns",
                                        "readinessSha256", "sourceManifestSha256", "selection")}
    value.update(claimedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                 claimedMonotonic=time.monotonic(), consumed=True, sdkAuthorizedByClaimAlone=False)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    return {"path": str(path), "sha256": digest(path), **value}


def closed_terminal(record):
    return cleanup_terminal(record) and record.get("handlesClosed") is True


def exact_observation(report, observation):
    return (isinstance(observation, dict) and observation.get("toolTerminal") is True
            and type(observation.get("exitCode")) is int
            and isinstance(observation.get("toolResultId"), str) and bool(observation["toolResultId"].strip())
            and type(report.get("outerPid")) is int and report["outerPid"] > 0
            and type(observation.get("outerPid")) is int
            and base.positive_identity(report.get("outerCreationFiletime100ns"))
            and observation.get("outerPid") == report["outerPid"]
            and observation.get("outerCreationFiletime100ns") == report["outerCreationFiletime100ns"]
            and finite(observation.get("elapsedFromAckSeconds"))
            and finite(report.get("elapsedSeconds"))
            and observation["elapsedFromAckSeconds"] >= report["elapsedSeconds"])


def release_eligibility(report, observation):
    """Safety eligibility differs from pass and from final delivery proof."""
    reasons = []
    if not isinstance(report, dict):
        return {"eligible": False, "passed": False, "within180Seconds": False, "reasons": ["missing report"]}
    if not exact_observation(report, observation):
        reasons.append("exact actual outer tool-terminal observation missing")
    if (report.get("suite") != SUITE or report.get("budget") != BUDGET
            or report.get("status") != "PENDING_ACTUAL_OUTER_TOOL_TERMINAL"
            or report.get("outerTerminalClaimed") is not False
            or report.get("finalReleasePublished") is not False
            or report.get("automaticSuccessorGrant") is not False):
        reasons.append("unreviewed suite/budget or self-terminal/release/grant claim")
    if (not isinstance(report.get("grant"), str) or not report["grant"].strip()
            or not isinstance(report.get("nextOwner"), str) or not report["nextOwner"].strip()):
        reasons.append("fresh grant/successor identity missing")
    if not sha_identity(report.get("readinessSha256")) or not sha_identity(report.get("sourceManifestSha256")):
        reasons.append("frozen readiness/source manifest identity missing")
    if report.get("ackDelivered") is True:
        try:
            validate_memory_point(report.get("preAckMemory"), report.get("ackStartedMonotonic"))
        except (TypeError, ValueError):
            reasons.append("fresh point-only pre-ACK memory evidence missing")
        claim = report.get("grantClaim")
        if (not isinstance(claim, dict) or claim.get("consumed") is not True
                or claim.get("sdkAuthorizedByClaimAlone") is not False or not sha_identity(claim.get("sha256"))
                or not isinstance(claim.get("path"), str) or not claim["path"]
                or not finite(claim.get("claimedMonotonic")) or not finite(report.get("ackStartedMonotonic"))
                or claim["claimedMonotonic"] > report["ackStartedMonotonic"]
                or any(claim.get(key) != report.get(key) for key in
                       ("grant", "nextOwner", "outerPid", "outerCreationFiletime100ns", "readinessSha256",
                        "sourceManifestSha256", "selection"))):
            reasons.append("exact consumed fresh-grant claim missing")
    try:
        if validate_selection(report.get("selection"), require_files=False) != report.get("selection"):
            reasons.append("noncanonical selected test/formatter scope")
    except (TypeError, ValueError):
        reasons.append("reviewed selected test/formatter scope missing")
    jobs = report.get("ownedJobs")
    if (not isinstance(jobs, list) or not all(closed_terminal(job) for job in jobs)
            or report.get("handlesClosed") is not True):
        reasons.append("outer exact Job/handle proof missing")
    evidence = report.get("workerReport")
    if report.get("workerStarted") is True:
        if (not isinstance(jobs, list) or not all(isinstance(job, dict) for job in jobs)
                or [job.get("role") for job in jobs] != ["ack", "worker"]
                or len({job.get("pid") for job in jobs}) != 2
                or report.get("ackDelivered") is not True or jobs[0].get("exitCode") != 0):
            reasons.append("ACK/worker Job lineage missing")
        if (not isinstance(jobs, list) or len(jobs) != 2 or not isinstance(jobs[1], dict)
                or not worker_cleanup_proven(evidence, report, jobs[1])):
            reasons.append("exact worker payload identity/cleanup proof missing")
    elif (report.get("workerStarted") is not False or evidence is not None
          or not isinstance(jobs, list) or len(jobs) > 2
          or (jobs and (not isinstance(jobs[0], dict) or jobs[0].get("role") != "ack"))
          or (len(jobs) == 2 and (not isinstance(jobs[1], dict) or jobs[1].get("role") != "worker"
                                 or not never_resumed(jobs[1]) or report.get("ackDelivered") is not True))):
        reasons.append("pre-payload failure lineage missing")
    bounded = isinstance(observation, dict) and finite(observation.get("elapsedFromAckSeconds")) and observation["elapsedFromAckSeconds"] <= BUDGET["total"]
    passed = bool(not reasons and bounded and observation.get("exitCode") == 0
                  and report.get("passed") is True and report.get("errors") == []
                  and isinstance(evidence, dict) and evidence.get("passed") is True
                  and evidence.get("errors") == [] and evidence.get("sourceDrift") == []
                  and evidence.get("testEnvironment") == TEST_ENVIRONMENT
                  and isinstance(evidence.get("sourceBeforeHashes"), dict)
                  and base.canonical_digest(evidence["sourceBeforeHashes"]) == report["sourceManifestSha256"]
                  and isinstance(evidence.get("validationBaselineHashes"), dict)
                  and base.canonical_digest(evidence["validationBaselineHashes"]) == evidence.get("validationBaselineManifestSha256")
                  and format_transition(evidence["sourceBeforeHashes"], evidence["validationBaselineHashes"],
                                        report["selection"]["formatPaths"])["passed"]
                  and [item.get("role") for item in evidence["processes"]]
                      == (["format"] if report["selection"]["formatPaths"] else []) + ["analysis", "tests"]
                  and all(item.get("exitCode") == 0 for item in (*jobs, *evidence["processes"]))
                  and isinstance(evidence.get("testEvidence"), dict)
                  and evidence["testEvidence"].get("passed") is True)
    return {"eligible": not reasons, "passed": passed, "within180Seconds": bounded, "reasons": reasons}


def parse_test_events(text, selection, repo=REPO):
    """Require every selected suite to execute visible tests without skips."""
    expected = set(selected_files(selection))
    suites, tests, outcomes, errors, completions = {}, {}, {}, [], set()
    done = False
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue  # Flutter tool and user stdout can contain non-JSON lines.
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if kind == "suite":
            suite = event.get("suite", {})
            if not isinstance(suite, dict):
                errors.append("malformed suite event")
                continue
            if type(suite.get("id")) is not int or suite["id"] < 0:
                errors.append("malformed suite ID")
                continue
            raw = suite.get("path")
            if not isinstance(raw, str):
                errors.append("suite path missing")
                continue
            if raw.startswith("file:"):
                raw = urllib.request.url2pathname(urllib.parse.urlsplit(raw).path)
            path = pathlib.Path(raw)
            if not path.is_absolute():
                path = pathlib.Path(repo) / path
            path = path.resolve()
            try:
                relative = path.relative_to(pathlib.Path(repo).resolve()).as_posix()
            except ValueError:
                errors.append("foreign suite path")
                continue
            if relative not in expected or suite.get("id") in suites:
                errors.append("unexpected or duplicate suite identity")
            suites[suite.get("id")] = relative
        elif kind == "testStart":
            test = event.get("test", {})
            if not isinstance(test, dict):
                errors.append("malformed test event")
                continue
            if (type(test.get("id")) is not int or test["id"] < 0
                    or type(test.get("suiteID")) is not int or test["suiteID"] not in suites
                    or not isinstance(test.get("name"), str) or not test["name"]
                    or test["id"] in tests):
                errors.append("malformed or duplicate test identity")
                continue
            tests[test.get("id")] = test
        elif kind == "error":
            # The protocol permits a late error after a successful testDone.
            errors.append("reporter error for test " + str(event.get("testID")))
        elif kind == "testDone":
            test = tests.get(event.get("testID"), {})
            if (type(event.get("testID")) is not int or type(event.get("hidden")) is not bool
                    or type(event.get("skipped")) is not bool
                    or event.get("result") not in ("success", "failure", "error")):
                errors.append("malformed test completion")
                continue
            if not test or event["testID"] in completions:
                errors.append("unmatched or duplicate test completion")
                continue
            completions.add(event["testID"])
            if event.get("hidden") is True:
                continue  # Reporter loading/teardown pseudo tests are hidden.
            name = suites.get(test.get("suiteID"))
            if not name or event.get("testID") in outcomes:
                errors.append("unmatched or duplicate test completion")
                continue
            outcomes[event["testID"]] = {"file": name, "name": test.get("name"),
                                            "result": event.get("result"), "skipped": event.get("skipped")}
        elif kind == "done":
            if done or event.get("success") is not True:
                errors.append("failed or duplicate reporter completion")
            done = True
    for name in expected:
        completed = [value for value in outcomes.values() if value["file"] == name]
        if not completed or any(value["result"] != "success" or value["skipped"] is not False for value in completed):
            errors.append("missing, failed or skipped selected suite: " + name)
    if not done:
        errors.append("reporter completion missing")
    if set(tests) != completions:
        errors.append("started reporter tests lack completion")
    return {"passed": not errors, "errors": errors, "testsCompleted": len(outcomes),
            "selectedFiles": sorted(expected), "httpFiles": selection["tests"]["http"],
            "cases": list(outcomes.values()), "installedOhosAccepted": False, "java17RuntimeProven": False}


def publication_eligibility(report, observation):
    if not isinstance(report, dict):
        return {"delivered": False, "passed": False, "reasons": ["relay report missing"]}
    reasons = []
    if (not exact_observation(report, observation) or observation.get("exitCode") != 0
            or report.get("suite") != SUITE or report.get("budget") != BUDGET
            or report.get("status") != "PENDING_ACTUAL_RELAY_TOOL_TERMINAL"
            or report.get("outerTerminalClaimed") is not False
            or report.get("automaticSuccessorGrant") is not False
            or report.get("handlesClosed") is not True
            or report.get("finalReleasePublished") is not True or report.get("controlPlaneOnly") is not True
            or report.get("deliveryRecorded") is not True or report.get("errors") != []
            or type(report.get("channelSeq")) is not int or report["channelSeq"] <= 0
            or not isinstance(report.get("ownedJobs"), list) or len(report["ownedJobs"]) != 1
            or not closed_terminal(report["ownedJobs"][0])
            or report["ownedJobs"][0].get("role") != "final-publisher"
            or report["ownedJobs"][0].get("exitCode") != 0):
        reasons.append("final publisher/actual relay terminal proof missing")
    passed = bool(not reasons and observation["elapsedFromAckSeconds"] <= BUDGET["total"]
                  and report.get("validationPassed") is True)
    return {"delivered": not reasons, "passed": passed, "reasons": reasons,
            "successorGranted": False}


def delivery_event(text, expected_text, successor):
    events = []
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if (isinstance(event, dict) and event.get("kind") == "message"
                and event.get("by") == "java-offline-1022" and event.get("text") == expected_text.rstrip("\n")
                and event.get("to") == successor
                and type(event.get("seq")) is int and event["seq"] > 0):
            events.append(event)
    if len(events) != 1:
        raise ValueError("Exact channel delivery event/result missing or ambiguous")
    return events[0]


def verify_relay_protocol(outer):
    """Fast protocol-only check; no second SDK run or full dependency rehash."""
    path = pathlib.Path(outer["readinessPath"]).resolve(strict=True)
    if digest(path) != outer["readinessSha256"]:
        raise ValueError("Readiness identity changed before final relay")
    ready = json.loads(path.read_text(encoding="utf-8"))
    if ready.get("sourceManifestSha256") != outer["sourceManifestSha256"]:
        raise ValueError("Relay readiness does not bind the completed outer")
    hashes = ready.get("sourceHashes", {})
    expected = {"protocol/javaee/" + entry.name: entry for entry in HERE.iterdir()
                if entry.is_file() and (entry.suffix == ".py" or entry.name in ("README.md", "selection-template.json"))}
    captured = {key for key in hashes if key.startswith("protocol/javaee/")}
    if captured != set(expected) or any(digest(entry) != hashes[key] for key, entry in expected.items()):
        raise ValueError("Frozen observer/worker/relay protocol changed after validation")
    check_pinned()
    claim = outer.get("grantClaim")
    if outer.get("ackDelivered") is True:
        path = pathlib.Path(claim["path"]).resolve(strict=True)
        if not path.is_relative_to(HERE / "grant-claims") or digest(path) != claim["sha256"]:
            raise ValueError("Consumed grant claim changed before final relay")
