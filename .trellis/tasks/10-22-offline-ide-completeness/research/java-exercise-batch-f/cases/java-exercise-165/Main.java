import java.io.IOException;
import java.nio.file.FileVisitResult;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.SimpleFileVisitor;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Stream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws IOException {
        Path root = Files.createTempDirectory("qfli-visit-");
        try {
            Files.createDirectories(root.resolve("src/main"));
            Files.writeString(root.resolve("src/main/App.java"), "class App {}");
            Files.writeString(root.resolve("build.gradle"), "plugins {}");
            List<String> dirs = new ArrayList<>();
            List<String> files = new ArrayList<>();
            Files.walkFileTree(root, new SimpleFileVisitor<Path>() {
                @Override
                public FileVisitResult preVisitDirectory(Path dir, BasicFileAttributes attrs) {
                    if ("main".equals(String.valueOf(dir.getFileName()))) {
                        return FileVisitResult.SKIP_SUBTREE;
                    }
                    if (!dir.equals(root)) {
                        dirs.add(root.relativize(dir).toString().replace('\\', '/'));
                    }
                    return FileVisitResult.CONTINUE;
                }

                @Override
                public FileVisitResult visitFile(Path file, BasicFileAttributes attrs) {
                    String name = root.relativize(file).toString().replace('\\', '/');
                    files.add(name + ":" + attrs.size());
                    return FileVisitResult.CONTINUE;
                }
            });
            Collections.sort(dirs);
            Collections.sort(files);
            System.out.println("dirs=" + dirs);
            System.out.println("files=" + files);
            require(dirs.equals(List.of("src")), "exercise165 main is not listed because the skip happens before the add");
            require(files.equals(List.of("build.gradle:10")), "exercise165 the skipped subtree contributes no file");
            require(files.stream().noneMatch(entry -> entry.startsWith("src/main/App.java")), "exercise165 App.java is never visited");
        } finally {
            cleanup(root);
        }
    }

    static void cleanup(Path root) {
        try (Stream<Path> walk = Files.walk(root)) {
            walk.sorted(Comparator.reverseOrder()).forEach(Main::deleteIfPossible);
        } catch (IOException error) {
            root.toFile().deleteOnExit();
        }
    }

    static void deleteIfPossible(Path path) {
        try {
            Files.deleteIfExists(path);
        } catch (IOException error) {
            path.toFile().deleteOnExit();
        }
    }
}