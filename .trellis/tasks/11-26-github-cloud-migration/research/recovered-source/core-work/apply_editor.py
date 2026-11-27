from pathlib import Path
import shutil

stage = Path('<historical-java-core-work>/editor')
core = Path('<historical-core-root>')
for name in ['lib/app.dart', 'lib/editor/editor_page.dart',
             'lib/editor/retained_editor_host.dart',
             'lib/widgets/code_snippet.dart', 'test/retained_editor_test.dart']:
    shutil.copyfile(stage / name, core / name)

home = core / 'lib/pages/home_page.dart'
text = home.read_text(encoding='utf-8')
old = '''    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => EditorPage(
          project: project,
          auth: widget.auth,
          store: widget.store,
          settings: widget.settings,
          initialOpenPath: initialOpenFile,
        ),
      ),
    );'''
new = '''    await openEditorPage(
      context,
      project: project,
      auth: widget.auth,
      store: widget.store,
      settings: widget.settings,
      initialOpenPath: initialOpenFile,
    );'''
assert text.count(old) == 1, 'Home editor launch anchor changed'
text = text.replace(old, new).replace("import '../editor/editor_page.dart';",
                                    "import '../editor/retained_editor_host.dart';")
assert text.count('repository: _sharedContentRepository,') == 2
home.write_text(text, encoding='utf-8')
print('Applied retained editor; preserved shared content repository.')
