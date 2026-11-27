import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:qfli_studio_core/editor/editor_fonts.dart';
import 'package:qfli_studio_core/editor/editor_page.dart';
import 'package:qfli_studio_core/editor/terminal_pane.dart';
import 'package:qfli_studio_core/models/project.dart';
import 'package:qfli_studio_core/services/studio_profile.dart';
import 'package:qfli_studio_core/store/auth_store.dart';
import 'package:qfli_studio_core/store/project_store.dart';
import 'package:qfli_studio_core/store/settings_store.dart';

Future<ByteData> _fontBytes(String path) async =>
    ByteData.sublistView(await File(path).readAsBytes());

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(() async {
    final mono = FontLoader(EditorFonts.bundledFamily)
      ..addFont(
        _fontBytes(
          '../qfli_studio_core/assets/fonts/roboto_mono/static/RobotoMono-Regular.ttf',
        ),
      );
    final icons = FontLoader('MaterialIcons')
      ..addFont(
        _fontBytes(
          'D:/ProgramFiles/flutter_ohos/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf',
        ),
      );
    final cjk = FontLoader('Noto Sans SC')
      ..addFont(_fontBytes('C:/Windows/Fonts/NotoSansSC-VF.ttf'));
    await Future.wait([mono.load(), icons.load(), cjk.load()]);
  });

  for (final sample in [
    (
      name: 'desktop-dark',
      size: const Size(860, 340),
      brightness: Brightness.dark,
      longOutput: true,
    ),
    (
      name: 'phone-dark',
      size: const Size(360, 300),
      brightness: Brightness.dark,
      longOutput: true,
    ),
    (
      name: 'phone-light',
      size: const Size(360, 300),
      brightness: Brightness.light,
      longOutput: false,
    ),
    (
      name: 'short-viewport',
      size: const Size(360, 130),
      brightness: Brightness.dark,
      longOutput: false,
    ),
    (
      name: 'narrow-phone',
      size: const Size(320, 260),
      brightness: Brightness.light,
      longOutput: true,
    ),
  ]) {
    testWidgets('render actual terminal commands ${sample.name}', (
      tester,
    ) async {
      tester.view.physicalSize = sample.size;
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final temporaryRoot = Directory.systemTemp.createTempSync(
        'qfli_terminal_visual_',
      );
      final project = Directory('${temporaryRoot.path}/project')..createSync();
      Directory('${project.path}/src').createSync();
      File('${project.path}/Main.java').writeAsStringSync(
        'class Main { public static void main(String[] args) {} }\n',
      );
      File('${project.path}/README.md').writeAsStringSync('Terminal fixture\n');
      if (sample.longOutput) {
        for (var index = 0; index < 40; index++) {
          final name = index.toString().padLeft(2, '0');
          File(
            '${project.path}/file_$name.txt',
          ).writeAsStringSync('line $index\n');
        }
      }

      final auth = AuthStore();
      final paneKey = GlobalKey<TerminalPaneState>();
      final captureKey = GlobalKey();
      addTearDown(() async {
        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump();
        await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 20)),
        );
        auth.dispose();
        if (temporaryRoot.existsSync()) {
          temporaryRoot.deleteSync(recursive: true);
        }
      });

      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData(
            useMaterial3: true,
            fontFamily: 'Noto Sans SC',
            colorScheme: ColorScheme.fromSeed(
              seedColor: const Color(0xff536dfe),
              brightness: sample.brightness,
            ),
          ),
          home: Scaffold(
            body: RepaintBoundary(
              key: captureKey,
              child: SizedBox.expand(
                child: TerminalPane(
                  key: paneKey,
                  workingDirectory: project.path,
                  auth: auth,
                  onlineEnabled: false,
                  onResizeDelta: (_) {},
                  onClose: () {},
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pump();
      await _newSession(tester);
      await _newSession(tester);
      await tester.ensureVisible(find.text('Terminal 1'));
      await tester.tap(find.text('Terminal 1'));
      await tester.pumpAndSettle();

      final input = find.byType(TextField);
      await tester.enterText(input, sample.longOutput ? 'ls -la' : 'ls');
      await tester.testTextInput.receiveAction(TextInputAction.done);
      await _pumpIoUntil(tester, () => !paneKey.currentState!.busy);
      await tester.pumpAndSettle();
      FocusManager.instance.primaryFocus?.unfocus();
      await tester.pump();

      final transcript = find.byType(ListView);
      final controller = tester.widget<ListView>(transcript).controller!;
      if (sample.longOutput) {
        expect(controller.position.maxScrollExtent, greaterThan(0));
        controller.jumpTo(0);
        await tester.pumpAndSettle();
      }
      expect(find.byType(Scrollbar), findsWidgets);
      expect(tester.takeException(), isNull);
      final visibleOutput = tester
          .widgetList<SelectableText>(find.byType(SelectableText))
          .map((line) => line.data ?? line.textSpan?.toPlainText() ?? '')
          .join('\n');
      expect(visibleOutput, contains('Main.java'));

      await _capture(tester, captureKey, sample.name);
    });
  }

  for (final sample in [
    (name: 'desktop', size: const Size(1100, 740)),
    (name: 'phone', size: const Size(360, 720)),
  ]) {
    testWidgets('render editor terminal lifecycle ${sample.name}', (
      tester,
    ) async {
      tester.view.physicalSize = sample.size;
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final temporaryRoot = Directory.systemTemp.createTempSync(
        'qfli_editor_visual_',
      );
      final projectDirectory = Directory('${temporaryRoot.path}/project')
        ..createSync();
      File('${projectDirectory.path}/Main.java').writeAsStringSync(
        'class Main {\n'
        '    public static void main(String[] args) {\n'
        '        System.out.println("Hello");\n'
        '    }\n'
        '}\n',
      );
      File(
        '${projectDirectory.path}/README.md',
      ).writeAsStringSync('Editor render fixture\n');
      final project = Project.create(
        name: 'Java project',
        path: projectDirectory.path,
        language: 'Java',
      );
      final auth = AuthStore();
      final store = ProjectStore();
      final settings = SettingsStore();
      final previousProfile = StudioProfile.current;
      StudioProfile.current = const StudioProfile(
        id: 'terminal-visual',
        appTitle: 'Java editor',
        templates: [],
        isOffline: true,
        supportedFileExtensions: ['.java'],
      );
      addTearDown(() async {
        await tester.pumpWidget(const SizedBox.shrink());
        auth.dispose();
        store.dispose();
        settings.dispose();
        StudioProfile.current = previousProfile;
        await _disposeEditorFixture(tester, temporaryRoot);
      });
      final captureKey = GlobalKey();
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData(
            useMaterial3: true,
            fontFamily: 'Noto Sans SC',
            colorScheme: ColorScheme.fromSeed(
              seedColor: const Color(0xff536dfe),
              brightness: Brightness.dark,
            ),
          ),
          home: RepaintBoundary(
            key: captureKey,
            child: EditorPage(
              project: project,
              auth: auth,
              store: store,
              settings: settings,
              initialOpenPath: '${projectDirectory.path}/Main.java',
            ),
          ),
        ),
      );
      await _pumpIoUntil(
        tester,
        () => find.byType(TabBar).evaluate().isNotEmpty,
      );
      await tester.tap(find.byTooltip('更多'));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('打开终端'));
      await tester.tap(find.text('打开终端'));
      await tester.pumpAndSettle();
      final pane = find.byType(TerminalPane);
      expect(pane, findsOneWidget);
      final state = tester.state<TerminalPaneState>(pane);
      final input = find.descendant(of: pane, matching: find.byType(TextField));
      await tester.enterText(input, 'ls');
      await tester.testTextInput.receiveAction(TextInputAction.done);
      await _pumpIoUntil(tester, () => !state.busy);
      await tester.pumpAndSettle();
      FocusManager.instance.primaryFocus?.unfocus();
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      await _capture(tester, captureKey, 'editor-${sample.name}-expanded');

      final expandedHeight = tester.getSize(pane).height;
      await tester.tap(find.byTooltip('收起终端'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(tester.getSize(pane).height, lessThan(expandedHeight));
      expect(tester.state<TerminalPaneState>(pane), same(state));
      await _capture(tester, captureKey, 'editor-${sample.name}-collapsed');

      final start = tester.getTopLeft(pane) + const Offset(60, 10);
      final gesture = await tester.startGesture(start);
      for (var step = 1; step <= 24; step++) {
        await gesture.moveTo(start - Offset(0, step * 5));
        await tester.pump(const Duration(milliseconds: 16));
      }
      await gesture.up();
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(tester.widget<TerminalPane>(pane).collapsed, isFalse);
      expect(tester.state<TerminalPaneState>(pane), same(state));
      expect(
        find.descendant(of: pane, matching: find.textContaining('Main.java')),
        findsWidgets,
      );
      await _capture(tester, captureKey, 'editor-${sample.name}-reopened');
    });
  }
}

Future<void> _capture(
  WidgetTester tester,
  GlobalKey captureKey,
  String name,
) async {
  final boundary =
      captureKey.currentContext!.findRenderObject()! as RenderRepaintBoundary;
  await tester.runAsync(() async {
    final picture = await boundary.toImage(pixelRatio: 2);
    try {
      final data = await picture.toByteData(format: ui.ImageByteFormat.png);
      final directory = Directory(
        '.trellis/tasks/10-09-terminal-shell-panel-fixes/research/screenshots',
      )..createSync(recursive: true);
      await File(
        '${directory.path}/$name.png',
      ).writeAsBytes(data!.buffer.asUint8List());
    } finally {
      picture.dispose();
    }
  });
}

Future<void> _disposeEditorFixture(
  WidgetTester tester,
  Directory directory,
) async {
  FileSystemException? lastError;
  for (var round = 0; round < 50; round++) {
    // Editor disposal saves history asynchronously; advance both fake and real
    // event loops before deleting the fixture so Windows file handles close.
    await tester.pump(const Duration(milliseconds: 20));
    await tester.runAsync(
      () => Future<void>.delayed(const Duration(milliseconds: 20)),
    );
    try {
      if (directory.existsSync()) directory.deleteSync(recursive: true);
      return;
    } on FileSystemException catch (error) {
      lastError = error;
    }
  }
  throw lastError!;
}

Future<void> _newSession(WidgetTester tester) async {
  await tester.tap(find.byType(PopupMenuButton<String>));
  await tester.pumpAndSettle();
  await tester.tap(
    find.byWidgetPredicate(
      (widget) => widget is PopupMenuItem<String> && widget.value == 'new',
    ),
  );
  await tester.pumpAndSettle();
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
  expect(condition(), isTrue, reason: 'Terminal command did not complete.');
}
