import java.nio.charset.StandardCharsets;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        byte[] data = "QFLI".getBytes(StandardCharsets.UTF_8);
        String hex = toHex(data);
        System.out.println("hex=" + hex);
        System.out.println("upper=" + hex.toUpperCase());
        System.out.println("decoded=" + new String(fromHex(hex), StandardCharsets.UTF_8));
        System.out.println("byteLen=" + data.length + " hexLen=" + hex.length());
        System.out.println("chineseHex=" + toHex("中".getBytes(StandardCharsets.UTF_8)));
        try {
            fromHex("abc");
            System.out.println("odd=accepted");
        } catch (IllegalArgumentException error) {
            System.out.println("odd=IllegalArgumentException");
        }
        try {
            fromHex("zz");
            System.out.println("bad=accepted");
        } catch (IllegalArgumentException error) {
            System.out.println("bad=IllegalArgumentException");
        }
        require(toHexSpaced(new byte[0]).isEmpty(), "empty input");
        require(toHexSpaced(new byte[] {0}).equals("00"), "leading zero byte");
        require(toHexSpaced(new byte[] {(byte) 0xFF}).equals("ff"), "negative byte");
        String spaced = toHexSpaced(data);
        require(spaced.equals("51 46 4c 49"), "spaced QFLI");
        require(!spaced.startsWith(" ") && !spaced.endsWith(" "), "no edge spaces");
        require(new String(fromHex(toHex(data)), StandardCharsets.UTF_8).equals("QFLI"), "compact roundtrip");
        System.out.println("exercise181=OK");
    }

    static String toHex(byte[] data) {
        StringBuilder builder = new StringBuilder(data.length * 2);
        for (byte b : data) {
            builder.append(Character.forDigit((b >> 4) & 0xF, 16));
            builder.append(Character.forDigit(b & 0xF, 16));
        }
        return builder.toString();
    }

    static String toHexSpaced(byte[] data) {
        StringBuilder builder = new StringBuilder();
        for (int i = 0; i < data.length; i++) {
            if (i > 0) builder.append(' ');
            int value = data[i] & 0xFF;
            builder.append(Character.forDigit((value >>> 4) & 0xF, 16));
            builder.append(Character.forDigit(value & 0xF, 16));
        }
        return builder.toString();
    }

    static byte[] fromHex(String text) {
        if (text.length() % 2 != 0) {
            throw new IllegalArgumentException("hex length must be even: " + text.length());
        }
        byte[] result = new byte[text.length() / 2];
        for (int i = 0; i < result.length; i++) {
            int high = Character.digit(text.charAt(i * 2), 16);
            int low = Character.digit(text.charAt(i * 2 + 1), 16);
            if (high < 0 || low < 0) {
                throw new IllegalArgumentException("invalid hex at index " + (i * 2));
            }
            result[i] = (byte) ((high << 4) | low);
        }
        return result;
    }
}
