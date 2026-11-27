# Retained native build inputs

Created on 2026-11-17 for the `native-build-inputs-v1` GitHub release.
The parent session owns publication. This agent did not publish or commit files.

## Implementation

- `native/openjdk/ci/create-input-bundle.py` verifies the original dependency
  locks, downloads corresponding source archives, and creates deterministic archives.
- `native/openjdk/ci/inputs.lock.json` records the release URLs and archive hashes.
- Existing Android package locks and original package bytes remain unchanged.

The script reads package source URLs and SHA-256 values from recipes in the exact
Termux commit `d0f94da1e578a0c9550a84d408bc8ed0003882ec`. It does not execute recipes.
It refuses a source recipe whose version differs from a locked binary package.
Source archives are read in memory for license notices and are not extracted.

## Release assets

Files are under `D:/MyNewProjects/qfli_java-native-ci/build/native-ci-inputs/`.

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `native-build-dependencies-v1.tar.gz` | 16949166 | `5f02dacca50cb6d849f7b9707f64d03351463e3d4fea79ec05005b709f438116` |
| `native-build-sources-v1.tar.gz` | 27284594 | `6bae567082d27b84c73ec9c149e31f6a03f98dc69782c6acb5c3d1b69bed3369` |

Also publish `SHA256SUMS` and `input-provenance.json` from the same directory.
`inputs.lock.json` is a generated copy of the tracked manifest, not a required
release asset. The `downloads/` directory is only a regeneration cache.

## Dependency archive layout

The archive contains all 19 original `.deb` files at its root. Existing recipes
can consume them after extraction directly into their download cache. It also
contains the original package hashes, provenance, and a README.

Source license notices for all ten packages are under `licenses/PACKAGE/`.
This includes `licenses/alsa-lib/COPYING`, `licenses/libiconv/COPYING` and
`licenses/libiconv/COPYING.LIB`. Copy `licenses/` into the runtime image's
`legal/qfli-termux/` before staging. The workflow implementation agent has this
contract. Complete original `.deb` archives preserve any additional embedded
notices and package metadata.

## Source archive layout

The source archive contains:

- `termux-packages/termux-packages-COMMIT.tar.gz`: complete upstream repository,
  including recipes, patches, helper scripts and licenses.
- `upstream/`: eight corresponding source archives for cups, fontconfig,
  alsa-lib, libandroid-shmem, libiconv, libx11, xorgproto and libxrender.
- `input-provenance.json`, `SHA256SUMS` and `README.txt`.

The other two package sources, libandroid-spawn and libandroid-sysv-semaphore,
are included directly in the Termux repository's package directories.
Every downloaded external source was verified against the corresponding recipe
SHA-256. The complete Termux archive has SHA-256
`e5e3d53f6fe85040d1bd18298ae325df35b74fa0801be8d0d36b89ec0973deae`.

## Regeneration and checks

```powershell
python native/openjdk/ci/create-input-bundle.py `
  --cache D:/MyNewProjects/qfli_java/build --write-lock
```

Checks passed:

- Python AST parsing.
- Two consecutive builds produced identical archive hashes.
- All 19 packaged `.deb` hashes matched the original locks.
- All ten package source-license directories exist.
- Required ALSA and libiconv notices exist in the dependency archive.
- Source archive contains eight upstream archives and the complete Termux archive.
- Both archives contain only safe relative regular-file paths.
- A deliberately invalid cached package was rejected before any downloads.

No source files or package assets were added to Git. Generated archives are
inside the existing ignored `build/` tree. Publication availability and cloud
consumption remain parent-session checks.
