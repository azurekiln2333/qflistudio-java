from pathlib import Path

test = Path('<historical-core-root>/test/retained_editor_test.dart')
text = test.read_text(encoding='utf-8')
text = text.replace('await tester.pumpAndSettle();', 'await _pumpFrames(tester);')
text = text.replace('''  await tester.ensureVisible(item);
  await tester.tap(item);''', '''  await tester.ensureVisible(item);
  await _pumpFrames(tester);
  await tester.tap(item);''')
text = text.replace('''  await tester.pump(const Duration(milliseconds: 200));
  final item''', '''  await _pumpFrames(tester);
  final item''')
text = text.replace('''  await tester.pump(const Duration(milliseconds: 250));
}

Future<void> _pumpIoUntil''', '''  await _pumpFrames(tester);
}

Future<void> _pumpFrames(WidgetTester tester) async {
  // Advance bounded frames: running processes and real-I/O loaders may keep
  // scheduling frames, so global pumpAndSettle is not a completion signal.
  for (var frame = 0; frame < 20; frame++) {
    await tester.pump(const Duration(milliseconds: 30));
  }
}

Future<void> _pumpIoUntil''')
anchor = '''      final alphaState = tester.state(find.byType(EditorPage));
      final alpha = _editor(tester);'''
assert text.count(anchor) == 1
text = text.replace(anchor, anchor + '''
      final alphaMessenger = ScaffoldMessenger.of(
        tester.element(find.byType(EditorPage)),
      );
      final homeMessenger = ScaffoldMessenger.of(
        tester.element(find.byType(NavigationRail, skipOffstage: false)),
      );
      expect(alphaMessenger, isNot(same(homeMessenger)));''')
anchor = '''      final beta = _editor(tester);
      beta.current!.controller.text = '// beta unsaved';'''
assert text.count(anchor) == 1
text = text.replace(anchor, '''      final beta = _editor(tester);
      final betaMessenger = ScaffoldMessenger.of(
        tester.element(find.byType(EditorPage)),
      );
      expect(betaMessenger, isNot(same(alphaMessenger)));
      expect(betaMessenger, isNot(same(homeMessenger)));
      alphaMessenger.showSnackBar(
        const SnackBar(content: Text('Alpha-only message')),
      );
      betaMessenger.showSnackBar(
        const SnackBar(content: Text('Beta-only message')),
      );
      await tester.pump();
      expect(find.text('Alpha-only message'), findsNothing);
      expect(find.text('Beta-only message'), findsOneWidget);
      beta.current!.controller.text = '// beta unsaved';''')
test.write_text(text, encoding='utf-8')
print('Updated bounded route pumps and session message isolation assertions.')
