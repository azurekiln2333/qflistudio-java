import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:qfli_java/java_debugger.dart';
import 'package:qfli_java/java_debugger_page.dart';

class _ObservedDebugger extends JavaDebugger {
  _ObservedDebugger({required super.temporaryDirectory});
  JavaDebugSession? session;
  StreamSubscription<JavaDebugEvent>? subscription;
  final events = <JavaDebugEvent>[];
  JavaDebugEvent? lastPause;
  String? lastError;
  String output = '';
  int pauseCount = 0;

  @override
  JavaDebugSession launch({
    required String projectPath,
    required String entryFile,
    Map<String, String> unsavedBuffers = const {},
    List<JavaBreakpoint> breakpoints = const [],
    List<String> arguments = const [],
    List<String>? sourceFiles,
    bool stopOnEntry = false,
  }) {
    final launched = super.launch(
      projectPath: projectPath,
      entryFile: entryFile,
      unsavedBuffers: unsavedBuffers,
      breakpoints: breakpoints,
      arguments: arguments,
      sourceFiles: sourceFiles,
      stopOnEntry: stopOnEntry,
    );
    session = launched;
    subscription = launched.events.listen((event) {
      events.add(event);
      if (events.length > 32) events.removeAt(0);
      if (event.kind == JavaDebugEventKind.paused) {
        lastPause = event;
        pauseCount++;
      }
      if (event.kind == JavaDebugEventKind.error) lastError = event.message;
      if (event.kind == JavaDebugEventKind.output) {
        output += '${event.isErrorOutput ? '[stderr] ' : ''}${event.message}';
        if (output.length > 8000) {
          output = output.substring(output.length - 8000);
        }
      }
    });
    return launched;
  }
}

void main() {
  testWidgets(
    'page controls a genuine Unicode-package JVM breakpoint, local, step and output',
    (tester) async {
      final project = Directory.systemTemp.createTempSync('java debug page ');
      final temporary = Directory.systemTemp.createTempSync(
        'java_debug_page_tmp_',
      );
      final entry = File(p.join(project.path, 'Main.java'))
        ..writeAsStringSync('''
package 示例;
public class Main {
  public static void main(String[] args) {
    int answer = 40;
    answer += 2;
    System.out.println("answer=" + answer);
  }
}
''');
      final before = entry.readAsBytesSync();
      final sourceLines = entry.readAsLinesSync();
      final elapsed = Stopwatch()..start();
      final debugger = _ObservedDebugger(temporaryDirectory: temporary.path);
      tester.view.physicalSize = const Size(1200, 3000);
      tester.view.devicePixelRatio = 1;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      Finder field(String label) => find.byWidgetPredicate(
        (widget) => widget is TextField && widget.decoration?.labelText == label,
        description: 'TextField with label "$label"',
      );
      Finder button(String label) => find.ancestor(
        of: find.text(label),
        matching: find.byWidgetPredicate(
          (widget) => widget is ButtonStyleButton,
        ),
      );
      var phase = 'configure target';
      String clip(String text) =>
          text.length <= 1200 ? text : '${text.substring(0, 1200)}…';
      String diagnostics() {
        final status = find.byKey(const ValueKey('java-debug-status'));
        final statusText = status.evaluate().isEmpty
            ? '(status row not built)'
            : tester.widget<Text>(status).data;
        final visibleValues = tester
            .widgetList<SelectableText>(find.byType(SelectableText))
            .take(20)
            .map(
              (widget) =>
                  clip(widget.data ?? widget.textSpan?.toPlainText() ?? ''),
            )
            .toList();
        final recent = debugger.events.map((event) {
          final location = event.location;
          return '${event.kind.name} ${event.message.isEmpty ? '' : clip(event.message)} '
              'breakpoint=${event.breakpointId}/${event.verified} '
              'location=${location?.className}:${location?.line} exit=${event.exitCode}';
        }).join('\n');
        return 'phase=$phase; elapsed=${elapsed.elapsed}; '
            'status=$statusText; pauses=${debugger.pauseCount}\n'
            'error=${debugger.lastError}; vm=${debugger.session?.vmInfo?.name}\n'
            'visible values/errors=$visibleValues\noutput=${debugger.output}\n'
            'recent JDI events:\n$recent';
      }

      Finder value(String text) => find.byWidgetPredicate(
        (widget) => widget is SelectableText && widget.data == text,
        description: 'SelectableText.data == "$text"',
      );
      void expectValue(String text) {
        final row = value(text);
        expect(row, findsOneWidget, reason: diagnostics());
        // The pinned Flutter finder also matches SelectableText's EditableText.
        final editable = find.descendant(
          of: row,
          matching: find.byType(EditableText),
        );
        expect(editable, findsOneWidget, reason: diagnostics());
        expect(tester.widget<EditableText>(editable).controller.text, text);
        expect(
          find.descendant(of: row, matching: find.text(text)),
          findsOneWidget,
          reason: diagnostics(),
        );
      }

      Future<void> waitFor(bool Function() condition, String description) async {
        final waiting = Stopwatch()..start();
        while (!condition() &&
            waiting.elapsed < const Duration(seconds: 55) &&
            elapsed.elapsed < const Duration(seconds: 80)) {
          if (debugger.lastError != null) break;
          // Yield real JVM/JDI I/O, then advance deferred widget timers too.
          await tester.runAsync(
            () => Future<void>.delayed(const Duration(milliseconds: 50)),
          );
          await tester.pump(const Duration(milliseconds: 50));
        }
        expect(condition(), isTrue, reason: '$description\n${diagnostics()}');
      }

      Future<void> reveal(Finder row, {bool towardStart = false}) async {
        try {
          final pageScroll = find
              .descendant(
                of: find.byType(ListView),
                matching: find.byType(Scrollable),
              )
              .first;
          if (towardStart) {
            final position = tester.state<ScrollableState>(pageScroll).position;
            position.jumpTo(position.minScrollExtent);
            await tester.pump(const Duration(milliseconds: 50));
          }
          await tester.scrollUntilVisible(
            row,
            350,
            scrollable: pageScroll,
            maxScrolls: 20,
          );
          await tester.pump(const Duration(milliseconds: 50));
        } catch (error) {
          fail('Could not reveal $row: $error\n${diagnostics()}');
        }
      }

      Future<void> tap(String label) async {
        final target = button(label);
        await reveal(target, towardStart: true);
        expect(
          tester.widget<ButtonStyleButton>(target).onPressed,
          isNotNull,
          reason: diagnostics(),
        );
        expect(target.hitTestable(), findsOneWidget, reason: diagnostics());
        // Keep javac/JDI startup in the real async zone. A bare pump afterward
        // would not advance callbacks scheduled by widgets on the fake clock.
        await tester.runAsync(() => tester.tap(target));
        await tester.pump(const Duration(milliseconds: 50));
      }

      try {
        // Dart omits the opening newline: line 5 pauses before answer += 2.
        expect(sourceLines[4].trim(), 'answer += 2;');
        expect(sourceLines[5].trim(), 'System.out.println("answer=" + answer);');
        await tester.pumpWidget(
          MaterialApp(home: JavaDebuggerPage(debugger: debugger)),
        );
        await tester.enterText(field('项目绝对路径'), project.path);
        await tester.enterText(field('断点类名'), '示例.Main');
        await tester.enterText(field('断点行号'), '5');
        expect(tester.widget<TextField>(field('项目绝对路径')).controller!.text,
            project.path);
        expect(tester.widget<TextField>(field('断点类名')).controller!.text,
            '示例.Main');
        expect(tester.widget<TextField>(field('断点行号')).controller!.text, '5');
        FocusManager.instance.primaryFocus?.unfocus();
        await tester.pump(const Duration(milliseconds: 50));
        await tap('添加断点');
        expect(find.text('示例.Main:5'), findsOneWidget);
        phase = 'launch and pause at line 5';
        await tap('启动调试');
        expect(debugger.session, isNotNull, reason: diagnostics());
        await waitFor(() => debugger.lastPause != null, 'JDI did not pause');
        final pause = debugger.lastPause!;
        expect(pause.message, 'breakpoint', reason: diagnostics());
        expect(pause.location!.className, '示例.Main');
        expect(pause.location!.line, 5);
        final verified = debugger.session!.breakpointResults;
        expect(verified, hasLength(1), reason: diagnostics());
        expect(verified.single.verified, isTrue, reason: diagnostics());
        expect(verified.single.location!.line, 5);
        final vm = debugger.session!.vmInfo;
        expect(vm, isNotNull, reason: diagnostics());
        expect(vm!.name, isNotEmpty);
        expect(vm.version, isNotEmpty);
        await reveal(value('${vm.name} ${vm.version}'), towardStart: true);
        expectValue('${vm.name} ${vm.version}');
        expect(find.text('已暂停'), findsOneWidget);
        await reveal(find.text('已绑定可执行位置'));
        expect(find.text('已绑定可执行位置'), findsOneWidget);
        phase = 'inspect breakpoint stack and local';
        await reveal(find.text('调用栈'));
        await waitFor(
          () => find.text('示例.Main.main').evaluate().isNotEmpty,
          'Paused stack frame did not render',
        );
        await reveal(find.text('示例.Main.main'));
        expect(find.text('示例.Main.main'), findsOneWidget);
        await reveal(find.text('局部变量'));
        await waitFor(
          () => value('int answer = 40').evaluate().isNotEmpty,
          'Local value before line 5 did not render',
        );
        await reveal(value('int answer = 40'));
        expectValue('int answer = 40');
        phase = 'step over to line 6';
        final pausesBeforeStep = debugger.pauseCount;
        await tap('单步越过');
        await waitFor(
          () => debugger.pauseCount > pausesBeforeStep,
          'JDI did not report a new pause after stepping',
        );
        expect(debugger.lastPause!.message, 'step', reason: diagnostics());
        expect(debugger.lastPause!.location!.line, 6);
        await reveal(find.text('局部变量'));
        await waitFor(
          () => value('int answer = 42').evaluate().isNotEmpty,
          'Local value after stepping did not render',
        );
        await reveal(value('int answer = 42'));
        expectValue('int answer = 42');
        phase = 'resume and await process cleanup';
        await tap('继续');
        await waitFor(
          () => find.text('已结束').evaluate().isNotEmpty,
          'Debugger did not finish',
        );
        final outputRow = find.byKey(const ValueKey('java-debug-output'));
        await reveal(outputRow);
        final output = tester.widget<SelectableText>(outputRow);
        expect(output.data, contains('answer=42'));
        expect(output.data, contains('[进程结束：0]'));
        expect(entry.readAsBytesSync(), before);
        expect(project.listSync().map((file) => p.basename(file.path)), [
          'Main.java',
        ]);
        expect(temporary.listSync(), isEmpty);
        expect(debugger.session!.targetExitCode, 0);
        expect(debugger.session!.cleanupConfirmed, isTrue);
        expect(debugger.lastError, isNull, reason: diagnostics());
        expect(tester.takeException(), isNull);
      } finally {
        await tester.pumpWidget(const SizedBox());
        await tester.runAsync(() async {
          await debugger.session?.stop();
          await debugger.subscription?.cancel();
          await project.delete(recursive: true);
          await temporary.delete(recursive: true);
        });
      }
    },
    timeout: const Timeout(Duration(seconds: 90)),
  );
}
