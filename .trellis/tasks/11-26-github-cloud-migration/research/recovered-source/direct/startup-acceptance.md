# Historical startup white-screen acceptance

Original report date: 2026-10-01. Privacy-reviewed curated derivative,
recovered 2026-11-27 from `build/startup-acceptance.md`.
Original exact bytes remain in private preservation. This is not current CI.

## Historical implementation intent

The original note describes a HarmonyOS native icon/progress surface that
remains while JDK preparation, local data loading and the Flutter Home layout
complete. FlutterPage removes it after the first-frame callback. Android's
light/dark/Android 12+ launch backgrounds match the main product, with the
shared Flutter progress surface retained.

## Attributed historical results

The author reported clean checks for `lib/main.dart` and `test/startup_test.dart`,
19 passing tests including three new startup cases, an ARM64 Android debug
package build/install, and a signed ARM64 HarmonyOS debug package build.
These statements are historical. The held note provides no immutable source
SHA or GitHub run ID for them. Recovery performed no build, test, signing,
installation, image inspection or device action.

## Preserved device limits

Android reached the product Home page. System unresponsiveness and an existing
16 KiB compatibility message obscured the startup recording. A complete cold
launch without white flashes was not established. No HarmonyOS target was
visible, so the native launch screen was not device-verified. This work did
not address the old JDK's 16 KiB memory-page compatibility issue.

Local workstation paths, emulator identities and generated package/log/video/
image inventories are omitted from this derivative. No artifact payload is
included. The old signed-package claim is not current signing clearance or
production-installation evidence. Current validation belongs on GitHub-hosted
runners, with device acceptance kept separate and explicit.
