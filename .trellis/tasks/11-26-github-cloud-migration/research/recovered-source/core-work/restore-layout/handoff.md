# Restore editor control layout

Implementation staging only. The root coordinator applies this file to core,
runs formatter/tests, reviews the current core diff, and commits.

## Changed file

- `lib/editor/retained_editor_host.dart`, copied from the current shared core
  working copy (root dispatch identifies baseline commit `89da310`).

## Behavior

- Replace the fixed 92dp bottom padding with Home's current layout contract:
  narrow layout (<900dp) reserves the themed NavigationBar height, falling back
  to Material's documented 80dp; wide layout uses a NavigationRail and reserves
  no bottom navigation height.
- Reserve the standard `kFloatingActionButtonMargin` plus the themed extended
  FAB height (Material3 default 56dp, Material2 default 48dp), with a 12dp gap
  between the creation FAB and restore control. `SafeArea` still supplies system
  insets separately.
- Make the restore TextButton a loose Flexible child. It yields width to the
  session selector on narrow screens, keeping the existing single-line ellipsis
  and 180dp maximum label width.
- Hide the restore control whenever a root PopupRoute (dialog, modal bottom
  sheet, or popup menu) is active or still exiting. The root observer tracks
  popups in a private Set and removes them only when their `completed` Future
  resolves after overlay removal. Nested popups stay blocked until all finish.
  The existing session-selector gate remains in effect.
- Only empty/nonempty popup-set changes notify the controller. Updates coalesce
  in a post-frame callback with `ensureVisualUpdate`; controller disposal and
  observer detachment guard against late route completions/callbacks.
- Session identity, activation, animation, selector placement, focus handling,
  editor APIs and Home itself are unchanged. PopEntry registration remains intact.

## Checks

- Read project retained-editor/frontend/reuse specs before editing.
- Read Home's nested Scaffold/FAB and responsive navigation structure and app
  theme. The app theme does not override navigation height or FAB constraints.
- Read Flutter NavigationBar/FAB source to confirm the default dimensions above.
- Reviewed `git diff --no-index` against current core source: exactly the layout
  padding helper and Flexible wrapper changed in the first pass. The root's real
  integration tests then exposed that the raised control intercepted the New
  Project dialog's Cancel button. The second pass adds modal suppression in the
  same host/controller/observer file; root must rerun that original test.
- No SDK commands, tests, core writes or git commits performed, per ownership.
  The independent test agent owns real-QfliApp layout/interaction coverage.

## Limitations / review notes

- The 900dp breakpoint intentionally mirrors Home's existing layout. No new
  geometry registry or cross-product API is introduced.
- SafeArea behavior for software-keyboard viewInsets was left as-is; this fix
  targets the restore/create FAB collision, not a broader keyboard redesign.
- Additional read-only commands (core HEAD and SafeArea/routes SDK source) could not
  start after the environment permission refresh (`helper_unknown_error: setup
  refresh had errors`). This did not affect staged output or the reviewed diff.
