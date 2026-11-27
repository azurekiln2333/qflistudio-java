import java.io.IOException;
import java.util.Map;
import java.util.TreeMap;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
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
        Path dir = Files.createTempDirectory("qfli-lines-");
        try {
            Path log = dir.resolve("app.log");
            Files.writeString(log, "INFO start\nWARN slow\nERROR disk full\n",
                    StandardCharsets.UTF_8);
            List<String> lines = Files.readAllLines(log, StandardCharsets.UTF_8);
            System.out.println("lines=" + lines.size());
            for (int i = 0; i < lines.size(); i++) {
                System.out.println((i + 1) + ": " + lines.get(i));
            }
            long errors = lines.stream().filter(line -> line.startsWith("ERROR")).count();
            System.out.println("errors=" + errors);
            Path blank = dir.resolve("blank.txt");
            Files.writeString(blank, "a\n\nb\n");
            System.out.println("blankKept=" + Files.readAllLines(blank).size());
            Map<String, Long> counts = new TreeMap<>(); for (String line : lines) { counts.merge(line.split(" ")[0], 1L, Long::sum); } counts.forEach((k, v) -> System.out.println(k + "=" + v));
            require(counts.get("ERROR") == 1L && counts.get("INFO") == 1L && counts.get("WARN") == 1L, "exercise167 each level appears once");
            require(counts.keySet().toString().equals("[ERROR, INFO, WARN]"), "exercise167 the TreeMap keys print in level order");
            List<String> withBlank = List.of("INFO a", "", "INFO b");
            Map<String, Long> blankCounts = new TreeMap<>();
            for (String line : withBlank) { blankCounts.merge(line.split(" ")[0], 1L, Long::sum); }
            require(blankCounts.get("") == 1L && blankCounts.get("INFO") == 2L, "exercise167 a blank line yields the empty first token");
            require(blankCounts.keySet().toString().equals("[, INFO]"), "exercise167 the empty key sorts before INFO");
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