// Scratch verifier for the Java 221-280 authoring batch (author C).
//
//   dart run .trellis/tasks/10-22-offline-ide-completeness/research/verify_language_topics.dart
//
// Compiles every topic with `javac --release 17` and runs it, diffing stdout
// against the authored `output`. Also checks the authoring rules the content
// tests enforce. Not a product file.
import 'dart:convert';
import 'dart:io';

import 'file:///D:/MyNewProjects/qfli_studio_core/tool/java_content/java_topics.dart'
    as legacy;
import 'file:///D:/MyNewProjects/qfli_studio_core/tool/java_content/java_topics_language.dart'
    as language;

const String _jdkHome = r'D:\ProgramFiles\Java\jdk-24';

String get _javac => '$_jdkHome\\bin\\javac.exe';
String get _java => '$_jdkHome\\bin\\java.exe';

Future<void> main(List<String> args) async {
  if (args.isNotEmpty && args.first == '--emit') {
    await _emit(args.length > 1 ? args[1] : 'j17-emit');
    return;
  }
  final topics = language.javaLanguageTopics;
  final legacyTitles = legacy.javaTopics.map((t) => t.title).toSet();
  final legacyIds = legacy.javaTopics.map((t) => t.id).toSet();
  final legacyBodies = legacy.javaTopics
      .map((t) => t.code.replaceAll(RegExp(r'\s+'), ' ').trim())
      .toSet();
  final titleOverlap = topics.where((t) => legacyTitles.contains(t.title)).length;
  final idOverlap = topics.where((t) => legacyIds.contains(t.id)).length;
  final bodyOverlap = topics
      .where((t) =>
          legacyBodies.contains(t.code.replaceAll(RegExp(r'\s+'), ' ').trim()))
      .length;

  final problems = <String>[];
  final ids = <int>{};
  final titles = <String>{};
  final bodies = <String>{};
  final placeholder = RegExp(
    r'//\s*TODO|/\*\s*TODO|FIXME|省略|<code>|placeholder',
    caseSensitive: false,
  );

  if (topics.length != 60) problems.add('expected 60 topics, got ${topics.length}');

  for (final t in topics) {
    final tag = 'id=${t.id} ${t.title}';
    if (t.id < 221 || t.id > 280) problems.add('$tag: id outside 221..280');
    if (!ids.add(t.id)) problems.add('$tag: duplicate id');
    if (legacyIds.contains(t.id)) problems.add('$tag: collides with legacy id');
    if (!titles.add(t.title)) problems.add('$tag: duplicate title');
    if (legacyTitles.contains(t.title)) problems.add('$tag: title duplicates legacy');
    if (!<String>['beginner', 'intermediate', 'advanced'].contains(t.level)) {
      problems.add('$tag: bad level ${t.level}');
    }
    for (final entry in <String, String>{
      'summary': t.summary,
      'objective': t.objective,
      'explain': t.explain,
      'code': t.code,
      'output': t.output,
    }.entries) {
      if (entry.value.trim().isEmpty) problems.add('$tag: empty ${entry.key}');
    }
    if (t.concepts.isEmpty) problems.add('$tag: no concepts');
    if (t.concepts.length < 2) problems.add('$tag: fewer than 2 concepts');
    if (t.pitfalls.isEmpty) problems.add('$tag: no pitfalls');
    if (t.tasks.isEmpty) problems.add('$tag: no exercise tasks');
    for (final task in t.tasks) {
      if (task.prompt.trim().isEmpty ||
          task.hint.trim().isEmpty ||
          task.answer.trim().isEmpty) {
        problems.add('$tag: incomplete task');
      }
    }
    final lines = t.code.split('\n');
    if (lines.length < 6) problems.add('$tag: code too short');
    if (!lines.any((l) => RegExp(r'^\s*(public\s+)?class\s+Main').hasMatch(l))) {
      problems.add('$tag: no class Main line');
    }
    if (!lines.any((l) => l.contains('static void main'))) {
      problems.add('$tag: no main line');
    }
    if (!lines.any((l) => l.startsWith('        '))) {
      problems.add('$tag: no 8-space indented body');
    }
    if (t.code.contains('\t')) problems.add('$tag: contains a tab');
    if (placeholder.hasMatch(t.code) || placeholder.hasMatch(t.explain)) {
      problems.add('$tag: placeholder marker');
    }
    final body = t.code.replaceAll(RegExp(r'\s+'), ' ').trim();
    if (!bodies.add(body)) problems.add('$tag: duplicate code body');
    if (legacyBodies.contains(body)) problems.add('$tag: code duplicates legacy');
  }

  final missing = <int>[
    for (var id = 221; id <= 280; id++)
      if (!ids.contains(id)) id,
  ];
  if (missing.isNotEmpty) problems.add('missing ids: $missing');

  final root = Directory.systemTemp.createTempSync('qfli_lang_verify_');
  final failures = <String>[];
  final results = <Map<String, Object?>>[];
  var passed = 0;
  String? classMajor;
  final javacVersion = await _version(_javac);
  final javaVersion = await _version(_java);
  try {
    for (final t in topics) {
      final tag = 'id=${t.id}';
      final project = Directory('${root.path}\\t${t.id}')
        ..createSync(recursive: true);
      File('${project.path}\\Main.java').writeAsStringSync(t.code);
      final compile = await Process.run(_javac, <String>[
        '--release',
        '17',
        '-encoding',
        'UTF-8',
        '-d',
        project.path,
        '${project.path}\\Main.java',
      ], stdoutEncoding: const SystemEncoding(), stderrEncoding: const SystemEncoding());
      if (compile.exitCode != 0) {
        failures.add('$tag COMPILE: ${'${compile.stdout}${compile.stderr}'.trim()}');
        results.add(<String, Object?>{
          'id': t.id,
          'title': t.title,
          'status': 'compile_error',
          'detail': '${compile.stdout}${compile.stderr}'.trim(),
        });
        continue;
      }
      final classFile = File('${project.path}\\Main.class');
      if (classMajor == null && classFile.existsSync()) {
        final bytes = classFile.readAsBytesSync();
        classMajor = '${bytes[7]}.${bytes[6]}';
      }
      final run = await Process.run(_java, <String>[
        '-Dfile.encoding=UTF-8',
        '-Dstdout.encoding=UTF-8',
        '-classpath',
        project.path,
        'Main',
      ], workingDirectory: project.path, stdoutEncoding: const SystemEncoding(), stderrEncoding: const SystemEncoding());
      final actual = (run.stdout as String).replaceAll('\r\n', '\n').trimRight();
      final expected = t.output.replaceAll('\r\n', '\n').trimRight();
      if (run.exitCode != 0 || actual != expected) {
        failures.add(
          '$tag RUN exit=${run.exitCode}\n  expected: ${expected.replaceAll('\n', r'\n')}\n'
          '  actual:   ${actual.replaceAll('\n', r'\n')}\n'
          '  stderr:   ${(run.stderr as String).trim()}',
        );
        results.add(<String, Object?>{
          'id': t.id,
          'title': t.title,
          'status': 'mismatch',
          'exitCode': run.exitCode,
          'expected': expected,
          'actual': actual,
          'stderr': (run.stderr as String).trim(),
        });
        continue;
      }
      passed++;
      results.add(<String, Object?>{
        'id': t.id,
        'title': t.title,
        'level': t.level,
        'status': 'ok',
        'stdoutBytes': actual.length,
      });
    }
  } finally {
    try {
      root.deleteSync(recursive: true);
    } on FileSystemException {
      // best effort
    }
  }

  stdout.writeln('topics=${topics.length} runPassed=$passed runFailed=${failures.length}');
  stdout.writeln(
    'baseline=${legacy.javaTopics.length} titleOverlap=$titleOverlap '
    'idOverlap=$idOverlap codeOverlap=$bodyOverlap',
  );
  stdout.writeln(
    'ids=${topics.map((t) => t.id).reduce((a, b) => a < b ? a : b)}..'
    '${topics.map((t) => t.id).reduce((a, b) => a > b ? a : b)} '
    'uniqueIds=${ids.length} uniqueTitles=${titles.length} uniqueBodies=${bodies.length}',
  );
  stdout.writeln('Main.class major.minor = $classMajor (61.x == Java 17)');
  for (final p in problems) {
    stdout.writeln('RULE  $p');
  }
  for (final f in failures) {
    stdout.writeln('FAIL  $f');
  }

  final report = <String, Object?>{
    'module': 'tool/java_content/java_topics_language.dart',
    'author': 'C',
    'idRange': '221..280',
    'generatedAt': DateTime.now().toUtc().toIso8601String(),
    'jdkHome': _jdkHome,
    'javacVersion': javacVersion,
    'javaVersion': javaVersion,
    'releaseTarget': '17',
    'classFileMajorVersion': classMajor,
    'topicCount': topics.length,
    'baselineTopicCount': legacy.javaTopics.length,
    'overlapWithBaseline': <String, int>{
      'titles': titleOverlap,
      'ids': idOverlap,
      'codeBodies': bodyOverlap,
    },
    'runPassed': passed,
    'runFailed': failures.length,
    'ruleProblems': problems,
    'results': results,
  };
  final reportFile = File(
    'D:/MyNewProjects/qfli_java/.trellis/tasks/10-22-offline-ide-completeness/research/content-c-verification.json',
  );
  await reportFile.writeAsString(
    const JsonEncoder.withIndent('  ').convert(report),
    flush: true,
  );
  stdout.writeln('Report: ${reportFile.path}');
  if (problems.isNotEmpty || failures.isNotEmpty) exitCode = 1;
}

Future<String> _version(String tool) async {
  final result = await Process.run(
    tool,
    const <String>['-version'],
    stdoutEncoding: const SystemEncoding(),
    stderrEncoding: const SystemEncoding(),
  );
  return '${result.stdout}${result.stderr}'.trim().split('\n').first.trim();
}

/// Writes `<dir>/tNNN/Main.java` and `<dir>/tNNN/expected.txt` for every topic
/// so a real JDK 17 (e.g. the WSL `qfli-java-build` toolchain) can compile and
/// run the exact authored sources outside Dart's process wrapper.
Future<void> _emit(String targetDir) async {
  final root = Directory(targetDir);
  if (root.existsSync()) root.deleteSync(recursive: true);
  root.createSync(recursive: true);
  for (final t in language.javaLanguageTopics) {
    final dir = Directory('${root.path}/t${t.id}')..createSync(recursive: true);
    File('${dir.path}/Main.java').writeAsStringSync(t.code);
    File('${dir.path}/expected.txt').writeAsStringSync(
      t.output.replaceAll('\r\n', '\n').trimRight(),
    );
  }
  stdout.writeln(
    'emitted ${language.javaLanguageTopics.length} topics to ${root.absolute.path}',
  );
}
