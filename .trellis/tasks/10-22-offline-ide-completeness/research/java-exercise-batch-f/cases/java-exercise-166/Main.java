import java.io.IOException;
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
        Path dir = Files.createTempDirectory("qfli-mismatch-");
        try {
            Path left = dir.resolve("left.txt");
            Path right = dir.resolve("right.txt");
            Files.writeString(left, "hello world");
            Files.writeString(right, "hello world");
            System.out.println("equal=" + (Files.mismatch(left, right) == -1L));
            Files.writeString(right, "helloWorld");
            System.out.println("sameLength=" + Files.mismatch(left, right));
            Files.writeString(right, "hello world!");
            System.out.println("prefixCase=" + Files.mismatch(left, right));
            Files.writeString(right, "hel");
            System.out.println("shorterCase=" + Files.mismatch(left, right));
            Files.writeString(left, "a\nb\nc\n");
            Files.writeString(right, "a\nb\nx\n");
            int firstLine = firstDifferingLine(Files.readAllLines(left), Files.readAllLines(right));
            System.out.println("firstLine=" + firstLine);
            require(firstLine == 3, "exercise166 the third line is the first difference");
            require(firstDifferingLine(List.of(), List.of()) == -1, "exercise166 two empty line lists are equal");
            require(firstDifferingLine(List.of(), List.of("x")) == 1, "exercise166 an empty left list reports line 1");
            require(firstDifferingLine(List.of("a", "b"), List.of("a", "b", "c")) == 3, "exercise166 a longer right list reports the next line index");
            require(firstDifferingLine(List.of("a", "x"), List.of("a", "y")) == 2, "exercise166 a difference on line 2 reports 2");
            require(firstDifferingLine(List.of("a", "b"), List.of("a")) == 2, "exercise166 a longer left list reports the next line index");
        } finally {
            cleanup(dir);
        }
    }

    static int firstDifferingLine(List<String> a, List<String> b) {
        for (int i = 0; i < Math.min(a.size(), b.size()); i++) {
            if (!a.get(i).equals(b.get(i))) {
                return i + 1;
            }
        }
        return a.size() == b.size() ? -1 : Math.min(a.size(), b.size()) + 1;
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