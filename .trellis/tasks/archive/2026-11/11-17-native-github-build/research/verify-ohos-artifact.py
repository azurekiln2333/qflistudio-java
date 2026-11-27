"""Read-only independent verification of a downloaded OHOS Actions artifact."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
import tarfile
import zipfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def safe(name):
    path = PurePosixPath(name)
    assert not path.is_absolute() and ".." not in path.parts, name
    assert "\\" not in name and ":" not in name, name
    return path.as_posix()


def tar_inventory(data, machine, keep=False):
    hashes, contents, elf_names = {}, {}, []
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        seen = set()
        for member in archive:
            name = safe(member.name)
            assert name not in seen, name
            seen.add(name)
            assert member.isdir() or member.isfile(), name
            if member.isdir():
                continue
            body = archive.extractfile(member).read()
            hashes[name] = sha(body)
            if keep:
                contents[name] = body
            if body.startswith(b"\x7fELF"):
                assert body[4:6] == b"\x02\x01", name
                assert struct.unpack_from("<H", body, 18)[0] == machine, name
                elf_names.append(name)
    return hashes, contents, elf_names


def verify(filename, abi, commit):
    machine = {"arm64-v8a": 183, "x86_64": 62}[abi]
    prefix = f"openjdk-ohos-{abi}"
    image_name, staged_name = f"{prefix}-image.tar.gz", f"{prefix}-staged.tar.gz"
    with zipfile.ZipFile(filename) as outer:
        assert outer.testzip() is None
        assert set(outer.namelist()) == {
            image_name, staged_name, "SHA256SUMS", "provenance.json"
        }
        checks = {}
        for line in outer.read("SHA256SUMS").decode().splitlines():
            digest, name = line.split(maxsplit=1)
            name = name.lstrip("*")
            assert safe(name) == name and name not in checks
            checks[name] = digest
        assert set(checks) == {image_name, staged_name, "provenance.json"}
        for name, digest in checks.items():
            assert sha(outer.read(name)) == digest, name
        provenance = json.loads(outer.read("provenance.json"))
        assert provenance["platform"] == "ohos"
        assert provenance["abi"] == abi and provenance["commit"] == commit
        assert provenance["device_runtime_verified"] is False
        assert provenance["repository"] == "azurekiln2333/qflistudio-java"
        assert provenance["sdk"]["sha256"] == "a315834ac133625efc912bd078f3e2b2550868d04aef1b5aa4f9679c8b3c9d8e"
        image, _, image_elf = tar_inventory(outer.read(image_name), machine)
        staged, contents, staged_elf = tar_inventory(outer.read(staged_name), machine, True)
    for required in ("bin/java", "bin/javac", "bin/jar", "bin/javap", "bin/jshell", "lib/modules", "release"):
        assert required in image, required
    assert not any(n.endswith(".debuginfo") or n == "lib/src.zip" for n in image)
    lib_root = f"native/build/ohos/jniLibs/{abi}/"
    asset_root = "native/build/ohos/assets/"
    manifest_name = f"jdk-{abi}.json"
    zip_name = f"jdk-{abi}.zip"
    manifest = json.loads(contents[asset_root + manifest_name])
    assert manifest["version"] == 1
    assert re.fullmatch(rf"ohos-{re.escape(abi)}-[a-f0-9]{{64}}", manifest["id"])
    expected_libs = {"libqfli_java.so", "libqfli_javac.so"}
    for record in manifest["libraries"]:
        source, library = record["path"], record["library"]
        assert safe(source) == source and PurePosixPath(library).name == library
        assert image[source] == staged[lib_root + library], record
        expected_libs.add(library)
    for tool in ("java", "javac"):
        assert image[f"bin/{tool}"] == staged[lib_root + f"libqfli_{tool}.so"]
    assert {n[len(lib_root):] for n in staged if n.startswith(lib_root)} == expected_libs
    assert len([n for n in staged_elf if n.startswith(lib_root)]) == len(expected_libs)
    with zipfile.ZipFile(io.BytesIO(contents[asset_root + zip_name])) as data_zip:
        assert data_zip.testzip() is None
        assert len(set(data_zip.namelist())) == len(data_zip.namelist())
        assert json.loads(data_zip.read("layout.json")) == manifest
        data_names = set(data_zip.namelist()) - {"layout.json"}
        for name in data_names:
            assert safe(name) == name
            assert sha(data_zip.read(name)) == image[name], name
        expected_data = {
            name for name in image
            if (name.startswith(("conf/", "lib/", "legal/")) or name == "release")
            and not re.search(r"\.so(?:\.[0-9]+)*$|\.debuginfo$", name)
            and PurePosixPath(name).name not in {"src.zip", "jspawnhelper", "jexec"}
        }
        assert data_names == expected_data, (data_names ^ expected_data)
        legal = {name for name in image if name.startswith("legal/")}
        assert legal <= data_names
        for notice in ("legal/qfli-alsa-lib/COPYING", "legal/qfli-libffi/LICENSE", "legal/qfli-build-inputs.json"):
            assert notice in legal, notice
        assert json.loads(data_zip.read("legal/qfli-build-inputs.json")) == provenance["retained_inputs"]
    mirror_libs = f"ohos/entry/libs/{abi}/"
    mirror_assets = "ohos/entry/src/main/resources/rawfile/"
    for library in expected_libs:
        assert staged[lib_root + library] == staged[mirror_libs + library], library
    for asset in (manifest_name, zip_name):
        assert staged[asset_root + asset] == staged[mirror_assets + asset], asset
    expected_staged = {lib_root + n for n in expected_libs} | {mirror_libs + n for n in expected_libs}
    expected_staged |= {root + n for root in (asset_root, mirror_assets) for n in (manifest_name, zip_name)}
    assert set(staged) == expected_staged, (set(staged) ^ expected_staged)
    report = {
        "artifact": str(Path(filename).resolve()), "bytes": Path(filename).stat().st_size,
        "abi": abi, "commit": commit, "image_elf_count": len(image_elf),
        "staged_native_count": len(expected_libs), "legal_files": len(legal),
        "image_files": len(image), "staged_files_including_ohos_copies": len(staged),
        "data_files": len(data_names), "device_runtime_verified": False,
        "verification": "passed",
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    verify(*sys.argv[1:])
