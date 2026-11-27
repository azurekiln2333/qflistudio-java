import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.MappedByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Comparator;
import java.util.stream.Stream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws IOException {
        Path dir = Files.createTempDirectory("qfli-mmap-");
        dir.toFile().deleteOnExit();
        try {
            Path file = dir.resolve("records.bin");
            ByteBuffer payload = ByteBuffer.allocate(36).order(ByteOrder.BIG_ENDIAN);
            payload.putInt(1).putInt(10).putInt(1 ^ 10);
            payload.putInt(2).putInt(20).putInt(2 ^ 20);
            payload.putInt(3).putInt(30).putInt(3 ^ 30);
            Files.write(file, payload.array());
            readMapped(file);
            System.gc();
        } finally {
            cleanup(dir);
        }
    }

    static void readMapped(Path file) throws IOException {
        try (FileChannel channel = FileChannel.open(file, StandardOpenOption.READ,
                StandardOpenOption.DELETE_ON_CLOSE)) {
            MappedByteBuffer mapped = channel.map(FileChannel.MapMode.READ_ONLY, 0,
                    channel.size());
            mapped.order(ByteOrder.BIG_ENDIAN);
            int sum = 0;
            while (mapped.remaining() >= 12) {
                int id = mapped.getInt(); int value = mapped.getInt(); int checksum = mapped.getInt();
                require(checksum == (id ^ value), "exercise172 the checksum equals id ^ value");
                sum += value;
                System.out.println("id=" + id + " value=" + value);
            }
            require(mapped.remaining() == 0, "exercise172 the three record bytes are fully consumed");
            require(sum == 60, "exercise172 the three values sum to 60");
            System.out.println("sum=" + sum);
            System.out.println("capacity=" + mapped.capacity());
            System.out.println("readOnly=" + mapped.isReadOnly());
            ByteBuffer truncated = ByteBuffer.allocate(8).order(ByteOrder.BIG_ENDIAN);
            truncated.putInt(9).putInt(90);
            truncated.flip();
            int records = 0;
            while (truncated.remaining() >= 12) { truncated.getInt(); truncated.getInt(); truncated.getInt(); records++; }
            require(records == 0, "exercise172 the 12-byte guard rejects a truncated 8-byte record");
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