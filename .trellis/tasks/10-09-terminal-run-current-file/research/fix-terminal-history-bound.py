from pathlib import Path

root = Path(r'D:\MyNewProjects\qfli_studio_core')
updates = {}

def edit(relative, old, new):
    path = root / relative
    original = path.read_bytes()
    text = original.decode('utf-8').replace('\r\n', '\n')
    assert text.count(old) == 1, f'Expected exactly one target in {path}'
    updates[path] = (original, text.replace(old, new))

edit(
    'lib/editor/terminal_pane.dart',
    r'''      _outputLines.add(
        _TermLine(text: '$_prompt $trimmed', kind: _LineKind.command),
      );''',
    r'''      _append(
        _TermLine(text: '$_prompt $trimmed', kind: _LineKind.command),
        session,
      );''',
)

marker = "  testWidgets('local command failures show the nonzero status', ("
edit(
    'test/terminal_pane_test.dart',
    marker,
    r'''  testWidgets('a quiet successful command still bounds the transcript', (
    tester,
  ) async {
    await fixture.mount(tester);
    for (var index = 0; index < 500; index++) {
      fixture.pane.appendSystem('history $index');
    }
    await tester.pumpAndSettle();
    final command = Platform.isWindows ? 'rem quiet-history-check' : ':';
    await tester.enterText(find.byType(TextField), command);
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await _pumpIoUntil(tester, () => !fixture.pane.busy);
    await tester.pumpAndSettle();

    final transcript = find.byType(ListView);
    tester.widget<ListView>(transcript).controller!.jumpTo(0);
    await tester.pump();

    expect(_line('history 0'), findsNothing);
    expect(_line('history 1'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

''' + marker,
)

for path, (original, text) in updates.items():
    assert path.read_bytes() == original, f'Concurrent edit: {path}'
for path, (original, text) in updates.items():
    newline = '\r\n' if b'\r\n' in original else '\n'
    path.write_bytes(text.replace('\n', newline).encode('utf-8'))
    print(f'Updated {path}')
