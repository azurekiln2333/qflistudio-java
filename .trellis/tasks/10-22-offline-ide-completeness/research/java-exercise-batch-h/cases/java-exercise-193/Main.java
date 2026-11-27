import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws IOException {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        try (ZipOutputStream zip = new ZipOutputStream(buffer)) {
            put(zip, "a.txt", "alpha");
            put(zip, "dir/b.txt", "beta");
            put(zip, "dir/c.txt", "");
        }
        byte[] archive = buffer.toByteArray();
        System.out.println("emptyAllowed=" + hasEntry(archive, "dir/c.txt"));
        try (ZipInputStream zip = new ZipInputStream(new ByteArrayInputStream(archive))) {
            ZipEntry entry;
            while ((entry = zip.getNextEntry()) != null) {
                byte[] content = zip.readAllBytes();
                System.out.println(entry.getName() + " " + content.length + " "
                        + new String(content, StandardCharsets.UTF_8));
                zip.closeEntry();
            }
        }
        ByteArrayOutputStream second = new ByteArrayOutputStream();
        try (ZipOutputStream zip = new ZipOutputStream(second)) {
            put(zip, "a.txt", "alpha");
            put(zip, "dir/b.txt", "beta");
            put(zip, "dir/c.txt", "");
        }
        byte[] repeat = second.toByteArray();
        require(Arrays.equals(archive, repeat), "exercise193 two archives of the same entries are byte equal");
        require(repeat.length == archive.length, "exercise193 the repeated archive keeps the same length");
        require(hasEntry(repeat, "dir/c.txt"), "exercise193 the repeated archive keeps the empty entry");
        System.out.println("repeatable=" + Arrays.equals(archive, repeat));
    }

    static void put(ZipOutputStream zip, String name, String content) throws IOException {
        ZipEntry entry = new ZipEntry(name);
        entry.setTime(0L);
        zip.putNextEntry(entry);
        zip.write(content.getBytes(StandardCharsets.UTF_8));
        zip.closeEntry();
    }

    static boolean hasEntry(byte[] archive, String name) throws IOException {
        try (ZipInputStream zip = new ZipInputStream(new ByteArrayInputStream(archive))) {
            ZipEntry entry;
            while ((entry = zip.getNextEntry()) != null) {
                if (entry.getName().equals(name)) {
                    return true;
                }
            }
        }
        return false;
    }
}