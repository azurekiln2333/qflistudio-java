"""Create and read back QFLIJVMX installers on GitHub-hosted runners only."""

import hashlib
import os
from pathlib import Path
import plistlib
import re
import secrets
import shutil
import stat
import time
from types import SimpleNamespace
import zipfile

PRODUCT = 'QFLIJVMX'
PACKAGE = 'qflijvmx'
BINARY = 'qfli_java'
APPLICATION_ID = 'com.azurekiln.qfli.jvmx'
HOMEPAGE = 'https://github.com/azurekiln2333/qflistudio-java'
VC_RUNTIME = ('msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll')


def app_version(pubspec):
    match = re.search(r'(?m)^version:\s*(\d+\.\d+\.\d+)(?:\+(\d+))?\s*$',
                      Path(pubspec).read_text(encoding='utf-8'))
    if not match:
        raise RuntimeError('pubspec.yaml lacks a numeric application version')
    return {'name': match[1], 'build': match[2] or '1'}


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root):
    result = {}
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in sorted(dirs + files):
            path = Path(directory) / name
            key = path.relative_to(root).as_posix()
            if path.is_symlink():
                result[key] = ('link', os.readlink(path))
            elif path.is_file():
                result[key] = ('file', digest(path), bool(path.stat().st_mode & 0o111))
    return result


def same_tree(expected, actual, *, modes=True):
    if not modes:
        expected = {key.lower(): value[:2] for key, value in expected.items()}
        actual = {key.lower(): value[:2] for key, value in actual.items()}
    differences = [key for key in sorted(set(expected) | set(actual))
                   if expected.get(key) != actual.get(key)]
    if differences:
        raise RuntimeError('Installer payload differs: ' + ', '.join(differences[:20]))


def create_ipa(bundle, destination):
    """Preserve Unix executable modes and framework links in Payload/Runner.app."""
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED) as archive:
        for directory, dirs, files in os.walk(bundle, followlinks=False):
            for name in sorted(dirs + files):
                path = Path(directory) / name
                relative = f'Payload/{bundle.name}/{path.relative_to(bundle).as_posix()}'
                if path.is_symlink():
                    info = zipfile.ZipInfo(relative)
                    info.create_system = 3
                    info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    archive.writestr(info, os.readlink(path).encode('utf-8'))
                elif path.is_file():
                    archive.write(path, relative)
    actual = {}
    prefix = f'Payload/{bundle.name}/'
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip():
            raise RuntimeError('IPA archive integrity check failed')
        for info in archive.infolist():
            key = info.filename.removeprefix(prefix)
            mode = info.external_attr >> 16
            if not info.filename.startswith(prefix) or key in actual:
                raise RuntimeError('Unexpected or duplicate IPA payload member')
            if stat.S_ISLNK(mode):
                actual[key] = ('link', archive.read(info).decode('utf-8'))
            else:
                with archive.open(info) as stream:
                    actual[key] = ('file', hashlib.file_digest(stream, 'sha256').hexdigest(),
                                   bool(mode & 0o111))
    same_tree(inventory(bundle), actual)


def ios(job):
    info = plistlib.loads((job.bundle / 'Info.plist').read_bytes())
    if list(job.bundle.rglob('embedded.mobileprovision')):
        raise RuntimeError('Unsigned IPA unexpectedly contains a provisioning profile')
    # Flutter's precompiled frameworks may retain an upstream signature even
    # with --no-codesign. Remove signature data in this disposable cloud bundle;
    # no key or signing identity is read. Recheck the actual load commands.
    magic = {b'\xcf\xfa\xed\xfe', b'\xfe\xed\xfa\xcf',
             b'\xca\xfe\xba\xbe', b'\xbe\xba\xfe\xca',
             b'\xca\xfe\xba\xbf', b'\xbf\xba\xfe\xca'}
    for index, path in enumerate(sorted(job.bundle.rglob('*'))):
        if not path.is_file() or path.is_symlink():
            continue
        with path.open('rb') as stream:
            header = stream.read(4)
        if header not in magic:
            continue
        commands = job.run(['otool', '-l', path], job.reports / f'ios-load-commands-{index}.log')
        if re.search(r'\bcmd\s+LC_CODE_SIGNATURE\b', commands):
            job.run(['codesign', '--remove-signature', path],
                    job.reports / f'ios-remove-signature-{index}.log')
            commands = job.run(['otool', '-l', path],
                               job.reports / f'ios-unsigned-load-commands-{index}.log')
            if re.search(r'\bcmd\s+LC_CODE_SIGNATURE\b', commands):
                raise RuntimeError(f'Unsigned IPA retains a signed Mach-O: {path.name}')
    for signature in sorted(job.bundle.rglob('_CodeSignature'), reverse=True):
        if signature.is_symlink() or not signature.is_dir():
            raise RuntimeError('Unexpected iOS signature metadata path')
        shutil.rmtree(signature)
    destination = job.staging / f'{PACKAGE}-ios-arm64-unsigned.ipa'
    create_ipa(job.bundle, destination)
    return [{'file': destination.name, 'format': 'ipa',
             'verification': 'archive_read_back_payload_matched',
             'bundle_identifier': info.get('CFBundleIdentifier'),
             'installation': 'not_run_requires_signing'}]


def macos(job):
    root = job.work / 'dmg-root'
    root.mkdir()
    job.run(['ditto', job.bundle, root / job.bundle.name], job.reports / 'dmg-copy.log')
    os.symlink('/Applications', root / 'Applications')
    destination = job.staging / f'{PACKAGE}-macos-universal.dmg'
    for attempt in range(1, 4):
        try:
            job.run(['hdiutil', 'create', '-volname', PRODUCT, '-srcfolder', root,
                     '-fs', 'HFS+', '-format', 'UDZO', '-ov', destination],
                    job.reports / f'dmg-create-{attempt}.log', timeout=900)
            break
        except RuntimeError:
            if attempt == 3:
                raise
            time.sleep(5 * attempt)
    job.run(['hdiutil', 'verify', destination], job.reports / 'dmg-verify.log')
    mount = job.work / 'mount'
    mount.mkdir()
    job.run(['hdiutil', 'attach', destination, '-readonly', '-nobrowse', '-noautoopen',
             '-mountpoint', mount], job.reports / 'dmg-attach.log')
    try:
        same_tree(inventory(job.bundle), inventory(mount / job.bundle.name))
        if (not (mount / 'Applications').is_symlink()
                or os.readlink(mount / 'Applications') != '/Applications'):
            raise RuntimeError('DMG lacks the correct Applications link')
        job.run(['codesign', '--verify', '--deep', '--strict', mount / job.bundle.name],
                job.reports / 'dmg-signature.log')
    finally:
        job.run(['hdiutil', 'detach', mount], job.reports / 'dmg-detach.log')
    return [{'file': destination.name, 'format': 'dmg',
             'verification': 'image_verified_readonly_payload_matched_signature_checked',
             'installation': 'not_run_not_notarized'}]


def linux(job):
    payload = job.work / 'deb-root'
    shutil.copytree(job.bundle, payload / 'opt' / PACKAGE, symlinks=True)
    launcher = payload / 'usr/bin' / PACKAGE
    launcher.parent.mkdir(parents=True)
    launcher.write_text(f'#!/bin/sh\nexec /opt/{PACKAGE}/{BINARY} "$@"\n', encoding='utf-8')
    launcher.chmod(0o755)
    desktop = payload / f'usr/share/applications/{APPLICATION_ID}.desktop'
    desktop.parent.mkdir(parents=True)
    desktop.write_text(f'[Desktop Entry]\nType=Application\nName={PRODUCT}\n'
                       f'Exec=/usr/bin/{PACKAGE}\nIcon={APPLICATION_ID}\n'
                       'Terminal=false\nCategories=Development;IDE;\n', encoding='utf-8')
    icon = payload / f'usr/share/icons/hicolor/256x256/apps/{APPLICATION_ID}.png'
    icon.parent.mkdir(parents=True)
    shutil.copy2(job.root / 'macos/Runner/Assets.xcassets/AppIcon.appiconset/app_icon_256.png', icon)
    notice = payload / f'usr/share/doc/{PACKAGE}/copyright'
    notice.parent.mkdir(parents=True)
    shutil.copy2(job.root / 'LICENSE', notice)
    expected = inventory(payload)
    versions = []
    for path in job.bundle.rglob('*'):
        if path.is_file() and not path.is_symlink():
            data = path.read_bytes()
            if data.startswith(b'\x7fELF'):
                versions += [tuple(map(int, match)) for match in
                             re.findall(rb'GLIBC_(\d+)\.(\d+)', data)]
    if not versions:
        raise RuntimeError('Cannot establish Linux glibc requirement')
    floor = '.'.join(map(str, max(versions)))
    control = payload / 'DEBIAN/control'
    control.parent.mkdir(mode=0o755)
    size = sum(path.stat().st_size for path in payload.rglob('*') if path.is_file())
    control.write_text(
        f'Package: {PACKAGE}\nVersion: {job.version["name"]}-{job.version["build"]}\n'
        'Architecture: amd64\nMaintainer: AzureKiln\nSection: devel\nPriority: optional\n'
        f'Installed-Size: {(size + 1023) // 1024}\nHomepage: {HOMEPAGE}\n'
        f'Depends: libc6 (>= {floor}), libgtk-3-0t64 | libgtk-3-0, libstdc++6, libsecret-1-0\n'
        'Recommends: default-jdk\nDescription: QFLIJVMX Java development environment\n'
        ' Requires a host JDK to compile and run Java programs.\n', encoding='utf-8')
    control.chmod(0o644)
    destination = job.staging / f'{PACKAGE}-linux-x64.deb'
    job.run(['dpkg-deb', '--build', '--root-owner-group', '-Zxz', payload, destination],
            job.reports / 'deb-build.log', timeout=1800)
    job.run(['dpkg-deb', '--info', destination], job.reports / 'deb-info.log')
    extracted = job.work / 'deb-extract'
    job.run(['dpkg-deb', '--extract', destination, extracted], job.reports / 'deb-extract.log')
    same_tree(expected, inventory(extracted))
    return [{'file': destination.name, 'format': 'deb',
             'verification': 'package_extracted_payload_matched',
             'glibc_floor': floor, 'installation': 'not_run'}]


def program_files():
    roots = [os.environ.get('ProgramFiles(x86)'), os.environ.get('ProgramFiles')]
    if os.environ.get('SystemDrive'):
        roots += [os.environ['SystemDrive'] + '\\Program Files (x86)',
                  os.environ['SystemDrive'] + '\\Program Files']
    return [Path(item) for item in dict.fromkeys(roots) if item]


def prepare_windows_runtime(bundle):
    """Put the redistributable in both the portable ZIP and the installed payload."""
    sources = [path for root in program_files() for path in
               (root / 'Microsoft Visual Studio').glob('*/*/VC/Redist/MSVC/*/x64/Microsoft.VC*.CRT')
               if all((path / name).is_file() for name in VC_RUNTIME)]
    # Use the explicitly redistributable VS payload, not arbitrary System32
    # copies whose redistribution provenance is not established by this recipe.
    if not sources:
        raise RuntimeError('The runner lacks the Visual C++ x64 runtime redistributable')
    source = max(sources, key=lambda path: tuple(
        int(part) for part in path.parents[1].name.split('.') if part.isdigit()))
    for name in VC_RUNTIME:
        if not (bundle / name).exists():
            shutil.copy2(source / name, bundle / name)
    return {name: digest(bundle / name) for name in VC_RUNTIME}


def emit_windows_installer_diagnostics(reports, redact):
    """Expose only the two known Inno logs through the shared redactor."""
    for name in ('inno-run.log', 'inno-install.log'):
        path = Path(reports) / name
        if not path.is_file():
            print(f'Windows installer diagnostic unavailable: {name}', flush=True)
            continue
        data = path.read_bytes()
        if data.startswith((b'\xff\xfe', b'\xfe\xff')):
            body = data.decode('utf-16', errors='replace')
        else:
            try:
                body = data.decode('utf-8-sig')
            except UnicodeDecodeError:
                body = data.decode('cp1252', errors='replace')
        body = redact(body)
        # The /LOG sidecar is written by Inno, not the command runner. Sanitize
        # the retained report too, before exposing the complete decoded text.
        path.write_text(body, encoding='utf-8')
        token = 'qfli-inno-' + secrets.token_hex(16)
        print('::group::Windows installer diagnostic ' + name, flush=True)
        print('::stop-commands::' + token, flush=True)
        try:
            print(f'WINDOWS_INSTALL_DIAGNOSTIC_BEGIN {name}', flush=True)
            print(body, end='' if body.endswith('\n') else '\n', flush=True)
            print(f'WINDOWS_INSTALL_DIAGNOSTIC_END {name}', flush=True)
        finally:
            print('::' + token + '::', flush=True)
            print('::endgroup::', flush=True)


def windows(job):
    compilers = [root / 'Inno Setup 6/ISCC.exe' for root in program_files()]
    if shutil.which('ISCC'):
        compilers.append(Path(shutil.which('ISCC')))
    compiler = next((path for path in compilers if path.is_file()), None)
    if compiler is None:
        raise RuntimeError('Inno Setup 6 is unavailable on the hosted Windows runner')
    base = f'{PACKAGE}-windows-x64-setup'
    for path in (job.bundle, job.staging, job.root):
        if any(char in str(path) for char in ('"', '\r', '\n', '{')):
            raise RuntimeError('Unsupported installer source path')
    script = job.work / 'installer.iss'
    script.write_text('\n'.join([
        '[Setup]', 'AppId={{D84B0FAC-69F1-4D39-972D-E72283013280}',
        f'AppName={PRODUCT}', f'AppVersion={job.version["name"]}', 'AppPublisher=AzureKiln',
        f'DefaultDirName={{localappdata}}\\Programs\\{PRODUCT}',
        'PrivilegesRequired=lowest', 'ArchitecturesAllowed=x64compatible',
        'ArchitecturesInstallIn64BitMode=x64compatible', 'DisableProgramGroupPage=yes',
        f'OutputDir={job.staging}', f'OutputBaseFilename={base}',
        f'LicenseFile={job.root / "LICENSE"}', 'Compression=lzma2', 'SolidCompression=yes',
        f'UninstallDisplayIcon={{app}}\\{BINARY}.exe', '', '[Files]',
        f'Source: "{job.bundle}\\*"; DestDir: "{{app}}"; '
        'Flags: ignoreversion recursesubdirs createallsubdirs', '', '[Icons]',
        f'Name: "{{autoprograms}}\\{PRODUCT}"; Filename: "{{app}}\\{BINARY}.exe"', ''
    ]), encoding='utf-8-sig')
    job.run([compiler, script], job.reports / 'inno-compile.log', timeout=1800)
    destination = job.staging / (base + '.exe')
    installed = job.work / 'installed'
    flags = ['/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-']
    try:
        job.run([destination, *flags, f'/DIR={installed}',
                 f'/LOG={job.reports / "inno-install.log"}'],
                job.reports / 'inno-run.log', timeout=900)
    except Exception:
        try:
            emit_windows_installer_diagnostics(job.reports, job.redact)
        except Exception:
            # Diagnostics must never replace the original installer failure.
            print('Windows installer diagnostics could not be emitted.', flush=True)
        raise
    try:
        actual = {name: value for name, value in inventory(installed).items()
                  if not re.fullmatch(r'unins\d{3}\.(exe|dat|msg)', name, re.I)}
        same_tree(inventory(job.bundle), actual, modes=False)
    finally:
        job.run([installed / 'unins000.exe', *flags], job.reports / 'inno-uninstall.log', timeout=900)
    for attempt in range(121):
        remaining = [path for path in installed.rglob('*') if path.is_file()]
        if not remaining:
            break
        if attempt == 120:
            raise RuntimeError('Windows uninstaller left files in the cloud scratch directory')
        time.sleep(1)
    return [{'file': destination.name, 'format': 'exe',
             'verification': 'cloud_silent_install_payload_matched_and_removed',
             'installation': 'cloud_install_uninstall_verified_gui_not_launched'}]


def create(*, platform, arch, bundle, staging, reports, work, version, run, root, redact):
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Installer creation is allowed only on GitHub Actions')
    job = SimpleNamespace(platform=platform, arch=arch, bundle=Path(bundle), staging=Path(staging),
                          reports=Path(reports), work=Path(work), version=version,
                          run=run, root=Path(root), redact=redact)
    result = {'ios': ios, 'macos': macos, 'linux': linux, 'windows': windows}[platform](job)
    for item in result:
        path = job.staging / item['file']
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError(f'Installer output missing: {path.name}')
    return result
