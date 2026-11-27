import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Base64;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.stream.Stream;
import java.util.zip.CRC32;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws IOException {
        Map<String, String> data = new LinkedHashMap<>();
        data.put("a", "xyz");
        data.put("theme", "dark");
        byte[] encoded = encode(data);
        require(decode(encoded).equals(data), "valid roundtrip");
        try (DataInputStream in = new DataInputStream(new ByteArrayInputStream(encoded))) {
            require(in.readInt() == 0x51464C49 && in.readUnsignedByte() == 1, "header bytes");
        }
        byte[] badMagic = encoded.clone();
        badMagic[0] ^= 1;
        expectIo(badMagic, "bad magic");
        byte[] badVersion = encoded.clone();
        badVersion[4] = 2;
        expectIo(badVersion, "unsupported version");
        for (int length = 0; length < 5; length++) {
            expectIo(java.util.Arrays.copyOf(encoded, length), null);
        }
        byte[] badCrc = encoded.clone();
        int firstValueOffset = 5 + 1 + 1 + 2;
        badCrc[firstValueOffset] ^= 1;
        expectIo(badCrc, "checksum mismatch");
        require(corrupted(encoded), "corruption helper still hits value");
        require(decode(encode(Map.of())).isEmpty(), "empty storage roundtrip");
        System.out.println("exercise220=OK");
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

    static void expectIo(byte[] bytes, String message) throws IOException {
        try {
            decode(bytes);
            throw new AssertionError("accepted malformed payload: " + message);
        } catch (IOException error) {
            if (message != null) {
                require(message.equals(error.getMessage()), "wrong failure: " + error);
            } else {
                require(error instanceof java.io.EOFException, "truncated header must be EOF");
            }
        }
    }

    static byte[] encode(Map<String, String> data) throws IOException {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        try (DataOutputStream out = new DataOutputStream(buffer)) {
            out.writeInt(0x51464C49);
            out.writeByte(1);
            for (Map.Entry<String, String> entry : data.entrySet()) {
                byte[] key = entry.getKey().getBytes(StandardCharsets.UTF_8);
                byte[] value = entry.getValue().getBytes(StandardCharsets.UTF_8);
                out.writeByte(key.length);
                out.write(key);
                out.writeShort(value.length);
                out.write(value);
                CRC32 crc = new CRC32();
                crc.update(value);
                out.writeInt((int) crc.getValue());
            }
            out.writeByte(0);
        }
        return buffer.toByteArray();
    }

    static Map<String, String> decode(byte[] payload) throws IOException {
        Map<String, String> result = new LinkedHashMap<>();
        try (DataInputStream in = new DataInputStream(new ByteArrayInputStream(payload))) {
            if (in.readInt() != 0x51464C49) {
                throw new IOException("bad magic");
            }
            if (in.readUnsignedByte() != 1) {
                throw new IOException("unsupported version");
            }
            while (true) {
                int keyLength = in.readUnsignedByte();
                if (keyLength == 0) {
                    break;
                }
                byte[] key = new byte[keyLength];
                in.readFully(key);
                byte[] value = new byte[in.readUnsignedShort()];
                in.readFully(value);
                int expected = in.readInt();
                CRC32 crc = new CRC32();
                crc.update(value);
                if ((int) crc.getValue() != expected) {
                    throw new IOException("checksum mismatch");
                }
                result.put(new String(key, StandardCharsets.UTF_8),
                        new String(value, StandardCharsets.UTF_8));
            }
        }
        return result;
    }

    static boolean corrupted(byte[] payload) {
        byte[] copy = payload.clone();
        try (DataInputStream in = new DataInputStream(new ByteArrayInputStream(payload))) {
            in.readInt();
            in.readUnsignedByte();
            int keyLength = in.readUnsignedByte();
            if (keyLength == 0) {
                throw new IOException("no record to corrupt");
            }
            in.skipNBytes(keyLength);
            int valueLength = in.readUnsignedShort();
            if (valueLength == 0) {
                throw new IOException("no value to corrupt");
            }
            int valueOffset = payload.length - in.available();
            copy[valueOffset] ^= 1;
        } catch (IOException error) {
            return true;
        }
        try {
            decode(copy);
            return false;
        } catch (IOException | RuntimeException error) {
            return true;
        }
    }
}
