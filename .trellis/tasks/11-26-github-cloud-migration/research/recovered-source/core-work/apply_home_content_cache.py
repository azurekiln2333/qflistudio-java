from pathlib import Path

core_home = Path('<historical-core-root>/lib/pages/home_page.dart')
source = core_home.read_text(encoding='utf-8')
import_anchor = "import '../editor/editor_page.dart';"
field_anchor = '  final _examples = ExampleCodeStore();'
old_repository = 'repository: StudioProfile.current?.contentRepositoryFactory?.call(),'
if source.count(import_anchor) != 1 or source.count(field_anchor) != 1 or source.count(old_repository) != 2:
    raise SystemExit('Home repository-cache anchors differ; inspect before applying.')
source = source.replace(import_anchor,
    "import '../content/asset_content_repository.dart';\n"
    "import '../content/content_repository.dart';\n" + import_anchor, 1)
source = source.replace(field_anchor, field_anchor + '\n'
    '  ContentRepository? _contentRepository;\n\n'
    '  // Tutorial and example tabs share one lazy asset load and parse.\n'
    '  ContentRepository get _sharedContentRepository =>\n'
    '      _contentRepository ??=\n'
    '          StudioProfile.current?.contentRepositoryFactory?.call() ??\n'
    '          AssetContentRepository();', 1)
source = source.replace(old_repository, 'repository: _sharedContentRepository,')
core_home.write_text(source, encoding='utf-8', newline='')
print('Applied one shared content repository per HomePage.')
