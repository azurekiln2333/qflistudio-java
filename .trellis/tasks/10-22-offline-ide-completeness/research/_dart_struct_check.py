#!/usr/bin/env python3
"""Structural sanity check for a Dart source file. No Dart toolchain involved.

Checks: balanced braces/brackets/parens outside strings and comments, no tab
indentation, no CRLF, and that every identifier used after `_` is declared.
"""
import io
import re
import sys


def strip_code(text):
    """Return text with comments and string literals blanked out."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '/' and i + 1 < n and text[i + 1] == '/':
            while i < n and text[i] != '\n':
                out.append(' ')
                i += 1
            continue
        if ch == '/' and i + 1 < n and text[i + 1] == '*':
            while i < n and not (text[i] == '*' and i + 1 < n and text[i + 1] == '/'):
                out.append('\n' if text[i] == '\n' else ' ')
                i += 1
            out.append('  ')
            i += 2
            continue
        if ch in "'\"":
            # raw string prefix r''' or '''
            triple = text[i:i + 3]
            if triple in ("'''", '"""'):
                out.extend([' '] * 3)
                i += 3
                while i < n and text[i:i + 3] != triple:
                    out.append('\n' if text[i] == '\n' else ' ')
                    i += 1
                out.extend([' '] * 3)
                i += 3
                continue
            quote = ch
            out.append(' ')
            i += 1
            while i < n and text[i] != quote:
                if text[i] == '\\':
                    out.append(' ')
                    i += 1
                    if i < n:
                        out.append(' ')
                        i += 1
                    continue
                out.append('\n' if text[i] == '\n' else ' ')
                i += 1
            out.append(' ')
            i += 1
            continue
        out.append(ch)
        i += 1
    return ''.join(out)


def main(path):
    raw = io.open(path, 'rb').read()
    problems = []
    if b'\r\n' in raw:
        problems.append('CRLF line endings found')
    text = raw.decode('utf-8')
    if '\t' in text:
        problems.append('tab character found')
    code = strip_code(text)

    for opener, closer, name in (('{', '}', 'brace'), ('(', ')', 'paren'),
                                 ('[', ']', 'bracket')):
        depth = 0
        for ch in code:
            if ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth < 0:
                    problems.append('%s closed too many times' % name)
                    break
        if depth != 0:
            problems.append('%s imbalance: %d' % (name, depth))

    declared = set(re.findall(r'\b(?:static\s+)?(?:const\s+)?(?:final\s+)?'
                              r'(?:[A-Za-z_$][\w$<>?,\s\[\]]*?\s+)?'
                              r'(_[A-Za-z]\w*)\s*[=;({]', code))
    declared |= set(re.findall(r'\b(_[A-Za-z]\w*)\s*\(', code))
    used = set(re.findall(r'\b(_[A-Za-z]\w*)\b', code))
    undeclared = sorted(used - declared)
    if undeclared:
        problems.append('underscore identifiers used but not declared: %s'
                        % ', '.join(undeclared))

    imports = re.findall(r"^import\s+'([^']+)'", text, re.M)
    symbols = {
        'dart:async': ['Completer', 'StreamController', 'Timer', 'unawaited',
                       'StreamSubscription', 'Future'],
        'dart:convert': ['jsonDecode', 'jsonEncode', 'utf8', 'LineSplitter',
                         'Utf8Decoder', 'Converter'],
        'dart:io': ['File', 'Directory', 'FileSystemEntity', 'FileSystemException',
                    'Platform', 'Process', 'ProcessSignal', 'ProcessResult',
                    'IOSink', 'HttpClient', 'Socket', 'stdout', 'stderr'],
        'dart:typed_data': ['Uint8List', 'BytesBuilder'],
    }
    for uri in imports:
        if not uri.startswith('dart:'):
            continue
        names = symbols.get(uri)
        if names is not None and not any(re.search(r'\b%s\b' % n, code) for n in names):
            problems.append('import %r may be unused' % uri)

    print('%s: %d chars, %d imports' % (path, len(text), len(imports)))
    if problems:
        for problem in problems:
            print('  PROBLEM: %s' % problem)
        return 1
    print('  structural check OK')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))