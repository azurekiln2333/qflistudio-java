import java.io.IOException;
import java.io.RandomAccessFile;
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
        Path dir = Files.createTempDirectory("qfli-raf-");
        try {
            Path file = dir.resolve("data.bin");
            try (RandomAccessFile writer = new RandomAccessFile(file.toFile(), "rw")) {
                writer.write("HEADER:0001".getBytes(StandardCharsets.US_ASCII));
                writer.writeInt(42);
                writer.writeLong(1_700_000_000_000L);
                writer.seek(0); writer.write("HEADER:0002".getBytes(StandardCharsets.US_ASCII));
            }
            try (RandomAccessFile reader = new RandomAccessFile(file.toFile(), "r")) {
                byte[] header = new byte[11];
                reader.readFully(header);
                System.out.println("header=" + new String(header, StandardCharsets.US_ASCII));
                System.out.println("number=" + reader.readInt());
                System.out.println("stamp=" + reader.readLong());
                System.out.println("length=" + reader.length());
                reader.seek(7);
                byte[] sequence = new byte[4];
                reader.readFully(sequence);
                System.out.println("sequence="
                        + new String(sequence, StandardCharsets.US_ASCII));
            }
            try (RandomAccessFile verify = new RandomAccessFile(file.toFile(), "r")) {
                byte[] head = new byte[11];
                verify.readFully(head);
                require(new String(head, StandardCharsets.US_ASCII).equals("HEADER:0002"), "exercise169 the rewritten header reads back");
                require(verify.readInt() == 42, "exercise169 the original int is unchanged");
                require(verify.readLong() == 1_700_000_000_000L, "exercise169 the original long is unchanged");
                require(verify.length() == 23, "exercise169 the file length stays at 23 bytes");
            }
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