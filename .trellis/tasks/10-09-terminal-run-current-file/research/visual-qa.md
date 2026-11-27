# Visual QA

## First rendering pass

Command: `flutter test --no-pub .trellis/tasks/10-09-terminal-run-current-file/research/terminal_visual_test.dart`.
Result: four tests passed, no widget exceptions. The script renders the real TerminalPane with isolated test-fixture line streams; it does not insert sample data into the product. Real Java execution is separately verified by java_app_test.dart.

Screenshots are in research/screenshots/round1: desktop-dark (720 x 300), phone-dark and phone-light (360 x 300), short-viewport (360 x 120). Actual pixel images use 2x scale and the bundled Roboto Mono font.

Findings sent to pi:

1. The prompt row remains taller than an output row because of its 32px play IconButton. Remove this redundant inline button and use Enter/IME submission with the same text line height. There must be no visual blank row inserted before the prompt.
2. Flexible + Expanded leaves a large unused part of the row and floats that play button in the middle. Bound the prompt width using the actual pane constraints, then let the input occupy all remaining width.
3. Replace InputChip session pills/checkmarks with compact flat Terminal N/Remote tabs while preserving actions.
4. Ensure online result code 0 also stays silent; the first local/attached-output pass did not yet address that branch.

Re-render after these fixes. Preserve real user output and the last-row prompt in both short and overflowing transcripts.

## Second rendering pass after pi cleanup

The real widget render harness passed all five cases: desktop dark (720 x 300), phone dark/light (360 x 300), short viewport (360 x 120), and a long project directory name (360 x 300). The coordinator opened and inspected all five PNGs.

The prompt now follows output at the same line rhythm, without the former empty gap or play icon. Header labels are flat Terminal N labels. Both themes use one uninterrupted scrollback; the short viewport shows the output tail and following prompt via normal scrolling. Long command echoes wrap naturally and the interactive prompt truncates within its width cap.

Final code review additionally checks that the input consumes the remaining width (a Flexible + Expanded pair can reserve half the row), and that the new session controls retain accessible selection/close actions. Repeat rendering only if a subsequent layout fix changes the widget.

## Final rendering acceptance

Pi regenerated all five PNGs after the final prompt-width and session-control fixes. The coordinator opened and inspected each final image. The transcript remains continuous in dark/light and narrow/wide layouts; short viewports scroll normally; long project names wrap in command echoes and truncate within the interactive prompt cap. Flat tabs are now large enough for their tested keyboard/close actions. No fixed bottom input region or synthetic successful-run banner remains.

The final 22 shared widget tests also assert that the input reaches the usable right edge, session close has an actual hit target of at least 32px, and quiet commands preserve the 500-line history bound.
