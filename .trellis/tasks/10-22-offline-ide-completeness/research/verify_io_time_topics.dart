// Durable evidence generator for Java content batch B (topics 161..220).
//
// Not a product file: it imports the authored module, checks the authoring
// invariants, and (with --emit <dir>) writes one `<id>/Main.java` +
// `<id>/expected.txt` pair so the real-JDK17 sweep in `run_j17_io_time.sh` can
// compile and run the exact authored sources.
//
//   dart run .trellis/tasks/10-22-offline-ide-completeness/research/verify_io_time_topics.dart \
//     --module ../qfli_studio_core/tool/java_content/java_topics_io_time.dart
//
// The module path is resolved relative to this file when not supplied.
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import '../../../../../qfli_studio_core/tool/java_content/java_topic.dart'
    as topic_api;
import '../../../../../qfli_studio_core/tool/java_content/java_topics.dart'
    as baseline;
import '../../../../../qfli_studio_core/tool/java_content/java_topics_io_time.dart'
    as batch;

void main(List<String> args) {
  var emitDir = '';
  for (var i = 0; i < args.length; i++) {
    if (args[i] == '--emit' && i + 1 < args.length) emitDir = args[i + 1];
  }

  final topics = batch.javaIoTimeTopics;
  final problems = <String>[];
  final ids = <int>{};
  final titles = <String>{};
  final bodies = <String>{};
  final outputs = <String>{};

  // The aggregator now concatenates every batch, so restrict the baseline to the
  // original authored 100 topics when checking for duplicate content.
  final originals = baseline.javaTopics.where((t) => t.id <= 100).toList();
  final baselineIds = originals.map((t) => t.id).toSet();
  final baselineTitles = originals.map((t) => t.title).toSet();
  final baselineBodies = originals.map((t) => _normalise(t.code)).toSet();

  var idOverlap = 0;
  var titleOverlap = 0;
  var codeOverlap = 0;

  for (final t in topics) {
    if (!ids.add(t.id)) problems.add('duplicate id ${t.id}');
    if (!titles.add(t.title)) problems.add('duplicate title ${t.title}');
    final body = _normalise(t.code);
    if (!bodies.add(body)) problems.add('duplicate code body ${t.id}');
    outputs.add(t.output);
    if (t.id < 161 || t.id > 220) problems.add('id ${t.id} outside 161..220');
    if (baselineIds.contains(t.id)) idOverlap++;
    if (baselineTitles.contains(t.title)) titleOverlap++;
    if (baselineBodies.contains(body)) codeOverlap++;
    problems.addAll(_contractProblems(t));
  }

  final emit = tmpDirFor(emitDir);
  if (emit != null) {
    for (final t in topics) {
      final dir = Directory('${emit.path}/${t.id}')..createSync(recursive: true);
      File('${dir.path}/Main.java').writeAsStringSync(t.code);
      File('${dir.path}/expected.txt')
          .writeAsStringSync('${t.output.replaceAll("\r\n", "\n")}\n');
      if (t.input != null) {
        File('${dir.path}/input.txt').writeAsStringSync(t.input!);
      }
    }
  }

  final idsSorted = ids.toList()..sort();
  final levels = topics.map((t) => t.level).toSet().toList()..sort();
  final minPitfalls = topics
      .map((t) => t.pitfalls.length)
      .reduce((a, b) => math.min(a, b));
  final report = <String, Object?>{
    'module': 'tool/java_content/java_topics_io_time.dart',
    'symbol': 'javaIoTimeTopics',
    'topics': topics.length,
    'firstId': idsSorted.first,
    'lastId': idsSorted.last,
    'uniqueIds': ids.length,
    'uniqueTitles': titles.length,
    'uniqueCodeBodies': bodies.length,
    'uniqueOutputs': outputs.length,
    'baselineTopics': originals.length,
    'idOverlapWithBaseline': idOverlap,
    'titleOverlapWithBaseline': titleOverlap,
    'codeOverlapWithBaseline': codeOverlap,
    'levels': levels,
    'minPitfalls': minPitfalls,
    'allHaveTasks': topics.every((t) => t.tasks.isNotEmpty),
    'hasTbd': topics.any(
      (t) => t.output.contains('TBD') || t.code.contains('TBD'),
    ),
    'problems': problems,
  };
  final outFile = File(
    '${File(Platform.script.toFilePath()).parent.path}/content-b-verification.json',
  );
  outFile.writeAsStringSync(
    '${const JsonEncoder.withIndent('  ').convert(report)}\n',
  );

  stdout.writeln(
    'topics=${topics.length} uniqueIds=${ids.length} '
    'uniqueTitles=${titles.length} uniqueBodies=${bodies.length} '
    'baseline=${originals.length} '
    'idOverlap=$idOverlap titleOverlap=$titleOverlap codeOverlap=$codeOverlap',
  );
  stdout.writeln('levels=$levels minPitfalls=$minPitfalls');
  stdout.writeln('problems=${problems.length}');
  for (final p in problems) {
    stdout.writeln(' - $p');
  }
  if (emit != null) stdout.writeln('emitted=${emit.path}');
  stdout.writeln('report=${outFile.path}');
  if (problems.isNotEmpty) exitCode = 1;
}

Directory? tmpDirFor(String path) {
  if (path.isEmpty) return null;
  final dir = Directory(path);
  if (dir.existsSync()) dir.deleteSync(recursive: true);
  return dir..createSync(recursive: true);
}

String _normalise(String code) =>
    code.replaceAll(RegExp(r'\s+'), ' ').trim();

/// Authoring contract shared by the Java content modules: a real multi-line
/// `Main` program, Chinese teaching text, and no placeholder markers.
List<String> _contractProblems(topic_api.JavaTopic t) {
  final problems = <String>[];
  if (!RegExp(r'^Java \d{3}：').hasMatch(t.title)) {
    problems.add('${t.id}: title prefix');
  }
  if (t.summary.trim().isEmpty) problems.add('${t.id}: empty summary');
  if (t.objective.trim().isEmpty) problems.add('${t.id}: empty objective');
  if (t.explain.trim().isEmpty) problems.add('${t.id}: empty explain');
  if (t.concepts.length < 2) problems.add('${t.id}: fewer than 2 concepts');
  if (t.pitfalls.length < 2) problems.add('${t.id}: fewer than 2 pitfalls');
  if (t.tasks.isEmpty) problems.add('${t.id}: no exercise written');
  if (t.output.trim().isEmpty) problems.add('${t.id}: empty output');
  final lines = t.code.split('\n');
  if (lines.length < 6) problems.add('${t.id}: code shorter than 6 lines');
  if (!lines.any((l) => RegExp(r'^\s*(public\s+)?class\s+Main').hasMatch(l))) {
    problems.add('${t.id}: no class Main line');
  }
  if (!lines.any((l) => l.contains('static void main'))) {
    problems.add('${t.id}: no main method');
  }
  if (!lines.any((l) => l.startsWith('        '))) {
    problems.add('${t.id}: no 8-space indented body');
  }
  if (t.code.contains('\t')) problems.add('${t.id}: contains a tab');
  if (t.code.contains('`')) problems.add('${t.id}: backtick inside code');
  if (RegExp(
    r'//\s*TODO|/\*\s*TODO|FIXME|省略|<code>|placeholder|TBD',
    caseSensitive: false,
  ).hasMatch(t.code)) {
    problems.add('${t.id}: placeholder marker in code');
  }
  return problems;
}
