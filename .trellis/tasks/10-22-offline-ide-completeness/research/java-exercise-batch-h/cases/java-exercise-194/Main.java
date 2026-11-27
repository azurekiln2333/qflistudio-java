import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.zip.DataFormatException;
import java.util.zip.Deflater;
import java.util.zip.Inflater;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws DataFormatException, IOException {
        byte[] raw = "abcdefghij".repeat(50).getBytes(StandardCharsets.UTF_8);
        byte[] packed = deflate(raw, Deflater.DEFAULT_COMPRESSION);
        byte[] fast = deflate(raw, Deflater.BEST_SPEED);
        System.out.println("rawBytes=" + raw.length);
        System.out.println("smaller=" + (packed.length < raw.length));
        System.out.println("fastUnderRaw=" + (fast.length < raw.length));
        byte[] restored = inflate(packed);
        System.out.println("restoredBytes=" + restored.length);
        System.out.println("identical=" + Arrays.equals(raw, restored));
        System.out.println("emptyRoundTrip=" + inflate(deflate(new byte[0],
                Deflater.DEFAULT_COMPRESSION)).length);
        byte[] rawPacked = deflateRaw(raw, Deflater.DEFAULT_COMPRESSION);
        byte[] rawRestored = inflateRaw(rawPacked);
        boolean mismatchRejected = false;
        try {
            mismatchRejected = !Arrays.equals(inflateRaw(packed), raw);
        } catch (DataFormatException error) {
            mismatchRejected = true;
        }
        require(Arrays.equals(raw, rawRestored), "exercise194 the raw round trip restores the input");
        require(rawPacked.length < raw.length, "exercise194 the raw stream is smaller than the input");
        require(mismatchRejected, "exercise194 a zlib wrapped stream is not accepted as raw deflate");
        System.out.println("rawRoundTrip=" + Arrays.equals(raw, rawRestored));
        System.out.println("rawMismatchRejected=" + mismatchRejected);
    }

    static byte[] deflate(byte[] raw, int level) throws IOException {
        Deflater deflater = new Deflater(level);
        try {
            deflater.setInput(raw);
            deflater.finish();
            ByteArrayOutputStream buffer = new ByteArrayOutputStream();
            byte[] chunk = new byte[256];
            while (!deflater.finished()) {
                int produced = deflater.deflate(chunk);
                buffer.write(chunk, 0, produced);
            }
            return buffer.toByteArray();
        } finally {
            deflater.end();
        }
    }

    static byte[] inflate(byte[] packed) throws DataFormatException, IOException {
        Inflater inflater = new Inflater();
        try {
            inflater.setInput(packed);
            ByteArrayOutputStream buffer = new ByteArrayOutputStream();
            byte[] chunk = new byte[256];
            while (!inflater.finished()) {
                int produced = inflater.inflate(chunk);
                if (produced == 0 && (inflater.needsInput() || inflater.needsDictionary())) {
                    break;
                }
                buffer.write(chunk, 0, produced);
            }
            return buffer.toByteArray();
        } finally {
            inflater.end();
        }
    }

    static byte[] deflateRaw(byte[] raw, int level) {
        Deflater deflater = new Deflater(level, true);
        try {
            deflater.setInput(raw);
            deflater.finish();
            ByteArrayOutputStream buffer = new ByteArrayOutputStream();
            byte[] chunk = new byte[256];
            while (!deflater.finished()) {
                int produced = deflater.deflate(chunk);
                buffer.write(chunk, 0, produced);
            }
            return buffer.toByteArray();
        } finally {
            deflater.end();
        }
    }

    static byte[] inflateRaw(byte[] packed) throws DataFormatException {
        Inflater inflater = new Inflater(true);
        try {
            inflater.setInput(packed);
            ByteArrayOutputStream buffer = new ByteArrayOutputStream();
            byte[] chunk = new byte[256];
            while (!inflater.finished()) {
                int produced = inflater.inflate(chunk);
                if (produced == 0 && (inflater.needsInput() || inflater.needsDictionary())) {
                    break;
                }
                buffer.write(chunk, 0, produced);
            }
            return buffer.toByteArray();
        } finally {
            inflater.end();
        }
    }
}