# README localization

The user-facing README set contains `README.md` in English,
`docs/README.zh-CN.md` in Simplified Chinese, and `docs/README.zh-TW.md` in
Taiwan Traditional Chinese. Link all three from each README.

## Before writing

- Read `pubspec.yaml`, the relevant application source, native manifests, and
  published release metadata.
- Use the application title from the native app label and product profile.
- Confirm platform and ABI support from package configuration and approved
  product scope.
- Describe actual release assets. Do not describe source archives as app
  installers.
- Keep commands, paths, environment keys, and technical identifiers literal.
- Keep dated verification records in developer documentation.

## Content

- Keep the three user READMEs aligned in facts, scope, and section order.
- Use the application title and product name without translation.
- List features in terms of what users can do.
- Describe current platforms and prerequisites directly.
- Use three to five in-app steps for getting started.
- State permissions and network behavior precisely.
- Keep unsupported items to five or fewer.
- End with the localized developer-documentation link.
- Keep build, test, CI, signing, and acceptance records in `docs/development.md`.

## Controlled Chinese

Use the approved Chinese-smooth mode for both Chinese READMEs.

- Use active voice and one action per sentence.
- Keep explanatory sentences at or below 40 characters.
- Remove filler verbs, empty phrases, and marketing claims.
- Do not join actions with semicolons.
- Keep Traditional Chinese natural to Taiwan usage.
- Review translation parity and Markdown links manually.

GitHub Actions runs the mechanical first check. The workstation must not run
the linter. Check only the two Chinese user READMEs:

```bash
python scripts/ste-lint-zh.py --mode smooth docs/README.zh-CN.md docs/README.zh-TW.md
```

The source checker must accept `--mode smooth` before this workflow command is
enabled. Do not include the English README in the Chinese lint job.

## Review

Review feature and platform claims against the current source and release
metadata. Confirm that all three README files use the same product facts.
Check relative links from each file's directory. Preserve historical detail in
developer documentation without presenting old delivery plans as current
release assets.
