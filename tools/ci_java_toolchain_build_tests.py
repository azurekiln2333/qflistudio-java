#!/usr/bin/env python3
"""Hosted-only source-level gates for the pinned Java NDK driver builder.

The ELF fixtures below are assembled from ELF64 fields in Python. They do not
invoke a compiler and they are independent of the implementation's byte offsets:
valid and adversarial PT_LOAD/PT_INTERP/PT_DYNAMIC records exercise the public
inspector. GitHub Actions builds the real driver in a separate job step.
"""

from __future__ import annotations

import os
from pathlib import Path
import struct
import tempfile
import unittest

import ci_java_toolchain_build as build


SESSION_ID = '0123456789abcdef0123456789abcdef'
ELF_HEADER_SIZE = 64
PROGRAM_HEADER_SIZE = 56
PT_LOAD = 1
PT_DYNAMIC = 2
PT_INTERP = 3
PF_R = 4
PF_W = 2
PF_X = 1
DT_NULL = 0
DT_NEEDED = 1
DT_STRTAB = 5
DT_STRSZ = 10
PAGE = 16384


def _program_header(kind, flags, file_offset, virtual_address, file_size,
                    memory_size=None, alignment=1):
    if memory_size is None:
        memory_size = file_size
    return struct.pack('<IIQQQQQQ', kind, flags, file_offset, virtual_address,
                       virtual_address, file_size, memory_size, alignment)


def make_elf(abi='x86_64', *, dependency='libc.so', interpreter='/system/bin/linker64',
             load_alignment=PAGE, incongruent_load=False, writable_executable=False,
             entry_outside=False, include_interp=True, dynamic_tags=None):
    """Build one small synthetic Android PIE with a bounded dynamic table."""
    if abi not in build.ABI_MACHINES:
        raise ValueError(abi)
    data = bytearray(0x5000)
    ident = b'\x7fELF' + bytes((2, 1, 1, 0, 0)) + bytes(7)
    entry = 0x800000 if entry_outside else 0x10120
    header = struct.pack(
        '<16sHHIQQQIHHHHHH',
        ident, build.ET_DYN, build.ABI_MACHINES[abi], 1, entry,
        ELF_HEADER_SIZE, 0, 0, ELF_HEADER_SIZE, PROGRAM_HEADER_SIZE, 4,
        0, 0, 0,
    )
    data[:ELF_HEADER_SIZE] = header
    data[0x120] = 0xC3  # x86 RET; the inspector checks the executable range only.

    interp_bytes = interpreter.encode('ascii') + b'\0'
    data[0x200:0x200 + len(interp_bytes)] = interp_bytes
    interp_header = _program_header(
        PT_INTERP, PF_R, 0x200, 0x10200, len(interp_bytes), alignment=1,
    )
    if not include_interp:
        interp_header = _program_header(4, PF_R, 0x200, 0x10200,
                                        len(interp_bytes), alignment=1)

    second_virtual = 0x14001 if incongruent_load else 0x14000
    rwx = PF_R | PF_W | PF_X if writable_executable else PF_R | PF_W
    headers = [
        _program_header(PT_LOAD, PF_R | PF_X, 0, 0x10000, 0x300,
                        alignment=load_alignment),
        interp_header,
        _program_header(PT_LOAD, rwx, 0x4000, second_virtual, 0x100,
                        alignment=PAGE),
        _program_header(PT_DYNAMIC, PF_R | PF_W, 0x4020, 0x14020, 96,
                        alignment=8),
    ]
    for index, value in enumerate(headers):
        start = ELF_HEADER_SIZE + index * PROGRAM_HEADER_SIZE
        data[start:start + PROGRAM_HEADER_SIZE] = value

    dep = dependency.encode('ascii')
    strings = b'\0' + dep + b'\0'
    tags = dynamic_tags if dynamic_tags is not None else [
        (DT_NEEDED, 1),
        (DT_STRTAB, 0x14080),
        (DT_STRSZ, len(strings)),
        (0x6FFFFFFB, 0x08000000),  # DT_FLAGS_1 / DF_1_PIE
        (DT_NULL, 0),
    ]
    if len(tags) * 16 > 96:
        raise ValueError('dynamic fixture does not fit')
    for index, (tag, value) in enumerate(tags):
        offset = 0x4020 + index * 16
        data[offset:offset + 16] = struct.pack('<qQ', tag, value)
    data[0x4080:0x4080 + len(strings)] = strings
    return bytes(data)


def mutate_program_header(data, index, *, field_offset, fmt, value):
    result = bytearray(data)
    offset = ELF_HEADER_SIZE + index * PROGRAM_HEADER_SIZE + field_offset
    struct.pack_into(fmt, result, offset, value)
    return bytes(result)


class HostedOnlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get('GITHUB_ACTIONS') != 'true':
            raise RuntimeError('Run Java NDK build tests on GitHub Actions only')


class CompilerPlanTests(HostedOnlyTests):
    def test_exact_abi_targets_and_output_paths(self):
        compiler = Path('/opt/android-ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/clang++')
        source = Path('/workspace/native/toolchain/android/driver.cpp')
        root = Path('/workspace/build/toolchain/drivers')
        arm = build.compiler_argv(compiler, source=source, output=root / 'arm64-v8a' / build.DRIVER_NAME,
                                  abi='arm64-v8a')
        x64 = build.compiler_argv(compiler, source=source, output=root / 'x86_64' / build.DRIVER_NAME,
                                  abi='x86_64')
        self.assertIn('--target=aarch64-linux-android29', arm)
        self.assertIn('--target=x86_64-linux-android29', x64)
        for command in (arm, x64):
            self.assertIn('-std=c++17', command)
            self.assertIn('-stdlib=libc++', command)
            self.assertIn('-static-libstdc++', command)
            self.assertIn('-fPIE', command)
            self.assertIn('-pie', command)
            self.assertIn('-Werror', command)
            self.assertIn('-Wall', command)
            self.assertIn('-Wextra', command)
            self.assertIn('-Wpedantic', command)
            self.assertIn('-Wl,-z,max-page-size=16384', command)
            self.assertIn('-Wl,-z,common-page-size=16384', command)
            self.assertEqual(command[-1], str(source))
        self.assertEqual(build.driver_output_path(root, 'arm64-v8a'),
                         root / 'arm64-v8a' / build.DRIVER_NAME)
        self.assertEqual(build.driver_output_path(root, 'x86_64'),
                         root / 'x86_64' / build.DRIVER_NAME)

    def test_compiler_rejects_an_unrecognized_abi(self):
        with self.assertRaises(build.DriverBuildError):
            build.compiler_argv(Path('/ndk/clang++'), source=Path('/driver.cpp'),
                                output=Path('/out.so'), abi='armeabi-v7a')
        with self.assertRaises(build.DriverBuildError):
            build.driver_output_path(Path('/out'), 'x86')

    def test_ndk_resolution_requires_an_exact_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ndk = root / 'ndk'
            llvm = ndk / 'toolchains/llvm/prebuilt/linux-x86_64'
            (llvm / 'bin').mkdir(parents=True)
            (llvm / 'sysroot').mkdir()
            (llvm / 'bin/clang++').write_text('hosted fixture', encoding='utf-8')
            (llvm / 'bin/clang++').chmod(0o755)
            (ndk / 'source.properties').write_text(
                'Pkg.Desc = Android NDK\nPkg.Revision = ' + build.NDK_VERSION + '\n',
                encoding='utf-8')
            resolved = build.resolve_ndk({'ANDROID_NDK_HOME': str(ndk)})
            self.assertEqual(resolved.path, ndk.resolve())
            self.assertEqual(resolved.version, build.NDK_VERSION)
            self.assertEqual(resolved.clang, llvm / 'bin/clang++')

            sdk = root / 'sdk'
            sdk_ndk = sdk / 'ndk' / build.NDK_VERSION
            sdk_llvm = sdk_ndk / 'toolchains/llvm/prebuilt/linux-x86_64'
            (sdk_llvm / 'bin').mkdir(parents=True)
            (sdk_llvm / 'sysroot').mkdir()
            (sdk_llvm / 'bin/clang++').write_text('hosted fixture', encoding='utf-8')
            (sdk_llvm / 'bin/clang++').chmod(0o755)
            (sdk_ndk / 'source.properties').write_text(
                'Pkg.Revision = ' + build.NDK_VERSION + '\n', encoding='utf-8')
            from_sdk = build.resolve_ndk({'ANDROID_HOME': str(sdk)})
            self.assertEqual(from_sdk.path, sdk_ndk.resolve())

    def test_ndk_resolution_confines_clang_symlink_and_preserves_spelling(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ndk = root / 'ndk'
            llvm = ndk / 'toolchains/llvm/prebuilt/linux-x86_64'
            (llvm / 'bin').mkdir(parents=True)
            (llvm / 'sysroot').mkdir()
            real_clang = llvm / 'clang++-real'
            real_clang.write_text('hosted fixture', encoding='utf-8')
            real_clang.chmod(0o755)
            clang_spelling = llvm / 'bin/clang++'
            clang_spelling.symlink_to(Path('..') / 'clang++-real')
            (ndk / 'source.properties').write_text(
                'Pkg.Revision = ' + build.NDK_VERSION + '\n', encoding='utf-8')

            resolved = build.resolve_ndk({'ANDROID_NDK_HOME': str(ndk)})
            self.assertEqual(resolved.clang, clang_spelling)
            self.assertEqual(resolved.clang.name, 'clang++')
            command = build.compiler_argv(
                resolved.clang,
                source=root / 'driver.cpp',
                output=root / 'driver.out',
                abi='x86_64',
            )
            self.assertEqual(command[0], str(clang_spelling))

            outside = root / 'outside-clang++'
            outside.write_text('escaped fixture', encoding='utf-8')
            outside.chmod(0o755)
            clang_spelling.unlink()
            clang_spelling.symlink_to(outside)
            with self.assertRaisesRegex(build.DriverBuildError, 'escapes'):
                build.resolve_ndk({'ANDROID_NDK_HOME': str(ndk)})

    def test_ndk_environment_disagreement_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = self._make_fake_ndk(root / 'first')
            second = self._make_fake_ndk(root / 'second')
            sdk = root / 'sdk'
            sdk_ndk = sdk / 'ndk' / build.NDK_VERSION
            sdk_ndk.parent.mkdir(parents=True)
            # Each candidate reports the exact requested version. Different roots
            # must still fail instead of choosing one environment variable.
            import shutil
            shutil.copytree(second, sdk_ndk)
            with self.assertRaisesRegex(build.DriverBuildError, 'disagreement'):
                build.resolve_ndk({'ANDROID_NDK_HOME': str(first),
                                   'ANDROID_HOME': str(sdk)})

    def test_ndk_wrong_version_and_missing_environment_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            ndk = self._make_fake_ndk(Path(directory) / 'ndk', version='27.0.12077972')
            with self.assertRaisesRegex(build.DriverBuildError, 'expected'):
                build.resolve_ndk({'ANDROID_NDK_HOME': str(ndk)})
        with self.assertRaises(build.DriverBuildError):
            build.resolve_ndk({})

    @staticmethod
    def _make_fake_ndk(path, version=build.NDK_VERSION):
        llvm = path / 'toolchains/llvm/prebuilt/linux-x86_64'
        (llvm / 'bin').mkdir(parents=True)
        (llvm / 'sysroot').mkdir()
        (llvm / 'bin/clang++').write_text('hosted fixture', encoding='utf-8')
        (llvm / 'bin/clang++').chmod(0o755)
        (path / 'source.properties').write_text(
            'Pkg.Revision = ' + version + '\n', encoding='utf-8')
        return path


class ElfDriverGateTests(HostedOnlyTests):
    def test_real_pie_shape_for_both_supported_abis(self):
        for abi in build.ABIS:
            with self.subTest(abi=abi):
                facts = build.inspect_driver_elf(make_elf(abi), abi)
                self.assertEqual(facts.abi, abi)
                self.assertEqual(facts.machine, build.ABI_MACHINES[abi])
                self.assertEqual(facts.interpreter, '/system/bin/linker64')
                self.assertEqual(facts.dependencies, ('libc.so',))
                self.assertEqual(facts.load_count, 2)
                self.assertGreater(facts.entry, 0)

    def test_rejects_shared_object_without_interpreter_and_entry(self):
        shared = bytearray(make_elf())
        struct.pack_into('<Q', shared, 24, 0)
        shared[ELF_HEADER_SIZE + PROGRAM_HEADER_SIZE + 0:ELF_HEADER_SIZE + PROGRAM_HEADER_SIZE + 4] = struct.pack('<I', 4)
        with self.assertRaises(build.DriverBuildError):
            build.inspect_driver_elf(bytes(shared), 'x86_64')
        with self.assertRaises(build.DriverBuildError):
            build.inspect_driver_elf(make_elf(include_interp=False), 'x86_64')

    def test_rejects_wrong_machine_and_non_dynamic_elf(self):
        with self.assertRaisesRegex(build.DriverBuildError, 'machine'):
            build.inspect_driver_elf(make_elf('arm64-v8a'), 'x86_64')
        body = bytearray(make_elf())
        struct.pack_into('<H', body, 16, 2)  # ET_EXEC, not PIE ET_DYN
        with self.assertRaises(build.DriverBuildError):
            build.inspect_driver_elf(bytes(body), 'x86_64')

    def test_rejects_missing_or_invalid_entry_point(self):
        with self.assertRaisesRegex(build.DriverBuildError, 'entry point'):
            build.inspect_driver_elf(make_elf(entry_outside=True), 'x86_64')
        with self.assertRaises(build.DriverBuildError):
            build.inspect_driver_elf(make_elf(interpreter='/system/bin/not-linker'), 'x86_64')

    def test_rejects_bad_load_alignment_congruence_and_wx(self):
        fixtures = (
            make_elf(load_alignment=4096),
            make_elf(incongruent_load=True),
            make_elf(writable_executable=True),
        )
        for payload in fixtures:
            with self.subTest(payload=payload[:8]):
                with self.assertRaises(build.DriverBuildError):
                    build.inspect_driver_elf(payload, 'x86_64')

    def test_rejects_non_system_dependency(self):
        with self.assertRaisesRegex(build.DriverBuildError, 'non-Android dependency'):
            build.inspect_driver_elf(make_elf(dependency='libunlisted.so'), 'x86_64')

    def test_rejects_elf_table_and_dynamic_string_bounds(self):
        with self.assertRaises(build.DriverBuildError):
            build.inspect_driver_elf(b'\x7fELF' + bytes(40), 'x86_64')
        bad_offset = make_elf(dynamic_tags=[
            (DT_NEEDED, 0xFFFF), (DT_STRTAB, 0x14080), (DT_STRSZ, 9), (DT_NULL, 0),
        ])
        with self.assertRaises(build.DriverBuildError):
            build.inspect_driver_elf(bad_offset, 'x86_64')
        unterminated = make_elf(dynamic_tags=[
            (DT_NEEDED, 1), (DT_STRTAB, 0x14080), (DT_STRSZ, 9),
            (0x6FFFFFFB, 0x08000000), (21, 0), (21, 0),
        ])
        with self.assertRaises(build.DriverBuildError):
            build.inspect_driver_elf(unterminated, 'x86_64')

    def test_rejects_rpath_and_runpath(self):
        for tag in (build.DT_RPATH, build.DT_RUNPATH):
            with self.subTest(tag=tag):
                payload = make_elf(dynamic_tags=[
                    (DT_NEEDED, 1), (tag, 1), (DT_STRTAB, 0x14080),
                    (DT_STRSZ, 9), (0x6FFFFFFB, 0x08000000), (DT_NULL, 0),
                ])
                with self.assertRaisesRegex(build.DriverBuildError, 'RPATH|RUNPATH'):
                    build.inspect_driver_elf(payload, 'x86_64')


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Run Java NDK build tests on GitHub Actions only')
    unittest.main()
