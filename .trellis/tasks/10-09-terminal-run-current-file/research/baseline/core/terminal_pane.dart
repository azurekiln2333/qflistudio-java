import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'editor_fonts.dart';
import 'package:flutter/services.dart';
import 'package:path/path.dart' as p;

import '../i18n/studio_localizations.dart';
import '../services/process_supervisor.dart';
import '../services/api_client.dart';
import '../services/cloud_sql.dart';
import '../services/online_program.dart';
import '../store/auth_store.dart';

/// 本地终端面板：命令响应式 shell（`sh -c` / `cmd /c`），沙箱权限内执行。
/// 移动端系统无编译器，复杂工具（gcc/python 等）需走在线终端。
class TerminalPane extends StatefulWidget {
  const TerminalPane({
    super.key,
    required this.workingDirectory,
    required this.auth,
    this.onlineEnabled = true,
    this.initialOnline = false,
    this.onClose,
    this.onCollapseChanged,
    this.onResizeDelta,
    this.compact = false,
  });

  final String workingDirectory;
  final AuthStore auth;
  final bool onlineEnabled;
  final bool initialOnline;

  /// 用户点击面板上的关闭按钮时回调（编辑器隐藏整个面板）。
  final VoidCallback? onClose;

  /// 折叠状态变化回调（编辑器据此调整外层高度）。
  final ValueChanged<bool>? onCollapseChanged;

  final ValueChanged<double>? onResizeDelta;

  /// Shows only the panel header while the editor viewport is too short.
  final bool compact;

  @override
  State<TerminalPane> createState() => TerminalPaneState();
}

class TerminalPaneState extends State<TerminalPane> {
  final _sessions = <_TerminalSession>[];
  var _selectedSessionIndex = 0;
  var _nextSessionId = 1;
  bool _collapsed = false;
  final ProcessSupervisor _processSupervisor = ProcessSupervisor();
  ApiClient _api = ApiClient();
  String? _onlineToken;
  int _onlineGeneration = 0;
  bool _preparing = false;

  bool get onlineSelected => _session.online;
  bool get busy => _session.running || _preparing;

  static const _maxLines = 500;

  bool get _isWindows => Platform.isWindows;
  _TerminalSession get _session => _sessions[_selectedSessionIndex];
  List<_TermLine> get _outputLines => _session.outputLines;
  TextEditingController get _inputController => _session.inputController;
  ScrollController get _listController => _session.listController;
  List<String> get _history => _session.history;
  int get _historyIndex => _session.historyIndex;
  set _historyIndex(int value) => _session.historyIndex = value;
  bool get _running => _session.running;
  set _running(bool value) => _session.running = value;
  set _currentProcess(Process? value) => _session.currentProcess = value;

  @override
  void initState() {
    super.initState();
    _sessions.add(_TerminalSession(id: _nextSessionId++));
    if (widget.initialOnline) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) unawaited(showOnline());
      });
    }
  }

  @override
  void dispose() {
    unawaited(_processSupervisor.dispose());
    _onlineGeneration++;
    _api.close();
    final token = _onlineToken;
    if (token != null) unawaited(_releaseOnlineSession(token));
    for (final session in _sessions) {
      session.dispose();
    }
    super.dispose();
  }

  Future<void> _releaseOnlineSession(String token) async {
    final api = ApiClient();
    try {
      await api.resetTerminal(token);
    } on ApiException {
      // The server idle lease still bounds storage if the device is offline.
    } finally {
      api.close();
    }
  }

  void _newSession() {
    if (_preparing) return;
    setState(() {
      _sessions.add(_TerminalSession(id: _nextSessionId++));
      _selectedSessionIndex = _sessions.length - 1;
    });
  }

  void _selectSession(int index) {
    if (_preparing) return;
    if (index == _selectedSessionIndex ||
        index < 0 ||
        index >= _sessions.length) {
      return;
    }
    setState(() => _selectedSessionIndex = index);
  }

  void _closeSession(int index) {
    if (_preparing) return;
    if (_sessions.length == 1 || index < 0 || index >= _sessions.length) {
      return;
    }
    final session = _sessions.removeAt(index);
    if (session.online) {
      _onlineGeneration++;
      _api.close();
      _api = ApiClient();
    }
    session.dispose();
    setState(() {
      if (_selectedSessionIndex > index) {
        _selectedSessionIndex--;
      } else if (_selectedSessionIndex >= _sessions.length) {
        _selectedSessionIndex = _sessions.length - 1;
      }
    });
  }

  Future<void> _run(String command) async {
    if (_session.online) {
      await _runOnline(command);
      return;
    }
    final trimmed = command.trim();
    final session = _session;
    if (trimmed.isEmpty || session.running) return;
    final l10n = StudioLocalizations.of(context);
    _history.add(trimmed);
    _historyIndex = _history.length;
    setState(() {
      _outputLines.add(
        _TermLine(text: '$_prompt $trimmed', kind: _LineKind.command),
      );
      _running = true;
    });
    _scrollToBottom();

    try {
      final process = await _processSupervisor.start(
        _isWindows ? 'cmd' : 'sh',
        _isWindows ? ['/c', trimmed] : ['-c', trimmed],
        workingDirectory: widget.workingDirectory,
        runInShell: false,
      );
      session.currentManagedProcess = process;
      final stdoutFuture = process.stdout
          .transform(systemEncoding.decoder)
          .transform(const LineSplitter())
          .toList();
      final stderrFuture = process.stderr
          .transform(systemEncoding.decoder)
          .transform(const LineSplitter())
          .toList();
      final timer = Timer(const Duration(seconds: 30), () {
        unawaited(process.cancel());
      });
      final code = await process.exitCode;
      timer.cancel();
      session.currentManagedProcess = null;
      final stdout = await stdoutFuture;
      final stderr = await stderrFuture;
      if (!mounted) return;
      setState(() {
        for (final line in stdout) {
          _append(_TermLine(text: line, kind: _LineKind.stdout), session);
        }
        for (final line in stderr) {
          _append(_TermLine(text: line, kind: _LineKind.stderr), session);
        }
        _append(
          _TermLine(
            text: l10n.exitCode(code),
            kind: code == 0 ? _LineKind.info : _LineKind.stderr,
          ),
          session,
        );
        session.running = false;
      });
      _scrollToBottom(session);
    } on ProcessException catch (e) {
      if (!mounted) return;
      setState(() {
        _append(
          _TermLine(
            text: l10n.unableToExecute(e.message),
            kind: _LineKind.stderr,
          ),
          session,
        );
        session.running = false;
      });
      _scrollToBottom(session);
    }
  }

  void expand() {
    if (!mounted) return;
    setState(() => _collapsed = false);
    widget.onCollapseChanged?.call(false);
  }

  void beginPreparation(String title) {
    expand();
    setState(() {
      _preparing = true;
      _running = true;
      _append(_TermLine(text: title, kind: _LineKind.info));
    });
    _scrollToBottom();
  }

  void finishPreparation() {
    if (!mounted || !_preparing) return;
    setState(() {
      _preparing = false;
      _running = false;
    });
  }

  Future<void> showOnline({bool initialize = true}) async {
    if (!mounted || _preparing) return;
    if (!widget.onlineEnabled) return;
    var index = _sessions.indexWhere((session) => session.online);
    setState(() {
      if (index < 0) {
        _sessions.add(_TerminalSession(id: 0, online: true));
        index = _sessions.length - 1;
      }
      _selectedSessionIndex = index;
    });
    expand();
    if (initialize && !_session.initialized && !_session.running) {
      await _runOnline(':', initializing: true);
    }
  }

  Future<void> runOnlineProject(String projectPath, String entryFile) async {
    if (!widget.onlineEnabled) return;
    await showOnline(initialize: false);
    if (!mounted || busy) return;
    beginPreparation('准备在线项目副本：${p.basename(entryFile)}');
    try {
      final program = await OnlineProgram.prepare(projectPath, entryFile);
      if (!mounted) return;
      finishPreparation();
      await _runOnline(program.command, files: program.files);
    } catch (error) {
      if (!mounted) return;
      finishPreparation();
      appendSystem('$error');
    }
  }

  /// Runs a `.sql` entry in the user's cloud MySQL practice space, a separate
  /// server from the business database. Output lands in the current session.
  Future<void> runCloudSql(String entryFile) async {
    if (!mounted || !widget.onlineEnabled) return;
    final token = widget.auth.token;
    if (token == null) {
      appendSystem('请先登录后使用云 MySQL');
      return;
    }
    final String source;
    try {
      source = await File(entryFile).readAsString();
    } on FileSystemException catch (error) {
      appendSystem('无法读取 SQL 文件：${error.message}');
      return;
    }
    if (!mounted) return;
    Map<String, dynamic> raw;
    try {
      raw = await _api.sqlScript(token, source: source);
    } on ApiException catch (error) {
      if (mounted) appendSystem(error.message);
      return;
    }
    if (!mounted) return;
    final CloudSqlOutput output;
    try {
      output = CloudSqlOutput.fromScript(raw);
    } on ApiException catch (error) {
      appendSystem(error.message);
      return;
    }
    await attachOutput(
      title: '云 MySQL · ${p.basename(entryFile)}',
      stdout: Stream<String>.fromIterable(output.stdout),
      stderr: Stream<String>.fromIterable(output.stderr),
      exitCode: Future<int>.value(output.exitCode),
    );
  }

  Future<void> _runOnline(
    String command, {
    bool initializing = false,
    List<Map<String, String>>? files,
  }) async {
    final session = _session;
    final trimmed = command.trim();
    if (trimmed.isEmpty ||
        trimmed.length > 2000 ||
        session.running ||
        _preparing) {
      return;
    }
    final token = widget.auth.token;
    if (token == null) {
      appendSystem('请先登录后使用在线终端');
      return;
    }
    _onlineToken = token;
    final generation = _onlineGeneration;
    session.history.add(trimmed);
    if (session.history.length > 100) session.history.removeAt(0);
    session.historyIndex = session.history.length;
    session.inputController.clear();
    setState(() {
      session.running = true;
      session.cancelAction = _cancelOnline;
      session.pendingStdout = null;
      session.pendingStderr = null;
      _append(
        _TermLine(
          text: initializing ? '连接在线终端...' : '/workspace\$ $trimmed',
          kind: _LineKind.command,
        ),
        session,
      );
    });
    _scrollToBottom(session);
    try {
      await for (final event in _api.terminalEvents(
        token,
        trimmed,
        files: files,
      )) {
        if (!mounted || session.disposed || generation != _onlineGeneration) {
          return;
        }
        setState(() {
          switch (event.type) {
            case TerminalEventType.progress:
              final text = switch (event.stage) {
                'queued' => '排队中：前方 ${(event.position ?? 1) - 1} 个请求',
                'initializing' => '初始化隔离环境...',
                'ready' => '在线终端已就绪',
                'uploading' => '传送项目副本...',
                'running' => initializing ? '检查会话...' : '执行中...',
                'cleaning' => '清理执行进程...',
                _ => '连接中...',
              };
              _append(_TermLine(text: text, kind: _LineKind.info), session);
              if (event.stage == 'ready') session.initialized = true;
            case TerminalEventType.stdout:
              _appendChunk(event.text!, _LineKind.stdout, session);
            case TerminalEventType.stderr:
              _appendChunk(event.text!, _LineKind.stderr, session);
            case TerminalEventType.result:
              session.initialized = true;
              if (!initializing) {
                _append(
                  _TermLine(
                    text: '退出码 ${event.exitCode}',
                    kind: event.exitCode == 0
                        ? _LineKind.info
                        : _LineKind.stderr,
                  ),
                  session,
                );
              }
          }
        });
        _scrollToBottom(session);
      }
    } catch (error) {
      if (!mounted || session.disposed || generation != _onlineGeneration) {
        return;
      }
      _api.close();
      _api = ApiClient();
      setState(() {
        session.initialized = false;
        _append(_TermLine(text: '$error', kind: _LineKind.stderr), session);
      });
      _scrollToBottom(session);
    } finally {
      if (mounted && !session.disposed && generation == _onlineGeneration) {
        setState(() {
          session.running = false;
          session.cancelAction = null;
          session.pendingStdout = null;
          session.pendingStderr = null;
        });
      }
    }
  }

  void _appendChunk(String text, _LineKind kind, _TerminalSession session) {
    final pending = kind == _LineKind.stdout
        ? session.pendingStdout
        : session.pendingStderr;
    final combined = '${pending?.text ?? ''}$text';
    if (pending != null) session.outputLines.remove(pending);
    final lines = combined.split('\n');
    for (final line in lines.take(lines.length - 1)) {
      _append(_TermLine(text: line.replaceAll('\r', ''), kind: kind), session);
    }
    final last = lines.last.isEmpty
        ? null
        : _TermLine(text: lines.last, kind: kind);
    if (last != null) _append(last, session);
    if (kind == _LineKind.stdout) {
      session.pendingStdout = last;
    } else {
      session.pendingStderr = last;
    }
  }

  Future<void> _cancelOnline() async {
    _onlineGeneration++;
    _api.close();
    _api = ApiClient();
    final index = _sessions.indexWhere((session) => session.online);
    if (index < 0 || !mounted) return;
    final session = _sessions[index];
    setState(() {
      session.initialized = false;
      session.cancelAction = null;
      session.running = true;
      session.pendingStdout = null;
      session.pendingStderr = null;
      _append(_TermLine(text: '回收在线会话...', kind: _LineKind.info), session);
    });
    try {
      final token = _onlineToken ?? widget.auth.token;
      if (token != null) await _api.resetTerminal(token);
      if (mounted && !session.disposed) {
        setState(
          () => _append(
            _TermLine(text: '在线会话已回收', kind: _LineKind.info),
            session,
          ),
        );
      }
    } catch (error) {
      if (mounted && !session.disposed) {
        setState(
          () => _append(
            _TermLine(text: '$error', kind: _LineKind.stderr),
            session,
          ),
        );
      }
    } finally {
      if (mounted && !session.disposed) setState(() => session.running = false);
      _scrollToBottom(session);
    }
  }

  Future<void> _resetOnline() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('重置终端会话？'),
        content: const Text('终端临时文件将被清除，云项目不受影响。'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('取消'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('重置'),
          ),
        ],
      ),
    );
    if (mounted && confirmed == true) await _cancelOnline();
  }

  void _append(_TermLine line, [_TerminalSession? target]) {
    final session = target ?? _session;
    session.outputLines.add(line);
    if (session.outputLines.length > _maxLines) {
      session.outputLines.removeRange(
        0,
        session.outputLines.length - _maxLines,
      );
    }
  }

  void _scrollToBottom([_TerminalSession? target]) {
    final controller = (target ?? _session).listController;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (controller.hasClients) {
        controller.jumpTo(controller.position.maxScrollExtent);
      }
    });
  }

  void _submit() {
    final text = _inputController.text;
    _inputController.clear();
    _run(text);
  }

  KeyEventResult _onKey(FocusNode node, KeyEvent event) {
    if (event is! KeyDownEvent) return KeyEventResult.ignored;
    if (event.logicalKey == LogicalKeyboardKey.arrowUp &&
        _history.isNotEmpty &&
        _historyIndex > 0) {
      _historyIndex--;
      _inputController.text = _history[_historyIndex];
      _inputController.selection = TextSelection.collapsed(
        offset: _inputController.text.length,
      );
      return KeyEventResult.handled;
    }
    if (event.logicalKey == LogicalKeyboardKey.arrowDown &&
        _historyIndex < _history.length) {
      _historyIndex++;
      _inputController.text = _historyIndex == _history.length
          ? ''
          : _history[_historyIndex];
      _inputController.selection = TextSelection.collapsed(
        offset: _inputController.text.length,
      );
      return KeyEventResult.handled;
    }
    return KeyEventResult.ignored;
  }

  /// 运行按钮：接管一个外部进程，持续回显输出。
  void attachProcess(String title, Process process) {
    // 记下来，退出页面时可以 kill 掉还在跑的进程。
    _currentProcess = process;
    attachOutput(
      title: title,
      stdout: process.stdout
          .transform(systemEncoding.decoder)
          .transform(const LineSplitter()),
      stderr: process.stderr
          .transform(systemEncoding.decoder)
          .transform(const LineSplitter()),
      exitCode: process.exitCode,
    );
  }

  /// Attaches a process already owned by a [ProcessSupervisor].
  void attachManagedProcess(String title, ManagedProcess process) {
    final session = _session;
    session.currentManagedProcess = process;
    attachOutput(
      title: title,
      stdout: process.stdout
          .transform(systemEncoding.decoder)
          .transform(const LineSplitter()),
      stderr: process.stderr
          .transform(systemEncoding.decoder)
          .transform(const LineSplitter()),
      exitCode: process.exitCode,
      cancel: process.cancel,
    );
  }

  /// 运行按钮：接管任意一对输出流。
  ///
  /// 外部进程和「应用内运行时」（语言 App 自带的解释器/编译器）都走这里，
  /// 终端面板不关心输出到底来自子进程还是当前 isolate。
  Future<int> attachOutput({
    required String title,
    required Stream<String> stdout,
    required Stream<String> stderr,
    required Future<int> exitCode,
    Future<void> Function()? cancel,
  }) {
    final l10n = StudioLocalizations.of(context);
    final session = _session;
    session.cancelAction = cancel;
    setState(() {
      _append(_TermLine(text: '▶ $title', kind: _LineKind.info), session);
      session.running = true;
    });
    _scrollToBottom(session);
    return () async {
      final outDone = stdout.listen((line) {
        if (!mounted || session.disposed) return;
        setState(
          () => _append(_TermLine(text: line, kind: _LineKind.stdout), session),
        );
        _scrollToBottom(session);
      }).asFuture<void>();
      final errDone = stderr.listen((line) {
        if (!mounted || session.disposed) return;
        setState(
          () => _append(_TermLine(text: line, kind: _LineKind.stderr), session),
        );
        _scrollToBottom(session);
      }).asFuture<void>();
      await Future.wait([outDone, errDone]);
      final code = await exitCode;
      session.currentProcess = null;
      session.currentManagedProcess = null;
      session.cancelAction = null;
      if (!mounted || session.disposed) return code;
      setState(() {
        _append(
          _TermLine(
            text: l10n.runEnded(code),
            kind: code == 0 ? _LineKind.info : _LineKind.stderr,
          ),
          session,
        );
        session.running = false;
      });
      _scrollToBottom(session);
      return code;
    }();
  }

  /// 追加调试输出行（Web 预览 console 转发）。
  void appendDebug(String text) {
    setState(() {
      _append(_TermLine(text: text, kind: _LineKind.debug));
    });
    _scrollToBottom();
  }

  /// 追加系统提示行。
  void appendSystem(String text) {
    setState(() {
      _append(_TermLine(text: text, kind: _LineKind.info));
    });
    _scrollToBottom();
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final l10n = StudioLocalizations.of(context);
    if (_collapsed || widget.compact) {
      return GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: widget.compact
            ? null
            : () {
                setState(() => _collapsed = false);
                widget.onCollapseChanged?.call(false);
              },
        child: Container(
          height: 36,
          color: scheme.surfaceContainerHigh,
          padding: const EdgeInsets.symmetric(horizontal: 12),
          child: Row(
            children: [
              Icon(Icons.terminal, size: 16, color: scheme.primary),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  widget.compact ? l10n.terminal : l10n.terminalCollapsed,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(context).textTheme.labelMedium?.copyWith(
                    color: scheme.onSurfaceVariant,
                  ),
                ),
              ),
              const Spacer(),
              IconButton(
                tooltip: l10n.close,
                visualDensity: VisualDensity.compact,
                constraints: const BoxConstraints.tightFor(
                  width: 36,
                  height: 36,
                ),
                padding: EdgeInsets.zero,
                onPressed: widget.onClose,
                icon: const Icon(Icons.close, size: 18),
              ),
            ],
          ),
        ),
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (widget.onResizeDelta != null)
          GestureDetector(
            behavior: HitTestBehavior.opaque,
            onVerticalDragUpdate: (details) =>
                widget.onResizeDelta!(-details.delta.dy),
            child: Container(
              height: 8,
              color: scheme.surfaceContainerHighest,
              child: Center(
                child: Container(
                  width: 42,
                  height: 2,
                  decoration: BoxDecoration(
                    color: scheme.onSurfaceVariant,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
            ),
          ),
        Container(
          height: 36,
          padding: const EdgeInsets.symmetric(horizontal: 8),
          color: scheme.surfaceContainerHigh,
          child: Row(
            children: [
              Expanded(child: _buildSessionTabs(context)),
              if (_running)
                const SizedBox(
                  width: 14,
                  height: 14,
                  child: CircularProgressIndicator(strokeWidth: 2),
                ),
              if (widget.onlineEnabled && !_session.online)
                IconButton(
                  tooltip: '在线终端',
                  visualDensity: VisualDensity.compact,
                  constraints: const BoxConstraints.tightFor(
                    width: 36,
                    height: 36,
                  ),
                  padding: EdgeInsets.zero,
                  onPressed: _preparing ? null : () => unawaited(showOnline()),
                  icon: const Icon(Icons.cloud_outlined, size: 18),
                ),
              if (_session.cancelAction != null)
                IconButton(
                  tooltip: '停止',
                  visualDensity: VisualDensity.compact,
                  constraints: const BoxConstraints.tightFor(
                    width: 36,
                    height: 36,
                  ),
                  padding: EdgeInsets.zero,
                  onPressed: () => unawaited(_session.cancelAction!()),
                  icon: const Icon(Icons.stop, size: 18),
                ),
              SizedBox(
                width: 36,
                height: 36,
                child: PopupMenuButton<String>(
                  tooltip: '终端操作',
                  padding: EdgeInsets.zero,
                  icon: const Icon(Icons.more_vert, size: 18),
                  onSelected: (action) {
                    switch (action) {
                      case 'clear':
                        setState(() {
                          _session.outputLines.clear();
                          _session.pendingStdout = null;
                          _session.pendingStderr = null;
                        });
                      case 'new':
                        _newSession();
                      case 'reset':
                        unawaited(_resetOnline());
                    }
                  },
                  itemBuilder: (context) => [
                    const PopupMenuItem(
                      value: 'clear',
                      child: Row(
                        children: [
                          Icon(Icons.clear_all, size: 18),
                          SizedBox(width: 8),
                          Text('清屏'),
                        ],
                      ),
                    ),
                    if (!_session.online)
                      PopupMenuItem(
                        value: 'new',
                        enabled: !_preparing,
                        child: Row(
                          children: [
                            const Icon(Icons.add, size: 18),
                            const SizedBox(width: 8),
                            Text(l10n.newTerminal),
                          ],
                        ),
                      ),
                    if (_session.online)
                      PopupMenuItem(
                        value: 'reset',
                        enabled: !_running && !_preparing,
                        child: const Row(
                          children: [
                            Icon(Icons.restart_alt, size: 18),
                            SizedBox(width: 8),
                            Text('重置在线会话'),
                          ],
                        ),
                      ),
                  ],
                ),
              ),
              IconButton(
                tooltip: l10n.close,
                visualDensity: VisualDensity.compact,
                constraints: const BoxConstraints.tightFor(
                  width: 36,
                  height: 36,
                ),
                padding: EdgeInsets.zero,
                onPressed: () {
                  setState(() => _collapsed = true);
                  widget.onCollapseChanged?.call(true);
                },
                icon: const Icon(Icons.keyboard_arrow_down, size: 20),
              ),
              IconButton(
                tooltip: l10n.close,
                visualDensity: VisualDensity.compact,
                constraints: const BoxConstraints.tightFor(
                  width: 36,
                  height: 36,
                ),
                padding: EdgeInsets.zero,
                onPressed: widget.onClose,
                icon: const Icon(Icons.close, size: 18),
              ),
            ],
          ),
        ),
        Divider(height: 1, thickness: 1, color: scheme.outlineVariant),
        Expanded(
          child: ListView.builder(
            controller: _listController,
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            itemCount: _outputLines.length,
            itemBuilder: (context, i) {
              final line = _outputLines[i];
              return SelectableText(
                line.text,
                style: TextStyle(
                  fontFamily: EditorFonts.bundledFamily,
                  fontFamilyFallback: EditorFonts.fallbacks,
                  fontSize: 12.5,
                  height: 1.45,
                  color: switch (line.kind) {
                    _LineKind.command => scheme.primary,
                    _LineKind.stderr => scheme.error,
                    _LineKind.info => scheme.onSurfaceVariant,
                    _LineKind.debug => scheme.tertiary,
                    _LineKind.stdout => scheme.onSurface,
                  },
                ),
              );
            },
          ),
        ),
        Divider(height: 1, thickness: 1, color: scheme.outlineVariant),
        Focus(
          onKeyEvent: _onKey,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            child: Row(
              children: [
                Flexible(
                  child: Text(
                    _prompt,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontFamily: EditorFonts.bundledFamily,
                      fontSize: 12,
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
                    style: const TextStyle(
                      fontFamily: EditorFonts.bundledFamily,
                      fontSize: 13,
                    ),
                    decoration: InputDecoration(
                      isCollapsed: true,
                      border: InputBorder.none,
                      counterText: '',
                      hintText: null,
                    ),
                    onSubmitted: (_) => _submit(),
                  ),
                ),
                IconButton(
                  tooltip: l10n.execute,
                  onPressed: _running ? null : _submit,
                  icon: const Icon(Icons.play_arrow, size: 20),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  String get _prompt => _session.online
      ? '/workspace\$'
      : Platform.isWindows
      ? '${p.normalize(widget.workingDirectory)}>'
      : '${p.normalize(widget.workingDirectory)}\$';

  Widget _buildSessionTabs(BuildContext context) {
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Row(
        children: [
          for (var index = 0; index < _sessions.length; index++)
            Padding(
              padding: const EdgeInsets.only(right: 4),
              child: InputChip(
                label: Text(
                  _sessions[index].online ? '在线' : '本地 ${_sessions[index].id}',
                ),
                avatar: Icon(
                  _sessions[index].online
                      ? Icons.cloud_outlined
                      : Icons.terminal,
                  size: 14,
                ),
                selected: index == _selectedSessionIndex,
                visualDensity: VisualDensity.compact,
                onSelected: _preparing ? null : (_) => _selectSession(index),
                onDeleted:
                    _sessions.length == 1 ||
                        _sessions[index].online ||
                        _preparing
                    ? null
                    : () => _closeSession(index),
              ),
            ),
        ],
      ),
    );
  }
}

class _TerminalSession {
  _TerminalSession({required this.id, this.online = false});

  final int id;
  final bool online;
  bool initialized = false;
  bool disposed = false;
  _TermLine? pendingStdout;
  _TermLine? pendingStderr;
  final outputLines = <_TermLine>[];
  final inputController = TextEditingController();
  final listController = ScrollController();
  final history = <String>[];
  var historyIndex = -1;
  var running = false;
  Process? currentProcess;
  ManagedProcess? currentManagedProcess;
  Future<void> Function()? cancelAction;

  void dispose() {
    disposed = true;
    final cancel = cancelAction;
    if (cancel != null && !online) unawaited(cancel());
    final managed = currentManagedProcess;
    if (managed != null) unawaited(managed.cancel());
    currentProcess?.kill();
    inputController.dispose();
    listController.dispose();
  }
}

enum _LineKind { command, stdout, stderr, info, debug }

class _TermLine {
  const _TermLine({required this.text, required this.kind});

  final String text;
  final _LineKind kind;
}
