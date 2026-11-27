import 'dart:async';
import 'dart:io';
import 'dart:ui' show Tristate;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:qfli_studio_core/editor/terminal_pane.dart';
import 'package:qfli_studio_core/store/auth_store.dart';

void main() {
  late _TerminalFixture fixture;

  setUp(() => fixture = _TerminalFixture());
  tearDown(() => fixture.dispose());

  testWidgets('empty prompt begins at the top of the terminal scrollback', (
    tester,
  ) async {
    await fixture.mount(tester);
    final transcript = find.byType(ListView);
    final prompt = find.byType(TextField);

    expect(find.ancestor(of: prompt, matching: transcript), findsOneWidget);
    expect(
      tester.getTopLeft(prompt).dy - tester.getTopLeft(transcript).dy,
      inInclusiveRange(6, 12),
    );
    expect(find.byIcon(Icons.play_arrow), findsNothing);
    expect(find.text('Terminal 1'), findsOneWidget);
  });

  testWidgets('success preserves stdout and returns the next prompt silently', (
    tester,
  ) async {
    await fixture.mount(tester);
    const output = ['Hello', '用户输出：（运行结束，退出码 0）(JDK)'];

    final code = fixture.pane.attachOutput(
      title: 'java Main',
      stdout: Stream.fromIterable(output),
      stderr: const Stream.empty(),
      exitCode: Future.value(0),
    );
    await tester.pump();
    expect(await code, 0);
    await tester.pumpAndSettle();

    expect(_transcript(tester), ['${fixture.prompt} java Main', ...output]);
    final lastOutput = _line(output.last);
    final prompt = find.byType(TextField);
    expect(prompt, findsOneWidget);
    expect(
      tester.getTopLeft(prompt).dy - tester.getBottomLeft(lastOutput).dy,
      inInclusiveRange(0, 6),
    );
    expect(
      tester.getBottomRight(prompt).dx,
      closeTo(tester.getBottomRight(find.byType(ListView)).dx - 12, 1),
    );
  });

  testWidgets('preparation and running hide the prompt until streams drain', (
    tester,
  ) async {
    await fixture.mount(tester);
    fixture.pane.beginPreparation();
    await tester.pump();
    expect(fixture.pane.busy, isTrue);
    expect(find.byType(TextField), findsNothing);
    expect(_transcript(tester), isEmpty);

    fixture.pane.finishPreparation();
    final stdout = StreamController<String>();
    final stderr = StreamController<String>();
    final exit = Completer<int>();
    final code = fixture.pane.attachOutput(
      title: 'java Main',
      stdout: stdout.stream,
      stderr: stderr.stream,
      exitCode: exit.future,
    );
    stdout.add('first line');
    exit.complete(0);
    await tester.pump();
    expect(find.byType(TextField), findsNothing);
    expect(fixture.pane.busy, isTrue);

    stdout.add('last buffered line');
    await stdout.close();
    await stderr.close();
    await tester.pump();
    expect(await code, 0);
    await tester.pumpAndSettle();

    expect(_line('last buffered line'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);
    expect(fixture.pane.busy, isFalse);
    expect(_transcript(tester), [
      '${fixture.prompt} java Main',
      'first line',
      'last buffered line',
    ]);
  });

  for (final code in [7, 127]) {
    testWidgets('nonzero exit $code preserves diagnostics and its integer', (
      tester,
    ) async {
      await fixture.mount(tester);
      final result = fixture.pane.attachOutput(
        title: 'javac Main.java',
        stdout: Stream.value('compiler output'),
        stderr: Stream.value('Main.java:2: error: missing symbol'),
        exitCode: Future.value(code),
      );
      await tester.pump();
      expect(await result, code);
      await tester.pumpAndSettle();

      expect(_line('compiler output'), findsOneWidget);
      expect(_line('Main.java:2: error: missing symbol'), findsOneWidget);
      expect(_line('exit code $code'), findsOneWidget);
      expect(find.byType(TextField), findsOneWidget);
    });
  }

  testWidgets('long output and the prompt scroll together in a short pane', (
    tester,
  ) async {
    await fixture.mount(tester, size: const Size(360, 160));
    final result = fixture.pane.attachOutput(
      title: 'java Main',
      stdout: Stream.fromIterable(
        List.generate(80, (index) => 'output line $index'),
      ),
      stderr: const Stream.empty(),
      exitCode: Future.value(0),
    );
    await tester.pump();
    await result;
    await tester.pumpAndSettle();
    final transcript = find.byType(ListView);
    final controller = tester.widget<ListView>(transcript).controller!;
    expect(controller.position.maxScrollExtent, greaterThan(0));
    expect(find.byType(TextField), findsOneWidget);
    expect(
      tester.getBottomRight(find.byType(TextField)).dy,
      lessThanOrEqualTo(tester.getBottomRight(transcript).dy + 1),
    );

    controller.jumpTo(0);
    await tester.pump();
    expect(_line('output line 0'), findsOneWidget);
    expect(find.byType(TextField), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('stream output and exit status stay with their source session', (
    tester,
  ) async {
    await fixture.mount(tester);
    final stdout = StreamController<String>();
    final stderr = StreamController<String>();
    final exit = Completer<int>();
    final result = fixture.pane.attachOutput(
      title: 'java Main',
      stdout: stdout.stream,
      stderr: stderr.stream,
      exitCode: exit.future,
    );
    await tester.pump();
    await _newSession(tester);
    expect(find.text('Terminal 2'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);

    stdout.add('only the first session');
    stderr.add('first session diagnostic');
    await stdout.close();
    await stderr.close();
    exit.complete(9);
    await tester.pump();
    expect(await result, 9);
    await tester.pumpAndSettle();
    expect(_transcript(tester), isEmpty);

    await tester.tap(find.text('Terminal 1'));
    await tester.pumpAndSettle();
    expect(_line('only the first session'), findsOneWidget);
    expect(_line('first session diagnostic'), findsOneWidget);
    expect(_line('exit code 9'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);
  });

  testWidgets('session tabs support keyboard selection and accessible close', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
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
    semantics.dispose();
  });

  testWidgets('the stop action cancels an attached run and restores input', (
    tester,
  ) async {
    await fixture.mount(tester);
    final stdout = StreamController<String>();
    final stderr = StreamController<String>();
    final exit = Completer<int>();
    var cancellations = 0;
    final result = fixture.pane.attachOutput(
      title: 'java Main',
      stdout: stdout.stream,
      stderr: stderr.stream,
      exitCode: exit.future,
      cancel: () async {
        cancellations++;
        await stdout.close();
        await stderr.close();
        exit.complete(137);
      },
    );
    await tester.pump();

    await tester.tap(find.byTooltip('停止'));
    await tester.pump();
    expect(await result, 137);
    await tester.pumpAndSettle();

    expect(cancellations, 1);
    expect(_line('exit code 137'), findsOneWidget);
    expect(find.byTooltip('停止'), findsNothing);
    expect(find.byType(TextField), findsOneWidget);
  });

  testWidgets('Enter executes a command and history stays with its session', (
    tester,
  ) async {
    await fixture.mount(tester);
    final prompt = find.byType(TextField);
    await tester.enterText(prompt, 'echo terminal-check');
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await _pumpIoUntil(
      tester,
      () => !fixture.pane.busy && _line('terminal-check').evaluate().isNotEmpty,
    );

    expect(_transcript(tester), [
      '${fixture.prompt} echo terminal-check',
      'terminal-check',
    ]);
    await tester.tap(prompt);
    await tester.sendKeyEvent(LogicalKeyboardKey.arrowUp);
    expect(
      tester.widget<TextField>(prompt).controller!.text,
      'echo terminal-check',
    );
    await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
    expect(tester.widget<TextField>(prompt).controller!.text, isEmpty);

    await tester.enterText(prompt, 'first session draft');
    await _newSession(tester);
    expect(tester.widget<TextField>(prompt).controller!.text, isEmpty);
    await tester.enterText(prompt, 'second session draft');
    await tester.tap(find.text('Terminal 1'));
    await tester.pump();
    expect(
      tester.widget<TextField>(prompt).controller!.text,
      'first session draft',
    );
    await tester.tap(prompt);
    await tester.sendKeyEvent(LogicalKeyboardKey.arrowUp);
    expect(
      tester.widget<TextField>(prompt).controller!.text,
      'echo terminal-check',
    );
    await tester.tap(find.text('Terminal 2'));
    await tester.pump();
    expect(
      tester.widget<TextField>(prompt).controller!.text,
      'second session draft',
    );
  });

  testWidgets('a quiet successful command still bounds the transcript', (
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

  testWidgets('local command failures show the nonzero status', (tester) async {
    await fixture.mount(tester);
    final command = Platform.isWindows ? 'exit /b 6' : 'exit 6';
    await tester.enterText(find.byType(TextField), command);
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await _pumpIoUntil(
      tester,
      () => !fixture.pane.busy && _line('exit code 6').evaluate().isNotEmpty,
    );

    expect(_line('exit code 6'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}

Finder _line(String text) => find.byWidgetPredicate(
  (widget) => widget is SelectableText && widget.data == text,
);

List<String> _transcript(WidgetTester tester) => tester
    .widgetList<SelectableText>(find.byType(SelectableText))
    .map((widget) => widget.data!)
    .toList();

Future<void> _newSession(WidgetTester tester) async {
  await tester.tap(find.byTooltip('终端操作'));
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 300));
  await tester.tap(
    find.byWidgetPredicate(
      (widget) => widget is PopupMenuItem<String> && widget.value == 'new',
    ),
  );
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 300));
}

class _TerminalFixture {
  final directory = Directory.systemTemp.createTempSync('qfli_terminal_');
  final auth = AuthStore();
  final key = GlobalKey<TerminalPaneState>();

  TerminalPaneState get pane => key.currentState!;
  String get prompt {
    final name = p.basename(directory.path);
    return Platform.isWindows ? '$name>' : '$name\$';
  }

  Future<void> mount(
    WidgetTester tester, {
    Size size = const Size(600, 300),
  }) async {
    addTearDown(() async {
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 20)),
      );
    });
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Align(
            alignment: Alignment.topLeft,
            child: SizedBox.fromSize(
              size: size,
              child: TerminalPane(
                key: key,
                workingDirectory: directory.path,
                auth: auth,
                onlineEnabled: false,
              ),
            ),
          ),
        ),
      ),
    );
    await tester.pump();
  }

  void dispose() {
    auth.dispose();
    if (directory.existsSync()) directory.deleteSync(recursive: true);
  }
}

Future<void> _pumpIoUntil(
  WidgetTester tester,
  bool Function() condition,
) async {
  for (var attempt = 0; attempt < 300; attempt++) {
    await tester.pump(const Duration(milliseconds: 20));
    if (condition()) return;
    await tester.runAsync(
      () => Future<void>.delayed(const Duration(milliseconds: 10)),
    );
  }
  expect(condition(), isTrue, reason: 'The terminal operation did not finish.');
}
