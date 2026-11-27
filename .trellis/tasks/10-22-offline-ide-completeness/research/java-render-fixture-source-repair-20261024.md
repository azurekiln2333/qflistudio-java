# Java render fixture source repair — October 24, 2026

Scope: only `qfli_studio_core/test/java_content_render_test.dart` and this report.
No public-core product, UI, assets, authoring, index or process/device changes.
The actual failed run is Java integration Web505-Java514, report directory
`research/java-integration-20261024T034407802141Z`; command-5.log records core Java
integrity19PASS, import-dialog1PASS and render6FAIL. These failures are retained.

## Verified source root cause

The six profile declarations (seven runtime test cases because the intermediate/
advanced loop runs twice) used `StudioProfile(id: 'java', ...)` without productKey.
`services/studio_profile.dart` defaults that independent field to
`StudioProductCatalog.qfliStudioKey`. `content/local_content_adapter.dart::_filter`
and `pages/local_content_pages.dart::_ExampleCodeTabState._loadExamples` correctly
treat that key as all-language curriculum. `id` is not the product-content key.
Production `qfli_java/lib/main.dart` already sets `StudioProductCatalog.jvmxKey`.

The setup's `javaExamples` and `javaTutorial` are separately queried with explicit
language and no product key, so they contain Java models. The mounted pages,
however, used the accidental main profile. Their first rows can therefore belong
to another language and the first Java example need not be in the viewport;
tapping the first tutorial row does not select the Java lesson whose objective is
asserted later. This explains the fixture/model identity mismatch without a shared
page change. The historical no-Scrollable stack is retained; no runtime claim is
made that this source correction alone resolves every downstream stack.

A second verified fixture weakness was detail readiness: the helper accepted any
TextField, while the catalog itself now has the `content-query` TextField. A failed
navigation could satisfy the old detail predicate. Both actual detail routes use
`CodeSnippet`; the repaired predicate requires that widget.

## Changes

- Set `productKey: StudioProductCatalog.jvmxKey` in all six profile declarations,
  covering all seven runtime cases, including the import-dialog fixture.
- Restore the prior StudioProfile singleton after each test.
- Select each first tutorial lesson by its exact authored title rather than an
  arbitrary first ListTile; the inline tutorial wait also requires that title.
- Require CodeSnippet before capturing detail images. Existing Java280 count,
  objective/pitfall, inline-output provenance/placement and import-name assertions
  remain unchanged. No arbitrary extra delay, synthetic repository or bypass was
  introduced.

## Source verification and remaining gate

Python inspection confirms six declarations each have exactly one JVMX key,
all original content/output assertions remain, and the catalog TextField cannot
satisfy the new detail predicate. Scoped `git diff --check` passed.
Frozen test SHA256:
`3c1435397d24f739d8ac9f43b8b9ace78e2a15625033d874be05d2e9ce39f225`.

Dart analysis/formatter, Flutter render execution and OHOS checks are UNRUN. No
SDK/JDK/Flutter/WSL/device process was started. Root must run the owned format and
full render test in a fresh named host window; only that result can clear the six
retained rendering failures. No primary content/runtime evidence was refreshed.
