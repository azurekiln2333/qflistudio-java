#!/usr/bin/env python3
"""Build and inspect the Java Android toolchain PIE driver on hosted runners.

This module owns only the JNI-free request driver. It consumes repository source
and a preinstalled exact Android NDK. It never installs or downloads an SDK,
modifies the product JDK staging tree, or prepares APK assets. The next stage is
``ci_java_toolchain_assets.py prepare --driver-dir build/toolchain/drivers``.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
from typing import Mapping, Sequence


ROOT = Path(__file__).resolve().parents[1]
NDK_VERSION = "27.0.12077973"
ANDROID_API = 29
DRIVER_NAME = "libqfli_toolchain.so"
SOURCE_DEFAULT = ROOT / "native/toolchain/android/driver.cpp"
OUTPUT_DEFAULT = ROOT / "build/toolchain/drivers"
LOAD_PAGE_SIZE = 16_384

ABIS = ("arm64-v8a", "x86_64")
ABI_TRIPLES = {
    "arm64-v8a": "aarch64-linux-android",
    "x86_64": "x86_64-linux-android",
}
ABI_MACHINES = {"arm64-v8a": 183, "x86_64": 62}

PT_LOAD = 1
PT_DYNAMIC = 2
PT_INTERP = 3
PF_X = 1
PF_W = 2
ET_DYN = 3
DT_NULL = 0
DT_NEEDED = 1
DT_STRTAB = 5
DT_STRSZ = 10
DT_RPATH = 15
DT_RUNPATH = 29

# This JNI-free driver needs only the stable Android C/runtime system libraries.
# In particular libc++_shared, host libc sonames and private framework libraries
# cannot satisfy its dependency gate. This is not a product-JDK allowlist.
ANDROID_SYSTEM_DEPENDENCIES = frozenset({"libc.so", "libdl.so", "libm.so", "liblog.so"})
DT_TEXTREL = 22
DT_FLAGS = 30
DT_FLAGS_1 = 0x6FFFFFFB
DF_TEXTREL = 4
DF_1_PIE = 0x08000000


class DriverBuildError(RuntimeError):
    """The hosted driver build or its independent binary gate failed."""


@dataclass(frozen=True)
class ProgramHeader:
    kind: int
    flags: int
    file_offset: int
    virtual_address: int
    file_size: int
    memory_size: int
    alignment: int


@dataclass(frozen=True)
class DriverElf:
    abi: str
    machine: int
    entry: int
    interpreter: str
    dependencies: tuple[str, ...]
    load_count: int


@dataclass(frozen=True)
class NdkLocation:
    path: Path
    version: str
    clang: Path


def _error(message: str) -> DriverBuildError:
    return DriverBuildError(message)


def _canonical_path(path: Path) -> Path:
    try:
        return path.expanduser().resolve(strict=False)
    except OSError as error:
        raise _error(f"Cannot resolve path {path}") from error


def _require_no_symlink_chain(path: Path) -> None:
    path = Path(os.path.abspath(path))
    for part in (path, *path.parents):
        if part.is_symlink():
            raise _error(f"Symbolic-link source/output path is forbidden: {part}")


def _require_real_file(path: Path, label: str) -> Path:
    _require_no_symlink_chain(path)
    if not path.is_file():
        raise _error(f"{label} is missing or is not a regular file: {path}")
    return path


def _require_real_directory(path: Path, label: str) -> Path:
    if path.is_symlink() or not path.is_dir():
        raise _error(f"{label} is missing or is not a real directory: {path}")
    return path


def _ensure_directory(path: Path, label: str) -> Path:
    _require_no_symlink_chain(path)
    path.mkdir(parents=True, exist_ok=True)
    return _require_real_directory(path, label)


def _read_ndk_revision(path: Path) -> str:
    properties = _require_real_file(path / "source.properties", "NDK source.properties")
    for line in properties.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition("=")
        if separator and key.strip() == "Pkg.Revision":
            return value.strip()
    raise _error(f"NDK source.properties has no Pkg.Revision: {properties}")


def _ndk_candidate_from_sdk(sdk: Path, version: str) -> Path:
    sdk = _canonical_path(sdk)
    if not sdk.is_dir() or sdk.is_symlink():
        raise _error(f"ANDROID_HOME is not a real SDK directory: {sdk}")
    # Never choose a latest/ directory. The requested revision is part of the
    # source contract and must be the directory selected by the SDK layout.
    return _canonical_path(sdk / "ndk" / version)


def resolve_ndk(
    environ: Mapping[str, str] | None = None,
    *,
    version: str = NDK_VERSION,
) -> NdkLocation:
    """Resolve one exact NDK from ANDROID_NDK_HOME or ANDROID_HOME/ndk/version.

    When both variables identify a candidate, both must exist, report the exact
    requested revision, and resolve to the same directory. No latest-NDK scan or
    fallback to another revision is allowed.
    """
    if version != NDK_VERSION:
        raise _error(f"The driver requires the pinned NDK revision {NDK_VERSION}")
    environment = dict(os.environ if environ is None else environ)
    candidates: list[tuple[str, Path]] = []
    ndk_home = environment.get("ANDROID_NDK_HOME", "").strip()
    android_home = environment.get("ANDROID_HOME", "").strip()
    if ndk_home:
        candidates.append(("ANDROID_NDK_HOME", _canonical_path(Path(ndk_home))))
    if android_home:
        candidates.append(("ANDROID_HOME/ndk", _ndk_candidate_from_sdk(Path(android_home), version)))
    if not candidates:
        raise _error("ANDROID_NDK_HOME or ANDROID_HOME is required")

    resolved: list[tuple[str, Path]] = []
    for label, candidate in candidates:
        _require_real_directory(candidate, label)
        actual_version = _read_ndk_revision(candidate)
        if actual_version != version:
            raise _error(
                f"{label} has NDK revision {actual_version!r}; expected {version!r}"
            )
        resolved.append((label, candidate))
    paths = {candidate for _, candidate in resolved}
    if len(paths) != 1:
        details = ", ".join(f"{label}={candidate}" for label, candidate in resolved)
        raise _error(f"NDK environment disagreement: {details}")

    ndk = resolved[0][1]
    llvm = _require_real_directory(ndk / "toolchains" / "llvm", "NDK LLVM directory")
    prebuilt_parent = llvm / "prebuilt"
    _require_real_directory(prebuilt_parent, "NDK LLVM prebuilt root")
    prebuilt = prebuilt_parent / "linux-x86_64"
    _require_real_directory(prebuilt, "Linux NDK LLVM prebuilt directory")
    prebuilt_root = _canonical_path(prebuilt)
    # NDK clang++ is normally a symlink to clang. Preserve this spelling in
    # argv[0]: resolving it would switch the linker driver's default C++ mode.
    clang = prebuilt / "bin" / "clang++"
    try:
        resolved_clang = clang.resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise _error(f"NDK clang++ cannot be resolved: {clang}") from error
    try:
        resolved_clang.relative_to(prebuilt_root)
    except ValueError as error:
        raise _error(
            f"NDK clang++ target escapes the selected prebuilt directory: {clang}"
        ) from error
    if not resolved_clang.is_file() or not os.access(resolved_clang, os.X_OK):
        raise _error(f"NDK clang++ is missing or not executable: {clang}")
    _require_real_directory(prebuilt / "sysroot", "NDK sysroot")
    return NdkLocation(ndk, version, clang)


def driver_output_path(output_root: Path, abi: str) -> Path:
    if abi not in ABIS:
        raise _error(f"Unsupported Android ABI: {abi}")
    root = Path(os.path.abspath(Path(output_root).expanduser()))
    return root / abi / DRIVER_NAME


def compiler_argv(
    compiler: Path,
    *,
    source: Path,
    output: Path,
    abi: str,
) -> list[str]:
    """Return the complete deterministic clang++ invocation for one ABI."""
    if abi not in ABIS:
        raise _error(f"Unsupported Android ABI: {abi}")
    source = _canonical_path(Path(source))
    output = _canonical_path(Path(output))
    compiler = Path(os.path.abspath(Path(compiler).expanduser()))
    target = ABI_TRIPLES[abi] + str(ANDROID_API)
    return [
        str(compiler),
        f"--target={target}",
        "-std=c++17",
        "-stdlib=libc++",
        "-static-libstdc++",
        "-fPIE",
        "-pthread",
        "--no-default-config",
        "-Werror",
        "-Wall",
        "-Wextra",
        "-Wpedantic",
        "-Wl,-z,max-page-size=16384",
        "-Wl,-z,common-page-size=16384",
        "-pie",
        "-o",
        str(output),
        str(source),
    ]


def _u16(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 2 > len(data):
        raise _error("ELF header is truncated")
    return struct.unpack_from("<H", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise _error("ELF header is truncated")
    return struct.unpack_from("<I", data, offset)[0]


def _u64(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 8 > len(data):
        raise _error("ELF header is truncated")
    return struct.unpack_from("<Q", data, offset)[0]


def _checked_end(start: int, size: int, total: int, label: str) -> int:
    end = start + size
    if start < 0 or size < 0 or end < start or end > total:
        raise _error(f"ELF {label} exceeds the file")
    return end


def _parse_program_headers(data: bytes, abi: str) -> tuple[int, int, list[ProgramHeader]]:
    if abi not in ABIS:
        raise _error(f"Unsupported Android ABI: {abi}")
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise _error("Driver is not an ELF file")
    if data[4] != 2 or data[5] != 1 or data[6] != 1:
        raise _error("Driver is not a little-endian ELF64 file")
    if _u16(data, 16) != ET_DYN or _u32(data, 20) != 1:
        raise _error("Driver is not a version-1 ET_DYN position-independent executable")
    machine = _u16(data, 18)
    if machine != ABI_MACHINES[abi]:
        raise _error(f"Driver ELF machine {machine} does not match {abi}")
    entry = _u64(data, 24)
    phoff = _u64(data, 32)
    ehsize = _u16(data, 52)
    phentsize = _u16(data, 54)
    phnum = _u16(data, 56)
    if (ehsize != 64 or phentsize != 56 or not 1 <= phnum < 0xFFFF
            or phoff < ehsize):
        raise _error("Driver ELF program-header table is invalid")
    table_size = phentsize * phnum
    _checked_end(phoff, table_size, len(data), "program-header table")

    headers: list[ProgramHeader] = []
    for index in range(phnum):
        offset = phoff + index * phentsize
        kind = _u32(data, offset)
        flags = _u32(data, offset + 4)
        file_offset = _u64(data, offset + 8)
        virtual_address = _u64(data, offset + 16)
        file_size = _u64(data, offset + 32)
        memory_size = _u64(data, offset + 40)
        alignment = _u64(data, offset + 48)
        _checked_end(file_offset, file_size, len(data), "program segment")
        if memory_size < file_size:
            raise _error("Driver ELF segment memory size is smaller than file size")
        if virtual_address + memory_size >= 1 << 64:
            raise _error("Driver ELF segment virtual address overflows")
        headers.append(ProgramHeader(
            kind, flags, file_offset, virtual_address, file_size, memory_size, alignment,
        ))
    return machine, entry, headers


def _file_offset_for_virtual(
    headers: Sequence[ProgramHeader], virtual_address: int, size: int,
) -> int:
    for header in headers:
        if header.kind != PT_LOAD:
            continue
        segment_end = header.virtual_address + header.file_size
        requested_end = virtual_address + size
        if (virtual_address >= header.virtual_address and requested_end >= virtual_address
                and requested_end <= segment_end):
            return header.file_offset + (virtual_address - header.virtual_address)
    raise _error("ELF virtual address is not backed by a file LOAD segment")


def _dynamic_dependencies(
    data: bytes, headers: Sequence[ProgramHeader],
) -> tuple[str, ...]:
    dynamic = [header for header in headers if header.kind == PT_DYNAMIC]
    if len(dynamic) != 1:
        raise _error("Driver must contain exactly one PT_DYNAMIC segment")
    segment = dynamic[0]
    if _file_offset_for_virtual(headers, segment.virtual_address, segment.file_size) != segment.file_offset:
        raise _error("Driver dynamic table does not match its LOAD mapping")
    if segment.file_size == 0 or segment.file_size % 16 != 0:
        raise _error("Driver PT_DYNAMIC table is invalid")
    dynamic_end = _checked_end(segment.file_offset, segment.file_size, len(data), "dynamic table")
    strtab_address: int | None = None
    strtab_size: int | None = None
    needed_offsets: list[int] = []
    singleton_tags: set[int] = set()
    pie_flag = False
    terminated = False
    for offset in range(segment.file_offset, dynamic_end, 16):
        tag = struct.unpack_from("<q", data, offset)[0]
        value = _u64(data, offset + 8)
        if tag == DT_NULL:
            terminated = True
            break
        if tag in (DT_STRTAB, DT_STRSZ, DT_FLAGS, DT_FLAGS_1):
            if tag in singleton_tags:
                raise _error("Driver has a duplicate dynamic singleton tag")
            singleton_tags.add(tag)
        if tag == DT_NEEDED:
            needed_offsets.append(value)
        elif tag == DT_STRTAB:
            strtab_address = value
        elif tag == DT_STRSZ:
            strtab_size = value
        elif tag == DT_FLAGS_1:
            pie_flag = bool(value & DF_1_PIE)
        elif tag == DT_TEXTREL or (tag == DT_FLAGS and value & DF_TEXTREL):
            raise _error("Driver ELF contains text relocations")
        elif tag in (DT_RPATH, DT_RUNPATH):
            raise _error("Driver may not contain an ELF RPATH or RUNPATH")
    if not terminated or strtab_address is None or strtab_size is None or not needed_offsets:
        raise _error("Driver dynamic table lacks a bounded dependency string table")
    if not pie_flag:
        raise _error("Driver dynamic table lacks DF_1_PIE")
    if strtab_size == 0 or strtab_size > 1024 * 1024:
        raise _error("Driver dependency string table is out of bounds")
    strtab_offset = _file_offset_for_virtual(headers, strtab_address, strtab_size)
    strtab_end = _checked_end(strtab_offset, strtab_size, len(data), "dependency string table")
    strings = data[strtab_offset:strtab_end]
    dependencies: list[str] = []
    for string_offset in needed_offsets:
        if string_offset >= strtab_size:
            raise _error("Driver dependency name is outside its string table")
        end = strings.find(b"\0", string_offset)
        if end < 0:
            raise _error("Driver dependency name is not NUL terminated")
        try:
            name = strings[string_offset:end].decode("ascii")
        except UnicodeDecodeError as error:
            raise _error("Driver dependency name is not ASCII") from error
        if not name or "/" in name or name not in ANDROID_SYSTEM_DEPENDENCIES:
            raise _error(f"Driver has a non-Android dependency: {name!r}")
        if name in dependencies:
            raise _error("Driver has duplicate dynamic dependencies")
        dependencies.append(name)
    return tuple(dependencies)


def inspect_driver_elf(data: bytes, abi: str) -> DriverElf:
    """Validate a real Android PIE and return the facts used by packaging."""
    machine, entry, headers = _parse_program_headers(data, abi)
    loads = [header for header in headers if header.kind == PT_LOAD]
    if not loads:
        raise _error("Driver ELF has no PT_LOAD segment")
    for header in headers:
        if header.flags & PF_W and header.flags & PF_X:
            raise _error("Driver ELF has a writable executable segment")
    for header in loads:
        if header.alignment < LOAD_PAGE_SIZE or header.alignment & (header.alignment - 1):
            raise _error("Driver ELF PT_LOAD alignment is below 16 KiB")
        if (header.file_offset % header.alignment != header.virtual_address % header.alignment
                or header.file_offset % LOAD_PAGE_SIZE
                != header.virtual_address % LOAD_PAGE_SIZE):
            raise _error("Driver ELF PT_LOAD offset/address is not 16 KiB congruent")
    executable_loads = [header for header in loads if header.flags & PF_X]
    if entry == 0 or not any(
        header.virtual_address <= entry < header.virtual_address + header.file_size
        for header in executable_loads
    ):
        raise _error("Driver ELF entry point is not inside executable file content")

    interpreters = [header for header in headers if header.kind == PT_INTERP]
    if len(interpreters) != 1:
        raise _error("Driver PIE must contain exactly one PT_INTERP")
    interpreter = interpreters[0]
    if _file_offset_for_virtual(headers, interpreter.virtual_address, interpreter.file_size) != interpreter.file_offset:
        raise _error("Driver interpreter does not match its LOAD mapping")
    if interpreter.file_size < 2 or interpreter.file_size > 4096:
        raise _error("Driver ELF interpreter segment is invalid")
    interpreter_end = _checked_end(
        interpreter.file_offset, interpreter.file_size, len(data), "interpreter segment",
    )
    raw_interpreter = data[interpreter.file_offset:interpreter_end]
    if not raw_interpreter.endswith(b"\0") or b"\0" in raw_interpreter[:-1]:
        raise _error("Driver ELF interpreter is not one NUL-terminated path")
    try:
        interpreter_name = raw_interpreter[:-1].decode("ascii")
    except UnicodeDecodeError as error:
        raise _error("Driver ELF interpreter is not ASCII") from error
    if interpreter_name != "/system/bin/linker64":
        raise _error(f"Unexpected Android ELF interpreter: {interpreter_name!r}")

    dependencies = _dynamic_dependencies(data, headers)
    return DriverElf(abi, machine, entry, interpreter_name, dependencies, len(loads))


def validate_driver(path: Path, abi: str) -> DriverElf:
    path = Path(path).absolute()
    _require_real_file(path, "Built driver")
    mode = path.stat().st_mode
    if not mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH):
        raise _error(f"Built driver is not executable: {path}")
    return inspect_driver_elf(path.read_bytes(), abi)


def build_one_driver(
    *, ndk: NdkLocation, root: Path, source: Path, output_root: Path, abi: str,
    timeout_seconds: int = 300,
) -> dict[str, object]:
    require_github_actions()
    if sys.platform != "linux":
        raise _error("The Android driver build requires a hosted Linux runner")
    root = _canonical_path(Path(root))
    source = Path(source).absolute()
    output_root = Path(output_root).absolute()
    _require_real_directory(root, "Repository root")
    _require_real_file(source, "Driver source")
    _ensure_directory(output_root, "Driver output root")
    output = driver_output_path(output_root, abi)
    _ensure_directory(output.parent, f"Driver {abi} output directory")

    scratch = Path(tempfile.mkdtemp(prefix=f".{DRIVER_NAME}.{abi}.", dir=output.parent))
    temporary_output = scratch / DRIVER_NAME
    command = compiler_argv(ndk.clang, source=source, output=temporary_output, abi=abi)
    try:
        result = subprocess.run(
            command,
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_seconds,
        )
        if result.returncode != 0:
            diagnostic = (result.stderr or result.stdout or "").strip()
            raise _error(
                f"NDK driver compile failed for {abi} with exit {result.returncode}: "
                f"{diagnostic[-4000:]}"
            )
        validate_driver(temporary_output, abi)
        _require_no_symlink_chain(output)
        os.replace(temporary_output, output)
        # The linker creates this executable mode. Do not chmod a non-executable
        # payload into compliance; validate the final moved bytes and mode again.
        final_facts = validate_driver(output, abi)
        return {
            "abi": abi,
            "path": output.as_posix(),
            "sha256": _sha256_file(output),
            "size": output.stat().st_size,
            "entry": final_facts.entry,
            "interpreter": final_facts.interpreter,
            "dependencies": list(final_facts.dependencies),
            "loadCount": final_facts.load_count,
            "command": command,
        }
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def _sha256_file(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_drivers(
    *, root: Path = ROOT, source: Path = SOURCE_DEFAULT,
    output_root: Path = OUTPUT_DEFAULT, ndk: NdkLocation,
) -> dict[str, object]:
    require_github_actions()
    if sys.platform != "linux":
        raise _error("The Android driver build requires a hosted Linux runner")
    results = [
        build_one_driver(
            ndk=ndk, root=root, source=source, output_root=output_root, abi=abi,
        )
        for abi in ABIS
    ]
    return {
        "schema": 1,
        "ndkVersion": ndk.version,
        "source": _canonical_path(Path(source)).as_posix(),
        "drivers": results,
    }


def require_github_actions() -> None:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise _error("ci_java_toolchain_build.py may run only on GitHub Actions")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build",))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--ndk-version", choices=(NDK_VERSION,), default=NDK_VERSION)
    args = parser.parse_args(argv)
    try:
        require_github_actions()
        root = _canonical_path(args.root)
        source = args.source or root / "native/toolchain/android/driver.cpp"
        output = args.output or root / "build/toolchain/drivers"
        source = source if source.is_absolute() else root / source
        output = output if output.is_absolute() else root / output
        ndk = resolve_ndk(version=args.ndk_version)
        summary = build_drivers(root=root, source=source, output_root=output, ndk=ndk)
        sys.stdout.write(json.dumps(summary, ensure_ascii=False, sort_keys=True) + "\n")
        return 0
    except DriverBuildError as error:
        sys.stderr.write(f"qfli Java toolchain build: {error}\n")
        return 2
    except (OSError, subprocess.SubprocessError) as error:
        sys.stderr.write(f"qfli Java toolchain build: {error}\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
