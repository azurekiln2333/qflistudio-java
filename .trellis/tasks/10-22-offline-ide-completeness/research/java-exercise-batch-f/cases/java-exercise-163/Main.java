import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.attribute.FileTime;
import java.util.Comparator;
import java.util.stream.Stream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws IOException {
        Path dir = Files.createTempDirectory("qfli-copy-");
        try {
            Path source = dir.resolve("source.txt");
            Path copy = dir.resolve("copy.txt");
            Files.writeString(source, "abcdef");
            Files.setLastModifiedTime(source, FileTime.fromMillis(1_700_000_000_000L));
            Files.copy(source, copy, StandardCopyOption.REPLACE_EXISTING,
                    StandardCopyOption.COPY_ATTRIBUTES);
            System.out.println("identical=" + (Files.mismatch(source, copy) == -1L));
            System.out.println("sameTime="
                    + Files.getLastModifiedTime(source).equals(Files.getLastModifiedTime(copy)));
            Files.writeString(source, "abc");
            System.out.println("sizeDiffers=" + (Files.size(source) != Files.size(copy)));
            System.out.println("copyStill=" + Files.readString(copy));
            Files.writeString(source, "abXdef"); System.out.println(Files.mismatch(source, copy)); // 2
            require(Files.mismatch(source, copy) == 2L, "exercise163 the first differing byte is index 2");
            require(Files.readString(copy).equals("abcdef"), "exercise163 the copy keeps the pre-copy content");
            require(Files.readString(source).equals("abXdef"), "exercise163 the source now holds abXdef");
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