import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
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
        Path dir = Files.createTempDirectory("qfli-buffer-");
        try {
            Path source = dir.resolve("in.txt");
            Path target = dir.resolve("out.txt");
            Files.writeString(source, "分块复制 8KB 缓冲区示例", StandardCharsets.UTF_8);
            long copied = 0;
            int reads = 0;
            try (InputStream in = new BufferedInputStream(Files.newInputStream(source));
                    OutputStream out = new BufferedOutputStream(Files.newOutputStream(target))) {
                byte[] buffer = new byte[4];
                int read;
                while ((read = in.read(buffer)) != -1) {
                    out.write(buffer, 0, read);
                    copied += read;
                    reads++;
                }
            }
            System.out.println("copied=" + copied);
            System.out.println("content=" + Files.readString(target, StandardCharsets.UTF_8));
            System.out.println("sizeMatch=" + (copied == Files.size(target)));
            System.out.println("bufferUnused=" + (copied < 8192));
            require(copied == 32, "exercise168 the copied byte count stays at 32");
            require(reads == 8, "exercise168 a 4-byte buffer needs exactly 8 full reads for 32 bytes");
            require(Files.readString(target, StandardCharsets.UTF_8).equals("分块复制 8KB 缓冲区示例"), "exercise168 the target content is unchanged");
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