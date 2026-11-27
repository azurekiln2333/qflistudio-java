import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Comparator;
import java.util.stream.Stream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws IOException {
        Path dir = Files.createTempDirectory("qfli-exercise161-");
        try {
            Path sub = Files.createDirectories(dir.resolve("sub")); Path child = sub.resolve("note.txt"); Files.writeString(child, "练习", StandardCharsets.UTF_8); require(Files.readString(child, StandardCharsets.UTF_8).equals("练习"), "written child"); Files.delete(child); require(!Files.exists(child), "child deleted first"); Files.delete(sub);
            require(!Files.exists(sub), "sub deleted");
        } finally {
            cleanup(dir);
        }
        require(!Files.exists(dir), "root cleaned");
        System.out.println("exercise161=OK");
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
