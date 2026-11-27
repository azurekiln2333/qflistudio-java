from pathlib import Path

ROOT = Path(r'D:\MyNewProjects\qfli_studio_core')


def once(text, old, new):
    count = text.count(old)
    assert count == 1, f'Expected one replacement, found {count}: {old[:110]!r}'
    return text.replace(old, new)


updates = {}


def read(relative):
    path = ROOT / relative
    raw = path.read_bytes()
    updates[path] = [raw, None]
    return raw.decode('utf-8').replace('\r\n', '\n')


def save(relative, text):
    updates[ROOT / relative][1] = text


terminal_path = 'lib/editor/terminal_pane.dart'
terminal = read(terminal_path)
start = terminal.index('  Widget _buildPromptRow(BuildContext context) {')
end = terminal.index('  /// Renders [command]', start)
terminal = once(terminal, terminal[start:end], r'''  Widget _buildPromptRow(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Focus(
      onKeyEvent: _onKey,
      child: LayoutBuilder(
        builder: (context, constraints) {
          // The prompt takes its natural width up to this cap; the input
          // receives every remaining pixel of the terminal line.
          final promptMaxWidth = constraints.maxWidth * 0.45;
          return Row(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              ConstrainedBox(
                constraints: BoxConstraints(maxWidth: promptMaxWidth),
                child: Text(
                  _prompt,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontFamily: EditorFonts.bundledFamily,
                    fontFamilyFallback: EditorFonts.fallbacks,
                    fontSize: 12.5,
                    height: 1.45,
                    color: scheme.primary,
                  ),
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: TextField(
                  controller: _inputController,
                  enabled: !_running && !_preparing,
                  maxLength: _session.online ? 2000 : null,
                  cursorColor: scheme.primary,
                  style: TextStyle(
                    fontFamily: EditorFonts.bundledFamily,
                    fontFamilyFallback: EditorFonts.fallbacks,
                    fontSize: 12.5,
                    height: 1.45,
                    color: scheme.onSurface,
                  ),
                  decoration: const InputDecoration(
                    isCollapsed: true,
                    border: InputBorder.none,
                    counterText: '',
                    contentPadding: EdgeInsets.zero,
                  ),
                  onSubmitted: (_) => _submit(),
                ),
              ),
            ],
          );
        },
      ),
    );
  }

''')
start = terminal.index('  Widget _buildSessionTab(BuildContext context, ColorScheme scheme, int index) {')
end = terminal.index('\n}\n\nclass _TerminalSession', start)
terminal = once(terminal, terminal[start:end], r'''  Widget _buildSessionTab(BuildContext context, ColorScheme scheme, int index) {
    final session = _sessions[index];
    final selected = index == _selectedSessionIndex;
    final label = session.online ? 'Remote' : 'Terminal ${session.id}';
    final closable = !session.online && _sessions.length > 1 && !_preparing;
    return Material(
      color: selected ? scheme.surfaceContainerHighest : Colors.transparent,
      borderRadius: BorderRadius.circular(4),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Semantics(
            button: true,
            selected: selected,
            enabled: !_preparing,
            child: InkWell(
              onTap: _preparing ? null : () => _selectSession(index),
              canRequestFocus: !_preparing,
              borderRadius: BorderRadius.circular(4),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 8),
                child: SizedBox(
                  height: 36,
                  child: Center(
                    child: Text(
                      label,
                      style: TextStyle(
                        fontFamily: EditorFonts.bundledFamily,
                        fontFamilyFallback: EditorFonts.fallbacks,
                        fontSize: 12.5,
                        color: selected
                            ? scheme.primary
                            : scheme.onSurfaceVariant,
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
          if (closable)
            IconButton(
              tooltip: 'Close $label',
              visualDensity: VisualDensity.compact,
              constraints: const BoxConstraints.tightFor(width: 36, height: 36),
              padding: EdgeInsets.zero,
              onPressed: () => _closeSession(index),
              icon: Icon(
                Icons.close,
                size: 14,
                color: scheme.onSurfaceVariant,
              ),
            ),
        ],
      ),
    );
  }''')
save(terminal_path, terminal)

editor_test_path = 'test/editor_run_test.dart'
editor_test = read(editor_test_path)
editor_test = once(
    editor_test,
    "import 'dart:ui' show SemanticsFlag;",
    "import 'dart:ui' show Tristate;",
)
editor_test = once(
    editor_test,
    '''  tearDown(() {
    StudioProfile.current = previousProfile;
    fixture.dispose();
  });''',
    '''  tearDown(() async {
    StudioProfile.current = previousProfile;
    await fixture.dispose();
  });''',
)
editor_test = once(
    editor_test,
    '''    var node = tester.getSemantics(run);
    expect(node.hasFlag(SemanticsFlag.isButton), isTrue);
    expect(node.hasFlag(SemanticsFlag.isEnabled), isTrue);
    expect(tester.getSize(run), const Size(48, 48));

    final icon = find.descendant(
      of: run,
      matching: find.byIcon(Icons.play_arrow),
    );''',
    '''    final icon = find.descendant(
      of: run,
      matching: find.byIcon(Icons.play_arrow),
    );
    // Tooltip is above the button's semantics boundary. Query the visible
    // icon so these assertions inspect the actual actionable semantics node.
    var node = tester.getSemantics(icon);
    expect(node.flagsCollection.isButton, isTrue);
    expect(node.flagsCollection.isEnabled, Tristate.isTrue);
    expect(tester.getSize(run), const Size(48, 48));''',
)
editor_test = once(
    editor_test,
    '''    node = tester.getSemantics(run);
    expect(node.hasFlag(SemanticsFlag.isButton), isTrue);
    expect(node.hasFlag(SemanticsFlag.hasEnabledState), isTrue);
    expect(node.hasFlag(SemanticsFlag.isEnabled), isFalse);''',
    '''    node = tester.getSemantics(icon);
    expect(node.flagsCollection.isButton, isTrue);
    expect(node.flagsCollection.isEnabled, Tristate.isFalse);''',
)
editor_test = once(
    editor_test,
    '    expect(tester.getSemantics(run).hasFlag(SemanticsFlag.isEnabled), isTrue);',
    '''    expect(
      tester.getSemantics(icon).flagsCollection.isEnabled,
      Tristate.isTrue,
    );''',
)
editor_test = once(
    editor_test,
    '''  void dispose() {
    auth.dispose();
    store.dispose();
    settings.dispose();
    if (directory.existsSync()) directory.deleteSync(recursive: true);
  }''',
    '''  Future<void> dispose() async {
    auth.dispose();
    store.dispose();
    settings.dispose();
    // Editor disposal writes its final tab history asynchronously. Windows
    // can keep that file open briefly; yield to pending I/O and only retry
    // sharing violations. Any other cleanup failure still fails the test.
    for (var attempt = 0; ; attempt++) {
      try {
        if (directory.existsSync()) await directory.delete(recursive: true);
        return;
      } on FileSystemException catch (error) {
        if (error.osError?.errorCode != 32 || attempt >= 9) rethrow;
        await Future<void>.delayed(const Duration(milliseconds: 20));
      }
    }
  }''',
)
save(editor_test_path, editor_test)

terminal_test_path = 'test/terminal_pane_test.dart'
terminal_test = read(terminal_test_path)
terminal_test = once(
    terminal_test,
    "import 'dart:io';",
    "import 'dart:io';\nimport 'dart:ui' show Tristate;",
)
assert terminal_test.count("fixture.prompt + ' java Main'") == 2
terminal_test = terminal_test.replace(
    "fixture.prompt + ' java Main'",
    "'${fixture.prompt} java Main'",
)
terminal_test = once(
    terminal_test,
    "fixture.prompt + ' echo terminal-check'",
    "'${fixture.prompt} echo terminal-check'",
)
test_marker = "  testWidgets('the stop action cancels an attached run and restores input', ("
terminal_test = once(
    terminal_test,
    test_marker,
    r'''  testWidgets('session tabs support keyboard selection and accessible close', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    addTearDown(semantics.dispose);
    await fixture.mount(tester);
    await _newSession(tester);

    final first = find.text('Terminal 1');
    final second = find.text('Terminal 2');
    expect(tester.getSemantics(first).flagsCollection.isButton, isTrue);
    expect(
      tester.getSemantics(first).flagsCollection.isSelected,
      Tristate.isFalse,
    );
    expect(
      tester.getSemantics(second).flagsCollection.isSelected,
      Tristate.isTrue,
    );

    Focus.of(tester.element(first)).requestFocus();
    await tester.pump();
    await tester.sendKeyEvent(LogicalKeyboardKey.enter);
    await tester.pump();
    expect(
      tester.getSemantics(first).flagsCollection.isSelected,
      Tristate.isTrue,
    );

    final close = find.byTooltip('Close Terminal 2');
    expect(tester.getSize(close).width, greaterThanOrEqualTo(32));
    expect(tester.getSize(close).height, greaterThanOrEqualTo(32));
    final closeIcon = find.descendant(
      of: close,
      matching: find.byIcon(Icons.close),
    );
    expect(tester.getSemantics(closeIcon).flagsCollection.isButton, isTrue);
    Focus.of(tester.element(closeIcon)).requestFocus();
    await tester.pump();
    await tester.sendKeyEvent(LogicalKeyboardKey.enter);
    await tester.pumpAndSettle();
    expect(second, findsNothing);
    expect(first, findsOneWidget);
    expect(find.byTooltip('Close Terminal 1'), findsNothing);

    await _newSession(tester);
    await tester.tap(find.byTooltip('Close Terminal 3'));
    await tester.pumpAndSettle();
    expect(find.text('Terminal 3'), findsNothing);
    expect(first, findsOneWidget);
    expect(tester.takeException(), isNull);
  });

''' + test_marker,
)
save(terminal_test_path, terminal_test)

# Compute every replacement first, then verify all baselines before writing.
for path, (original, edited) in updates.items():
    assert edited is not None
    assert path.read_bytes() == original, f'Concurrent edit detected: {path}'
for path, (original, edited) in updates.items():
    newline = '\r\n' if b'\r\n' in original else '\n'
    path.write_bytes(edited.replace('\n', newline).encode('utf-8'))
    print(f'Updated {path}')
