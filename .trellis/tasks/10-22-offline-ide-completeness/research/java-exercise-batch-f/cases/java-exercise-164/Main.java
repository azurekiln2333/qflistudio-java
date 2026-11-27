import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.Stream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws IOException {
        Path root = Files.createTempDirectory("qfli-walk-");
        try {
            Path deep = Files.createDirectories(root.resolve("a/b"));
            Path other = Files.createDirectories(root.resolve("c"));
            Files.writeString(root.resolve("readme.txt"), "root");
            Files.writeString(deep.resolve("deep.txt"), "deep");
            Files.writeString(other.resolve("data.bin"), "bin");
            try (Stream<Path> walk = Files.walk(root)) {
                List<String> names = walk
                        .filter(path -> !path.equals(root))
                        .map(path -> root.relativize(path).toString().replace('\\', '/'))
                        .sorted()
                        .collect(Collectors.toList());
                System.out.println("entries=" + names.size());
                names.forEach(name -> System.out.println(" - " + name));
            }
            try (Stream<Path> shallow = Files.walk(root, 1)) {
                System.out.println("depth1=" + shallow.count());
            }
            try (Stream<Path> textWalk = Files.walk(root)) {
                List<String> textNames = textWalk
                        .filter(Files::isRegularFile)
                        .filter(path -> path.toString().endsWith(".txt"))
                        .map(path -> root.relativize(path).toString().replace('\\', '/'))
                        .sorted()
                        .collect(Collectors.toList());
                System.out.println("textNames=" + textNames);
                require(textNames.equals(List.of("a/b/deep.txt", "readme.txt")), "exercise164 only the two text files are listed");
            }
            try (Stream<Path> sizeWalk = Files.walk(root)) {
                long totalBytes = sizeWalk
                        .filter(Files::isRegularFile)
                        .filter(path -> path.toString().endsWith(".txt"))
                        .mapToLong(path -> {
                            try {
                                return Files.size(path);
                            } catch (IOException error) {
                                return 0;
                            }
                        })
                        .sum();
                System.out.println("textBytes=" + totalBytes);
                require(totalBytes == 8L, "exercise164 the two text files hold eight bytes");
            }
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