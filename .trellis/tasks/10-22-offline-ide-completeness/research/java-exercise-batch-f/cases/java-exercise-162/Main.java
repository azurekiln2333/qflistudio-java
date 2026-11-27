import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.Comparator;
import java.util.stream.Stream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws IOException {
        Path dir = Files.createTempDirectory("qfli-atomic-");
        try {
            Path target = dir.resolve("config.txt");
            Path staging = dir.resolve("config.txt.tmp");
            for (int v = 1; v <= 3; v++) {
                Files.writeString(staging, "v" + v);
                Files.move(staging, target, StandardCopyOption.ATOMIC_MOVE,
                        StandardCopyOption.REPLACE_EXISTING);
            }
            System.out.println("stagingExists=" + Files.exists(staging));
            System.out.println("lines=" + Files.readAllLines(target, StandardCharsets.UTF_8).size());
            System.out.println("first=" + Files.readAllLines(target, StandardCharsets.UTF_8).get(0));
            require(!Files.exists(staging), "exercise162 the staging file is gone after the final move");
            require(Files.readString(target, StandardCharsets.UTF_8).equals("v3"), "exercise162 the third replacement is the content that remains");
            require(Files.readAllLines(target, StandardCharsets.UTF_8).size() == 1, "exercise162 v3 is a single line");
        } finally {
            cleanup(dir);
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