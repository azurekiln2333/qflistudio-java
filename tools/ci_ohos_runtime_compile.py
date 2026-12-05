#!/usr/bin/env python3
"""Compile the real Java runtime module in a fresh hosted ArkTS project.

Run after ci_app_package.py build and before finalize. The independent fixture
uses the restored SDK, copied product dependencies and unchanged production ETS.
Its Ability calls the imported factory, and its fresh ABC must contain that
module and call-site method. The collected product is only read and hashed.
This is compiler evidence, not device execution or runtime-port acceptance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True

import ci_app_package as app
import ci_ohos_receiver as receiver


ROOT = Path(__file__).resolve().parents[1]
PRODUCT_OUTPUT = ROOT / "build/app-package/ohos"
ETS = ROOT / "ohos/entry/src/main/ets"
NATIVE_TYPES = ROOT / "ohos/entry/src/main/cpp/types/libqfli_jdk_layout"
TEMPLATE = "tool/interop/arkts_fixture"
MANIFEST_PATH = "entry/src/main/module.json5"
ENTRY_PATH = "entry/src/main/ets/entryability/CompileContractAbility.ets"
ENTRY_NAME = "CompileContractAbility"
PACKAGES = {
    "@ohos/hvigor": ("6.26.4", "bin/hvigor.js"),
    "@ohos/hvigor-ohos-plugin": ("6.26.4", "index.js"),
}
SOURCES = ("interop/JavaToolchainRuntime.ets", "interop/JavaToolchainPublication.ets",
           "interop/JavaToolchainZip.ets", "interop/JavaToolchainRawInflater.ets",
           "entryability/JavaBridge.ets")
ABC_SYMBOLS = (
    "JavaToolchainRuntime", "createJavaToolchainStartRuntime",
    "CompileContractAbility", "compileProductionRuntime",
    "JavaBridge", "prepareJdk",
    "JavaToolchainPublication", "createJavaToolchainPublicationBridge",
    "JavaToolchainZip", "decodeJavaToolchainZip", "decodeProductionArchive",
    "JavaToolchainRawInflater", "createJavaToolchainRawInflater", "decodeProductionRawArchive",
)
ENTRY = '''import UIAbility from '@ohos.app.ability.UIAbility';
import { createJavaToolchainStartRuntime } from '../interop/JavaToolchainRuntime';
import { createJavaToolchainPublicationBridge } from '../interop/JavaToolchainPublication';
import { decodeJavaToolchainZip, JavaRawInflate } from '../interop/JavaToolchainZip';
import { createJavaToolchainRawInflater, JavaToolchainRawInflater } from '../interop/JavaToolchainRawInflater';
import {
  ReceiverRequest, ReceiverExecutionContext, ReceiverRuntimeHandle, ReceiverGrantPorts,
  ReceiverArchiveEntry, ReceiverPreparationControl,
} from '../interop/shared/core/index';

// A real Ability root and typed call site make the production module reachable.
// This method is compiled, not invoked on a device or supplied with fake ports.
export default class CompileContractAbility extends UIAbility {
  private rawInflater: JavaToolchainRawInflater = createJavaToolchainRawInflater();
  compileProductionRuntime(request: ReceiverRequest, execution: ReceiverExecutionContext,
      clock: () => number, sha256: (bytes: Uint8Array) => string,
      grantPorts: ReceiverGrantPorts): ReceiverRuntimeHandle {
    const bridge = createJavaToolchainPublicationBridge(grantPorts);
    return bridge.wrapStartRuntime(createJavaToolchainStartRuntime(this.context, clock, sha256))(request, execution);
  }
  decodeProductionArchive(archive: Uint8Array, inflateRaw: JavaRawInflate,
      control: ReceiverPreparationControl): Promise<readonly ReceiverArchiveEntry[]> {
    return decodeJavaToolchainZip(archive, inflateRaw, control);
  }
  async decodeProductionRawArchive(archive: Uint8Array,
      control: ReceiverPreparationControl): Promise<readonly ReceiverArchiveEntry[]> {
    try {
      return await decodeJavaToolchainZip(archive, this.rawInflater.inflateRaw, control);
    } finally {
      if (!await this.rawInflater.release()) throw new Error('java_raw_inflate_release_unconfirmed');
    }
  }
}
'''


def _tree(path: Path, *, links: bool = True) -> dict:
    """Hash bytes and link identities, following dependencies without cycles."""
    records = []
    count = 0

    def visit(item: Path, relative: str, ancestors: tuple[Path, ...]) -> None:
        nonlocal count
        details = item.lstat()
        resolved = item.resolve(strict=True)
        if stat.S_ISLNK(details.st_mode):
            if links:
                records.append([relative, "link", os.readlink(item)])
            details = resolved.stat()
        if stat.S_ISDIR(details.st_mode):
            if resolved in ancestors:
                raise RuntimeError(f"Cyclic dependency directory: {item}")
            records.append([relative, "directory"])
            for child in sorted(item.iterdir()):
                name = f"{relative}/{child.name}" if relative else child.name
                visit(child, name, (*ancestors, resolved))
        elif stat.S_ISREG(details.st_mode):
            records.append([relative, "file", details.st_size, app.digest(item)])
            count += 1
        else:
            raise RuntimeError(f"Nonregular runtime-compile input: {item}")

    if path.exists() or path.is_symlink():
        visit(path, "", ())
    else:
        records.append(["", "absent"])
    encoded = json.dumps(records, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return {"fileCount": count, "treeSha256": hashlib.sha256(encoded).hexdigest()}


def _snapshot(paths: tuple[Path, ...]) -> dict:
    return {path.relative_to(ROOT).as_posix(): _tree(path) for path in paths}


def _copy_tree(source: Path, target: Path) -> None:
    # Dereferencing copies makes every writable dependency independent of the
    # product and its package cache. _tree rejects cycles before copytree.
    expected = _tree(source, links=False)
    if target.exists() or target.is_symlink():
        raise RuntimeError(f"The fresh fixture destination already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, target, symlinks=False)
    if _tree(target, links=False) != expected:
        raise RuntimeError(f"Copied compiler dependency differs from production: {source}")


def _stage_file(source: Path, target: Path) -> dict:
    receiver._path(source, directory=False, must_exist=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    content = source.read_bytes()
    target.write_bytes(content)
    if target.read_bytes() != content:
        raise RuntimeError(f"Staged runtime source differs: {source}")
    return {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}


def _stage_template(core: Path, project: Path) -> None:
    """Use the exact already-accepted SDK fixture, with no cached output."""
    tree = receiver._git(core, "ls-tree", "-r", "-z", receiver.CORE_REF, "--", TEMPLATE + "/")
    count = 0
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        header, raw_name = entry.split(b"\t", 1)
        mode, kind, blob = header.decode("ascii").split(" ")
        name = raw_name.decode("utf-8")
        if mode not in ("100644", "100755") or kind != "blob" or not name.startswith(TEMPLATE + "/"):
            raise RuntimeError("Unexpected accepted ArkTS fixture Git entry")
        relative = name[len(TEMPLATE) + 1:]
        if relative.endswith(".ets") or relative in ("README.md", "sdk-lock.json"):
            continue
        target = project / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(receiver._git(core, "cat-file", "blob", blob))
        count += 1
    if not count or not (project / "entry/build-profile.json5").is_file():
        raise RuntimeError("Accepted Core has no ArkTS fixture configuration")


def _entry_binding(core: Path, project: Path) -> dict:
    """Bind the retained accepted Ability manifest to the actual source root."""
    source_path = f"{TEMPLATE}/{MANIFEST_PATH}"
    blob = receiver._git(core, "rev-parse", f"{receiver.CORE_REF}:{source_path}").decode("ascii").strip()
    accepted = receiver._git(core, "cat-file", "blob", blob)
    manifest = receiver._path(project / MANIFEST_PATH, directory=False, must_exist=True)
    if manifest.read_bytes() != accepted:
        raise RuntimeError("The staged Ability manifest differs from its accepted Core blob")
    value = json.loads(accepted)
    module = value.get("module") if isinstance(value, dict) else None
    abilities = module.get("abilities") if isinstance(module, dict) else None
    if (not isinstance(module, dict) or module.get("mainElement") != ENTRY_NAME
            or not isinstance(abilities, list) or len(abilities) != 1
            or not isinstance(abilities[0], dict) or abilities[0].get("name") != ENTRY_NAME
            or abilities[0].get("srcEntry") != "./ets/entryability/CompileContractAbility.ets"):
        raise RuntimeError("The accepted manifest does not select the generated CompileContractAbility source")
    entry = manifest.parent / abilities[0]["srcEntry"][2:]
    if entry != project / ENTRY_PATH:
        raise RuntimeError("The retained Ability source path differs from the generated entry path")
    receiver._path(entry, directory=False, must_exist=True)
    expected = ENTRY.encode("utf-8")
    if entry.read_bytes() != expected:
        raise RuntimeError("The selected Ability source differs from the actual generated ENTRY bytes")
    return {
        "manifestSourcePath": source_path, "manifestFixturePath": MANIFEST_PATH,
        "manifestBlob": blob, "manifestSha256": hashlib.sha256(accepted).hexdigest(),
        "manifestMatchesAcceptedSource": True, "mainElement": module["mainElement"],
        "abilityName": abilities[0]["name"], "sourceEntry": abilities[0]["srcEntry"],
        "entryPath": ENTRY_PATH, "entrySha256": hashlib.sha256(expected).hexdigest(),
        "entryBytes": len(expected), "sourceMatchesGeneratedEntry": True,
    }


def _bundled_packages(tools: Path) -> dict:
    found = {name: [] for name in PACKAGES}
    for manifest in sorted(tools.rglob("package.json")):
        if not manifest.resolve().is_relative_to(tools):
            raise RuntimeError(f"SDK package escapes the restored tools: {manifest}")
        try:
            package = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        name = package.get("name") if isinstance(package, dict) else None
        if isinstance(name, str) and name in found:
            found[name].append((manifest, package))
    result = {}
    for name, (version, entry) in PACKAGES.items():
        if len(found[name]) != 1:
            raise RuntimeError(f"Expected one restored {name}; found {len(found[name])}")
        manifest, package = found[name][0]
        directory = manifest.parent.resolve()
        executable = (directory / entry).resolve()
        if (package.get("version") != version or not executable.is_file()
                or not executable.is_relative_to(directory)):
            raise RuntimeError(f"Restored SDK package differs: {name}")
        result[name] = {"version": version, "directory": str(directory),
                        "entry": str(executable), "entrySha256": app.digest(executable),
                        "manifestSha256": app.digest(manifest)}
    return result


def _dependency_paths() -> tuple[Path, ...]:
    return ROOT / "ohos/oh_modules", ROOT / "ohos/entry/oh_modules"


def _stage_dependencies(project: Path) -> dict:
    roots = _dependency_paths()
    flutter = None
    for root in reversed(roots):
        candidate = root / "@ohos/flutter_ohos"
        if candidate.is_dir() and (candidate / "oh-package.json5").is_file():
            flutter = candidate
            break
    if flutter is None:
        raise RuntimeError("The product build did not restore the real @ohos/flutter_ohos package")
    staged = {}
    for root in roots:
        if root.exists():
            target = project / root.relative_to(ROOT / "ohos")
            _copy_tree(root, target)
            staged[root.relative_to(ROOT).as_posix()] = _tree(root)
    destination = project / "entry/oh_modules/@ohos/flutter_ohos"
    if not destination.exists():
        _copy_tree(flutter, destination)
    if (destination / "oh-package.json5").read_bytes() != (flutter / "oh-package.json5").read_bytes():
        raise RuntimeError("The fixture Flutter package differs from the real product dependency")
    native = project / "entry/src/main/cpp/types/libqfli_jdk_layout"
    _copy_tree(NATIVE_TYPES, native)
    installed_native = project / "entry/oh_modules/libqfli_jdk_layout.so"
    if not installed_native.exists():
        _copy_tree(NATIVE_TYPES, installed_native)
    for name in ("index.d.ts", "oh-package.json5"):
        if (installed_native / name).read_bytes() != (NATIVE_TYPES / name).read_bytes():
            raise RuntimeError(f"The fixture native typing differs from production: {name}")
    app.write_json(project / "entry/oh-package.json5", {
        "modelVersion": "5.1.0", "name": "entry", "version": "1.0.0",
        "dependencies": {
            "@ohos/flutter_ohos": "file:./oh_modules/@ohos/flutter_ohos",
            "libqfli_jdk_layout.so": "file:./src/main/cpp/types/libqfli_jdk_layout",
        },
    })
    return {"trees": staged, "flutterPackage": str(flutter),
            "flutterManifestSha256": app.digest(flutter / "oh-package.json5"),
            "nativeTypes": _tree(NATIVE_TYPES)}


def _compiler_environment(work: Path, tools: Path, project: Path) -> dict:
    state = work / "compiler-state"
    deny = work / "no-package-install"
    deny.mkdir()
    script = deny / "deny"
    script.write_text("#!/bin/sh\nprintf 'Runtime compile forbids package installation: %s\\n' \"$0 $*\" >&2\nexit 1\n",
                      encoding="utf-8")
    script.chmod(0o755)
    for manager in ("npm", "npx", "ohpm", "pnpm", "yarn", "corepack"):
        (deny / manager).symlink_to(script)
    env = app.environment("ohos")
    env.pop("NODE_OPTIONS", None)
    env.update({
        "XDG_CACHE_HOME": str(state / "cache"), "HVIGOR_USER_HOME": str(state / "hvigor"),
        "DEVECO_SDK_HOME": str(tools / "sdk"), "HOS_SDK_HOME": str(tools / "sdk"),
        "OHOS_NDK_HOME": str(tools / "sdk/default/openharmony"),
        "NODE_PATH": str(project / "node_modules"), "npm_config_offline": "true",
        "npm_config_registry": "http://127.0.0.1:9", "npm_config_cache": str(state / "npm"),
        "ohpmBin": str(deny / "ohpm"),
    })
    for name in ("XDG_CACHE_HOME", "HVIGOR_USER_HOME", "npm_config_cache"):
        Path(env[name]).mkdir(parents=True)
    env["PATH"] = os.pathsep.join((str(deny), str(tools / "tool/node/bin"),
                                    str(tools / "bin"), env.get("PATH", "")))
    return env


def _output(project: Path) -> dict:
    hap = project / "entry/build/default/outputs/default/entry-default-unsigned.hap"
    if not hap.is_file() or hap.stat().st_size == 0:
        raise RuntimeError("The fresh ArkTS compile did not produce its unsigned fixture HAP")
    with zipfile.ZipFile(hap) as archive:
        names = archive.namelist()
        if names.count("ets/modules.abc") != 1:
            raise RuntimeError("The fresh HAP has no unique compiled ets/modules.abc")
        abc = archive.read("ets/modules.abc")
    if not abc.startswith(b"PANDA"):
        raise RuntimeError("The fixture modules.abc is not an Ark bytecode file")
    for symbol in ABC_SYMBOLS:
        if symbol.encode("ascii") not in abc:
            raise RuntimeError(f"The fresh ABC does not include the real runtime call graph: {symbol}")
    checksum = hashlib.sha256(abc).hexdigest()
    generated = []
    for path in sorted((project / "entry/build").rglob("*.abc")):
        if path.is_file() and app.digest(path) == checksum:
            generated.append(path.relative_to(project).as_posix())
    if not generated:
        raise RuntimeError("The HAP ABC has no matching fresh compiler output")
    return {"hap": str(hap), "hapSha256": app.digest(hap), "hapBytes": hap.stat().st_size,
            "abcEntry": "ets/modules.abc", "abcSha256": checksum, "abcBytes": len(abc),
            "compilerOutputs": generated, "requiredSymbols": list(ABC_SYMBOLS)}


def compile_runtime(core: Path, reports: Path) -> dict:
    receiver.require_hosted()
    if sys.platform != "linux":
        raise RuntimeError("The selected restored OHOS compiler requires hosted Linux")
    core = receiver._path(core, directory=True, must_exist=True)
    reports = receiver._path(reports, directory=True)
    if reports != PRODUCT_OUTPUT / "reports/runtime-compile":
        raise RuntimeError("Runtime compile evidence must use the dedicated product reports directory")
    if reports.exists():
        raise RuntimeError("Runtime compile requires a fresh evidence directory")
    runner_temp = receiver._path(Path(os.environ["RUNNER_TEMP"]), directory=True, must_exist=True)
    tools = runner_temp / "qfli-harmonyos-sdk/command-line-tools"
    receiver._path(tools, directory=True, must_exist=True)
    source = receiver._verify_source(core)
    shared = ETS / receiver.DESTINATION_PATH
    receiver._metadata(shared, source)
    provenance = json.loads((PRODUCT_OUTPUT / "provenance.json").read_text(encoding="utf-8"))
    if (provenance.get("status") != "passed" or provenance.get("platform") != "ohos"
            or provenance.get("commit") != app.git_head(ROOT)
            or not provenance.get("packages")):
        raise RuntimeError("Runtime compile must follow the successful exact-checkout product build/collect")
    flutter_root = receiver._path(Path(os.environ["QFLI_FLUTTER_ROOT"]), directory=True, must_exist=True)
    if app.git_head(flutter_root) != app.FLUTTER_COMMIT:
        raise RuntimeError("Runtime compile requires the actual pinned Flutter-OHOS SDK")
    metadata = json.loads((tools / "sdk/default/sdk-pkg.json").read_text(encoding="utf-8"))
    if metadata.get("data", {}).get("version") != "26.0.0.105" or metadata["data"].get("apiVersion") != "26":
        raise RuntimeError("Restored OHOS SDK differs from the accepted embedded version/API")
    packages = _bundled_packages(tools)
    protected = (ETS, NATIVE_TYPES, *_dependency_paths(), ROOT / "ohos/build",
                 ROOT / "ohos/entry/build", PRODUCT_OUTPUT / "packages", PRODUCT_OUTPUT / "intermediates")
    before = _snapshot(protected)
    reports.mkdir()
    work = Path(tempfile.mkdtemp(prefix="qfli-ohos-runtime-", dir=runner_temp))
    project = work / "project"
    result = {
        "schema": 1, "status": "failed", "sourceRevision": app.git_head(ROOT),
        "runId": os.environ.get("GITHUB_RUN_ID", ""),
        "runAttempt": os.environ.get("GITHUB_RUN_ATTEMPT", ""),
        "receiverRevision": receiver.CORE_REF, "receiverManifestSha256": receiver.MANIFEST_SHA256,
        "productCoreRevision": app.CORE_COMMIT, "flutterRevision": app.FLUTTER_COMMIT,
        "fixture": str(project), "bundledPackages": packages,
        "sdkVersion": "26.0.0.105", "sdkApi": "26", "toolsRelease": app.OHOS_SDK_RELEASE,
        "restoredSdkArchiveSha256": app.OHOS_SDK_SHA256,
        "sdkMetadataSha256": app.digest(tools / "sdk/default/sdk-pkg.json"),
        "deviceExecution": False, "runtimePortsAccepted": False, "productionSigning": False,
        "limitations": ["Compile-only reachability of the real runtime and its real dependencies.",
                        "No OHOS proc visibility, native/JLI execution, identity/grant or cleanup proof.",
                        "The fixture HAP is unsigned and never replaces a collected product."],
    }
    try:
        receiver._run(core, ETS, "--check", reports / "receiver-before-check.log")
        _stage_template(core, project)
        staged_ets = project / "entry/src/main/ets"
        staged = {name: _stage_file(ETS / name, staged_ets / name) for name in SOURCES}
        _copy_tree(shared, staged_ets / receiver.DESTINATION_PATH)
        result["productionSources"] = staged
        result["dependencies"] = _stage_dependencies(project)
        staged_dependencies = (project / "oh_modules", project / "entry/oh_modules",
                               project / "entry/src/main/cpp/types/libqfli_jdk_layout")
        dependency_bytes = {str(path.relative_to(project)): _tree(path)
                            for path in staged_dependencies}
        result["stagedDependencies"] = dependency_bytes
        entry = project / ENTRY_PATH
        entry.parent.mkdir(parents=True, exist_ok=True)
        entry.write_text(ENTRY, encoding="utf-8")
        result["entrySha256"] = app.digest(entry)
        result["entryBinding"] = _entry_binding(core, project)
        if (project / "entry/build").exists() or (project / ".hvigor").exists():
            raise RuntimeError("The isolated compiler project already contains generated output")
        for name, package in packages.items():
            target = project / "node_modules" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(package["directory"], target_is_directory=True)
        env = _compiler_environment(work, tools, project)
        node = tools / "tool/node/bin/node"
        result["nodeSha256"] = app.digest(node)
        version = app.run([node, "--version"], reports / "node-version.log", env=env).strip()
        if version != "v24.14.1":
            raise RuntimeError("The restored SDK Node version differs from the accepted compiler")
        command = [node, packages["@ohos/hvigor"]["entry"], "assembleHap",
                   "--mode", "module", "-p", "module=entry@default", "-p", "product=default",
                   "--analyze=normal", "--parallel", "--incremental"]
        result["command"] = [str(value) for value in command]
        app.run(command, reports / "assembleHap.log", cwd=project, env=env, timeout=900)
        if _entry_binding(core, project) != result["entryBinding"]:
            raise RuntimeError("The Ability manifest/source binding changed during compilation")
        result["output"] = _output(project)
        if {str(path.relative_to(project)): _tree(path)
                for path in staged_dependencies} != dependency_bytes:
            raise RuntimeError("The compiler changed staged production dependencies")
        for name in SOURCES:
            if (staged_ets / name).read_bytes() != (ETS / name).read_bytes():
                raise RuntimeError(f"The compiler changed staged production source: {name}")
        receiver._metadata(staged_ets / receiver.DESTINATION_PATH, source)
        receiver._run(core, ETS, "--check", reports / "receiver-after-check.log")
        result["status"] = "passed"
    except Exception as error:
        result["error"] = app.redact(str(error))
        raise
    finally:
        after = _snapshot(protected)
        result["protectedBefore"] = before
        result["protectedAfter"] = after
        result["productUnchanged"] = before == after
        if before != after:
            result["status"] = "failed"
            result["error"] = "Runtime compilation changed a protected product input/output"
        app.write_json(reports / "compile-result.json", result)
        if before != after:
            raise RuntimeError(result["error"])
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, required=True)
    parser.add_argument("--reports", type=Path, required=True)
    args = parser.parse_args()
    result = compile_runtime(args.core, args.reports)
    print(json.dumps({"status": result["status"], "sourceRevision": result["sourceRevision"],
                      "runtimeSource": result["productionSources"][SOURCES[0]],
                      "zipSource": result["productionSources"]["interop/JavaToolchainZip.ets"],
                      "rawInflaterSource": result["productionSources"]["interop/JavaToolchainRawInflater.ets"],
                      "abcSha256": result["output"]["abcSha256"],
                      "hapSha256": result["output"]["hapSha256"],
                      "productUnchanged": result["productUnchanged"],
                      "deviceExecution": False}, sort_keys=True))


if __name__ == "__main__":
    main()
