# Debugger cleanup and Unicode entry indexing

On 2026-12-02, Cloud checks run `46816081363` failed the cleanup retry
test before the JVM started. The test's broad `IOOverrides` changed the
result of the real project directory check. Commit `0b0355a` scoped
failure injection to deletion of the debugger's scratch directory. The
test exercises three deletion failures, succeeds on the fourth attempt
and checks the exit code and project ownership on a real filesystem.

Flutter job `143255299471` in run `46821262042` passed the cleanup case.
Its only failed case was the page test for a breakpoint in a Unicode
package. In run `46825369666`, job `143268996750` reported that the
source index found no matching compiled entry class before a pause.
Commit `34172ff` reads package identifier names from the compiler tree
to match the binary class name. The page test exercises the breakpoint,
step, stack, variables, output, and cleanup on the hosted JVM.

During the earlier cleanup investigation, Herdr peer `w6P:p2` reported
running `git diff --check` locally. That command exceeded the cloud-only
validation rule. The acceptance results above come from GitHub Actions.
