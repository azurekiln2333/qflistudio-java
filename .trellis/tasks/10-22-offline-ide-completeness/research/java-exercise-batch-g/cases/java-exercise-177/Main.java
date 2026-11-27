import java.nio.charset.StandardCharsets;
import java.util.Arrays;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        byte[] text = "标题".getBytes(StandardCharsets.UTF_8);
        byte[] withBom = new byte[3 + text.length];
        withBom[0] = (byte) 0xEF;
        withBom[1] = (byte) 0xBB;
        withBom[2] = (byte) 0xBF;
        System.arraycopy(text, 0, withBom, 3, text.length);
        System.out.println("withBomBytes=" + withBom.length);
        System.out.println("prefix=" + (withBom[0] & 0xFF) + "," + (withBom[1] & 0xFF)
                + "," + (withBom[2] & 0xFF));
        String decoded = new String(withBom, StandardCharsets.UTF_8);
        System.out.println("firstCode=" + (int) decoded.charAt(0));
        System.out.println("lengthWithBom=" + decoded.length());
        byte[] stripped = stripBom(withBom);
        System.out.println("strippedLength=" + new String(stripped, StandardCharsets.UTF_8).length());
        System.out.println("sameAsOriginal=" + Arrays.equals(stripped, text));
        System.out.println("plainHasBom=" + hasBom(text));
        String clean = new String(stripBom(withBom), StandardCharsets.UTF_8);
        System.out.println("clean=" + clean);
        require(clean.equals("标题"), "exercise177 the stripped text equals the original text");
        require(!hasBom(stripBom(withBom)), "exercise177 the stripped bytes carry no BOM");
        require(stripBom(new byte[0]).length == 0, "exercise177 a zero-byte input is safe");
        require(stripBom(new byte[] {(byte) 0xEF}).length == 1, "exercise177 a one-byte input is not treated as BOM");
        require(stripBom(new byte[] {(byte) 0xEF, (byte) 0xBB}).length == 2, "exercise177 a two-byte input is not treated as BOM");
        byte[] inner = {'a', (byte) 0xEF, (byte) 0xBB, (byte) 0xBF, 'b'};
        require(stripBom(inner).length == inner.length, "exercise177 an inner BOM is not stripped");
    }

    static boolean hasBom(byte[] data) {
        return data.length >= 3
                && (data[0] & 0xFF) == 0xEF
                && (data[1] & 0xFF) == 0xBB
                && (data[2] & 0xFF) == 0xBF;
    }

    static byte[] stripBom(byte[] data) {
        if (!hasBom(data)) {
            return data;
        }
        byte[] result = new byte[data.length - 3];
        System.arraycopy(data, 3, result, 0, result.length);
        return result;
    }
}