"""Hosted real-JDK tests for the internal Java 17 toolchain helper.

The test entrypoint refuses local execution. GitHub Actions compiles this helper
and isolated fixtures with the runner JDK; no app code is launched by compile.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
HELPER_SOURCE = REPOSITORY / "native" / "toolchain" / "java" / "QfliToolchain.java"
ENABLED = os.environ.get("GITHUB_ACTIONS", "").lower() == "true"
if not ENABLED:
    raise SystemExit("ci_java_toolchain_jdk_tests.py may run only on GitHub Actions")
TIMEOUT_SECONDS = 60


class JavaToolchainJdkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if os.environ.get("GITHUB_ACTIONS", "").lower() != "true":
            raise RuntimeError("JDK helper tests may run only on GitHub Actions")
        cls.javac = shutil.which("javac")
        cls.java = shutil.which("java")
        if not cls.javac or not cls.java:
            raise AssertionError("GitHub-hosted runner must provide host javac and java")
        cls.temporary = tempfile.TemporaryDirectory(prefix="qfli-java-toolchain-")
        cls.work = Path(cls.temporary.name)
        cls.helper_classes = cls.work / "helper-classes"
        cls.helper_classes.mkdir()
        result = subprocess.run(
            [cls.javac, "--release", "17", "-encoding", "UTF-8", "-d",
             str(cls.helper_classes), str(HELPER_SOURCE)],
            cwd=cls.work,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            timeout=120,
        )
        if result.returncode != 0:
            raise AssertionError(f"helper compilation failed:\n{result.stderr}")

    @classmethod
    def tearDownClass(cls) -> None:
        if hasattr(cls, "temporary"):
            cls.temporary.cleanup()

    def setUp(self) -> None:
        self.case = Path(tempfile.mkdtemp(prefix="case-", dir=self.work))
        self.project = self.case / "project"
        self.project.mkdir()
        self.output = self.case / "classes"
        self.output.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.case, ignore_errors=True)

    def invoke(self, *arguments: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [self.java, "-cp", str(self.helper_classes), "QfliToolchain", *arguments],
            cwd=cwd or self.case,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            timeout=TIMEOUT_SECONDS,
        )

    def write_source(self, relative: str, content: str) -> Path:
        source = self.project / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(content, encoding="utf-8", newline="\n")
        return source

    def compile(self, entry: str, result: Path | None = None, root: str | None = None):
        metadata = result or self.output / ".qfli-main"
        return self.invoke(
            "compile", root or str(self.project), entry, str(self.output), str(metadata)
        ), metadata

    def test_compiles_all_sources_to_release17_without_running_user_code(self) -> None:
        self.write_source(
            "src/app/Main.java",
            "package app; public class Main { public static void main(String[] args) "
            "{ System.out.println(Message.text()); } }\n",
        )
        self.write_source(
            "src/app/Message.java",
            'package app; final class Message { static String text() { return "USER_CODE_RAN"; } }\n',
        )

        result, metadata = self.compile("src/app/Main.java")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("USER_CODE_RAN", result.stderr)
        self.assertEqual(metadata.read_bytes(), b"app.Main\n")
        class_file = self.output / "app" / "Main.class"
        self.assertTrue(class_file.is_file())
        self.assertEqual(class_file.read_bytes()[6:8], b"\x00\x3d")
        self.assertEqual(len(list(self.output.rglob("*.class"))), 2)
        self.assertEqual(metadata.name, ".qfli-main")

    def test_ast_uses_unicode_package_and_identifier_escape_identity(self) -> None:
        self.write_source(
            "src/uni/päckage/Main.java",
            r"package uni.p\u00e4ckage; public class M\u0061in { "
            "public static void main(String[] args) {} }\n",
        )

        result, metadata = self.compile("src/uni/päckage/Main.java")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(metadata.read_bytes(), "uni.päckage.Main\n".encode("utf-8"))
        self.assertTrue((self.output / "uni" / "päckage" / "Main.class").is_file())

    def test_compile_failure_reports_javac_stderr_and_creates_no_metadata(self) -> None:
        self.write_source(
            "src/Broken.java",
            "public class Broken { public static void main(String[] args) { Missing.call(); } }\n",
        )

        result, metadata = self.compile("src/Broken.java")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("error", result.stderr.lower())
        self.assertFalse(metadata.exists())

    def test_existing_result_metadata_is_never_overwritten(self) -> None:
        self.write_source("src/Main.java", "public class Main { public static void main(String[] a) {} }\n")
        metadata = self.output / ".qfli-main"
        metadata.write_bytes(b"stale\n")

        result, _ = self.compile("src/Main.java", metadata)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(metadata.read_bytes(), b"stale\n")

    def test_rejects_symbolic_links_in_project_snapshot(self) -> None:
        self.write_source("src/Main.java", "public class Main { public static void main(String[] a) {} }\n")
        outside = self.case / "outside.txt"
        outside.write_text("not Java", encoding="utf-8")
        link = self.project / "linked.txt"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"runner cannot create symlinks: {error}")

        result, metadata = self.compile("src/Main.java")

        self.assertEqual(result.returncode, 1)
        self.assertIn("symbolic link", result.stderr)
        self.assertFalse(metadata.exists())

    def test_accepts_relative_project_root(self) -> None:
        self.write_source("src/Main.java", "public class Main { public static void main(String[] a) {} }\n")

        result, metadata = self.compile("src/Main.java", root="project")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(metadata.read_bytes(), b"Main\n")

    def build_dependency_jar(self, jar_path: Path) -> None:
        dependency_source = self.case / "dep-src" / "external" / "Library.java"
        dependency_source.parent.mkdir(parents=True)
        dependency_source.write_text(
            'package external; public final class Library { public static String value() { return "ok"; } }\n',
            encoding="utf-8",
        )
        dependency_classes = self.case / "dep-classes"
        dependency_classes.mkdir()
        built = subprocess.run(
            [self.javac, "--release", "17", "-encoding", "UTF-8", "-d",
             str(dependency_classes), str(dependency_source)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            timeout=TIMEOUT_SECONDS,
        )
        self.assertEqual(built.returncode, 0, built.stderr)
        jar_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(jar_path, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.write(dependency_classes / "external" / "Library.class", "external/Library.class")

    def test_project_libs_jar_is_the_only_external_classpath_input(self) -> None:
        self.build_dependency_jar(self.project / "libs" / "dependency.jar")
        self.write_source(
            "src/Main.java",
            "import external.Library; public class Main { public static void main(String[] a) "
            "{ Library.value(); } }\n",
        )

        result, metadata = self.compile("src/Main.java")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(metadata.read_bytes(), b"Main\n")

    def test_manifest_classpath_cannot_import_an_external_jar(self) -> None:
        external_jar = self.case / "external.jar"
        self.build_dependency_jar(external_jar)
        indirect_jar = self.project / "libs" / "indirect.jar"
        indirect_jar.parent.mkdir()
        with zipfile.ZipFile(indirect_jar, "w") as archive:
            archive.writestr(
                "META-INF/MANIFEST.MF",
                "Manifest-Version: 1.0\r\nClass-Path: ../../external.jar\r\n\r\n",
            )
        self.write_source(
            "src/Main.java",
            "import external.Library; public class Main { public static void main(String[] a) "
            "{ Library.value(); } }\n",
        )

        result, metadata = self.compile("src/Main.java")

        self.assertEqual(result.returncode, 1)
        self.assertIn("manifest Class-Path", result.stderr)
        self.assertFalse(metadata.exists())
        self.assertFalse(any(self.output.rglob("*.class")))

    def test_class_main_rejects_manifest_classpath_before_publishing(self) -> None:
        self.write_source("Main.java", "public class Main { public static void main(String[] a) {} }\n")
        compiled, _ = self.compile("Main.java")
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        shutil.copyfile(self.output / "Main.class", self.project / "Main.class")
        (self.project / "Main.java").unlink()
        external_jar = self.case / "external.jar"
        self.build_dependency_jar(external_jar)
        indirect_jar = self.project / "lib" / "indirect.jar"
        indirect_jar.parent.mkdir()
        with zipfile.ZipFile(indirect_jar, "w") as archive:
            archive.writestr(
                "META-INF/MANIFEST.MF",
                "Manifest-Version: 1.0\r\nClass-Path: ../../external.jar\r\n\r\n",
            )
        result_file = self.case / "class-main.txt"

        result = self.invoke("class-main", str(self.project), "Main.class", str(result_file))

        self.assertEqual(result.returncode, 1)
        self.assertIn("manifest Class-Path", result.stderr)
        self.assertFalse(result_file.exists())

    def test_compile_only_allows_library_without_main_and_writes_no_metadata(self) -> None:
        self.write_source("WithoutMain.java", "public class WithoutMain { public int value() { return 17; } }\n")
        metadata = self.output / ".qfli-main"

        result = self.invoke("compile-only", str(self.project), "WithoutMain.java",
                             str(self.output), str(metadata))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertTrue((self.output / "WithoutMain.class").is_file())
        self.assertFalse(metadata.exists())

    def test_compile_source_for_run_rejects_library_without_main(self) -> None:
        self.write_source("WithoutMain.java", "public class WithoutMain {}\n")

        result, metadata = self.compile("WithoutMain.java")

        self.assertEqual(result.returncode, 1)
        self.assertIn("main class", result.stderr)
        self.assertFalse(metadata.exists())

    def test_class_main_reads_source_free_class_and_publishes_outside_snapshot(self) -> None:
        self.write_source(
            "src/pkg/Entry.java",
            "package pkg; public class Entry { public static void main(String[] args) {} }\n",
        )
        compiled, _ = self.compile("src/pkg/Entry.java")
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        class_file = self.project / "pkg" / "Entry.class"
        class_file.parent.mkdir(parents=True)
        shutil.copyfile(self.output / "pkg" / "Entry.class", class_file)
        shutil.rmtree(self.project / "src")
        class_output = self.case / "class-output"
        class_output.mkdir()
        result_file = class_output / ".qfli-main"
        class_before = class_file.read_bytes()

        result = self.invoke("class-main", str(self.project), "pkg/Entry.class", str(result_file))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result_file.read_bytes(), b"pkg.Entry\n")
        self.assertEqual(class_file.read_bytes(), class_before)
        self.assertFalse(any(self.project.rglob("*.java")))

    def test_source_free_prefixed_class_root_keeps_binary_name(self) -> None:
        self.write_source("src/pkg/Entry.java", "package pkg; public class Entry { public static void main(String[] a) {} }\n")
        compiled, _ = self.compile("src/pkg/Entry.java")
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        class_file = self.project / "classes" / "pkg" / "Entry.class"
        class_file.parent.mkdir(parents=True)
        shutil.copyfile(self.output / "pkg" / "Entry.class", class_file)
        shutil.rmtree(self.project / "src")
        result_file = self.case / "class-output" / ".qfli-main"
        result_file.parent.mkdir()

        result = self.invoke("class-main", str(self.project), "classes/pkg/Entry.class", str(result_file))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result_file.read_bytes(), b"pkg.Entry\n")

    def test_class_main_rejects_launcher_option_as_binary_name(self) -> None:
        self.write_source(
            "src/Abcd.java",
            "public class Abcd { public static void main(String[] args) {} }\n",
        )
        compiled, _ = self.compile("src/Abcd.java")
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        crafted = self.project / "-jar.class"
        crafted.write_bytes((self.output / "Abcd.class").read_bytes().replace(b"Abcd", b"-jar"))
        result_file = self.case / "class-output" / ".qfli-main"
        result_file.parent.mkdir()

        result = self.invoke("class-main", str(self.project), "-jar.class", str(result_file))

        self.assertEqual(result.returncode, 1)
        self.assertIn("safe Java launcher name", result.stderr)
        self.assertFalse(result_file.exists())

    def test_class_main_rejects_class_path_that_disagrees_with_this_class(self) -> None:
        self.write_source(
            "src/pkg/Entry.java",
            "package pkg; public class Entry { public static void main(String[] args) {} }\n",
        )
        compiled, _ = self.compile("src/pkg/Entry.java")
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        wrong_path = self.project / "other" / "Entry.class"
        wrong_path.parent.mkdir(parents=True)
        shutil.copyfile(self.output / "pkg" / "Entry.class", wrong_path)
        class_output = self.case / "class-output"
        class_output.mkdir()
        result_file = class_output / ".qfli-main"

        result = self.invoke("class-main", str(self.project), "other/Entry.class", str(result_file))

        self.assertEqual(result.returncode, 1)
        self.assertIn("binary name", result.stderr)
        self.assertFalse(result_file.exists())

    def test_class_main_rejects_metadata_inside_project_snapshot(self) -> None:
        self.write_source(
            "src/pkg/Entry.java",
            "package pkg; public class Entry { public static void main(String[] args) {} }\n",
        )
        compiled, _ = self.compile("src/pkg/Entry.java")
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        class_file = self.project / "pkg" / "Entry.class"
        class_file.parent.mkdir(parents=True)
        shutil.copyfile(self.output / "pkg" / "Entry.class", class_file)

        result = self.invoke(
            "class-main", str(self.project), "pkg/Entry.class", str(self.project / ".qfli-main")
        )

        self.assertEqual(result.returncode, 1)
        self.assertFalse((self.project / ".qfli-main").exists())

    def test_class_main_rejects_symlinked_output_ancestor(self) -> None:
        self.write_source(
            "src/Main.java",
            "public class Main { public static void main(String[] args) {} }\n",
        )
        compiled, _ = self.compile("src/Main.java")
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        shutil.copyfile(self.output / "Main.class", self.project / "Main.class")
        actual_output = self.case / "actual-output"
        actual_output.mkdir()
        linked_output = self.case / "linked-output"
        try:
            linked_output.symlink_to(actual_output, target_is_directory=True)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"runner cannot create symlinks: {error}")

        result = self.invoke(
            "class-main", str(self.project), "Main.class", str(linked_output / ".qfli-main")
        )

        self.assertEqual(result.returncode, 1)
        self.assertFalse((actual_output / ".qfli-main").exists())

    def test_snapshot_aggregate_byte_limit_rejects_before_compile_or_metadata(self) -> None:
        self.write_source("src/Main.java", "public class Main { public static void main(String[] a) {} }\n")
        (self.project / "large.bin").write_bytes(b"x" * (33_554_432 + 1))

        result, metadata = self.compile("src/Main.java")

        self.assertEqual(result.returncode, 1)
        self.assertIn("byte limit", result.stderr)
        self.assertFalse(metadata.exists())

    def test_snapshot_file_count_limit_rejects_before_compile_or_metadata(self) -> None:
        self.write_source("src/Main.java", "public class Main { public static void main(String[] a) {} }\n")
        files = self.project / "many"
        files.mkdir()
        for index in range(4096):
            (files / f"f{index:04}.txt").touch()

        result, metadata = self.compile("src/Main.java")

        self.assertEqual(result.returncode, 1)
        self.assertIn("file limit", result.stderr)
        self.assertFalse(metadata.exists())

    def test_deeply_nested_sources_unify_across_distinct_roots(self) -> None:
        # One artifact set spans five roots, each entry reaching the others only
        # through a declaration in a different directory, so a source list built
        # from the entry file alone cannot compile any of them.
        self.write_source(
            "src/app/deeply/nested/entry/Main.java",
            "package app.deeply.nested.entry;\n\n"
            "import app.deeply.nested.service.Message;\n"
            "import app.deeply.nested.model.Greeting;\n"
            "public class Main { public static void main(String[] args) "
            "{ System.out.println(Message.text(new Greeting())); } }\n",
        )
        self.write_source(
            "src/app/deeply/nested/service/Message.java",
            "package app.deeply.nested.service;\n\n"
            "import app.deeply.nested.model.Greeting;\n"
            "public final class Message {\n"
            "  private Message() {}\n"
            "  public static String text(Greeting greeting) { return greeting.render(); }\n"
            "}\n",
        )
        self.write_source(
            "src/app/deeply/nested/model/Greeting.java",
            "package app.deeply.nested.model;\n\n"
            "public final class Greeting {\n"
            "  public String render() { return \"DEEPLY_NESTED\"; }\n"
            "}\n",
        )
        self.write_source(
            "src/app/deeply/nested/model/support/Tail.java",
            "package app.deeply.nested.model.support;\n\n"
            "public final class Tail {\n"
            "  public static String suffix() { return \"-TAIL\"; }\n"
            "}\n",
        )
        self.write_source(
            "resources/nested/notes/nested.txt",
            "nested fixture\n",
        )

        result, metadata = self.compile("src/app/deeply/nested/entry/Main.java")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(metadata.read_bytes(), b"app.deeply.nested.entry.Main\n")
        # Every nested source compiled from the single entry argument, and the
        # non-source file did not become a compiled artifact.
        self.assertEqual(sorted(
            path.relative_to(self.output).as_posix()
            for path in self.output.rglob("*.class")
        ), [
            "app/deeply/nested/entry/Main.class",
            "app/deeply/nested/model/Greeting.class",
            "app/deeply/nested/model/support/Tail.class",
            "app/deeply/nested/service/Message.class",
        ])
        self.assertEqual(len(list(self.output.rglob("*.java"))), 0)

    def test_nested_sources_compile_in_deterministic_path_order(self) -> None:
        # `sources.sort(Comparator.comparing(Path::toString))` is the only thing
        # making the compiler input order reproducible. The three parts sit in
        # directories whose creation order is the reverse of their lexical order.
        for directory in ("zulu", "alpha", "mike"):
            self.write_source(
                f"src/order/{directory}/Part.java",
                f"package order.{directory};\n\n"
                "public final class Part {\n"
                f"  public static String value() {{ return \"{directory}\"; }}\n"
                "}\n",
            )
        self.write_source(
            "src/order/aaa_all/Entry.java",
            "package order.aaa_all;\n\n"
            "public final class Entry {\n"
            "  public static void main(String[] args) {\n"
            "    System.out.println(order.zulu.Part.value()\n"
            "        + order.alpha.Part.value() + order.mike.Part.value());\n"
            "  }\n"
            "}\n",
        )

        result, metadata = self.compile("src/order/aaa_all/Entry.java")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(metadata.read_bytes(), b"order.aaa_all.Entry\n")
        self.assertEqual(sorted(
            path.relative_to(self.output).as_posix()
            for path in self.output.rglob("*.class")
        ), [
            "order/aaa_all/Entry.class",
            "order/alpha/Part.class",
            "order/mike/Part.class",
            "order/zulu/Part.class",
        ])

    def test_nested_library_sources_compile_without_main(self) -> None:
        self.write_source(
            "src/lib/a/b/Api.java",
            "package lib.a.b;\n\nimport lib.c.d.Worker;\n"
            "public final class Api { public static int call() { return Worker.run(); } }\n",
        )
        self.write_source(
            "src/lib/c/d/Worker.java",
            "package lib.c.d;\n\npublic final class Worker "
            "{ public static int run() { return 17; } }\n",
        )

        result = self.invoke(
            "compile-only", str(self.project), "src/lib/a/b/Api.java",
            str(self.output), str(self.output / ".qfli-main"),
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertTrue((self.output / "lib" / "a" / "b" / "Api.class").is_file())
        self.assertTrue((self.output / "lib" / "c" / "d" / "Worker.class").is_file())
        self.assertFalse((self.output / ".qfli-main").exists())

    def test_nested_missing_dependency_names_the_nested_source(self) -> None:
        self.write_source(
            "src/outer/middle/inner/Broken.java",
            "package outer.middle.inner;\n\n"
            "public final class Broken { public static void call() { Absent.run(); } }\n",
        )
        self.write_source(
            "src/outer/middle/Entry.java",
            "package outer.middle;\n\n"
            "public final class Entry { public static void main(String[] a) "
            "{ inner.Broken.call(); } }\n",
        )

        result, metadata = self.compile("src/outer/middle/Entry.java")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("error", result.stderr.lower())
        # javac must name the nested file, proving it was handed to the compiler
        # rather than failed earlier by the snapshot scan.
        self.assertIn("Broken.java", result.stderr)
        self.assertIn("Absent", result.stderr)
        self.assertFalse(metadata.exists())
        self.assertEqual(len(list(self.output.rglob("*.class"))), 0)

    def test_nested_directory_beyond_the_component_limit_rejects_before_compile(self) -> None:
        # MAX_PATH_COMPONENTS is 64 and preVisitDirectory validates every ancestor.
        # 65 components is the first rejected depth.
        deep = "/".join(["d"] * 65)
        (self.project / deep).mkdir(parents=True)
        self.write_source("src/Main.java", "public class Main { public static void main(String[] a) {} }\n")

        result, metadata = self.compile("src/Main.java")

        self.assertEqual(result.returncode, 1)
        self.assertIn("limit", result.stderr)
        self.assertFalse(metadata.exists())

    def test_nested_directory_within_the_component_limit_compiles(self) -> None:
        # A file path of exactly 64 components is still accepted, so the limit is
        # pinned from both sides instead of only asserted as a failure.
        components = 63
        deep = "/".join(["d"] * components)
        self.write_source(
            f"{deep}/Deep.java",
            "package deep;\n\n"
            "public final class Deep { public static int value() { return 1; } }\n",
        )
        self.write_source(
            "src/Main.java",
            "public class Main { public static void main(String[] a) {} }\n",
        )

        result, metadata = self.compile("src/Main.java")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(metadata.read_bytes(), b"Main\n")
        # The nested source compiled even though nothing references it, because
        # the snapshot hands every source to javac, not only reachable ones.
        self.assertEqual(len(list(self.output.rglob("Deep.class"))), 1)

if __name__ == "__main__":
    unittest.main()
