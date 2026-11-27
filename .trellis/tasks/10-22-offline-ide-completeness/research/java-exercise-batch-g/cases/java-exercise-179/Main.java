import java.nio.charset.StandardCharsets;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        String text = "a b+c/测试";
        String encoded = encode(text);
        System.out.println("encoded=" + encoded);
        System.out.println("decoded=" + decode(encoded));
        System.out.println("roundTrip=" + decode(encoded).equals(text));
        System.out.println("query=" + encode("k=1&v=2"));
        System.out.println("reserved=" + encode("-_.~"));
        System.out.println("emptyLen=" + encode("").length());
        require(decode("%").equals("%"), "exercise179 a lone percent is kept literally");
        require(decode("%2").equals("%2"), "exercise179 a short escape is kept literally");
        require(decode("%ZZ").equals("%ZZ"), "exercise179 a non-hex escape is kept literally");
        require(encoded.contains("%2B"), "exercise179 a literal plus is still encoded as %2B");
    }

    static String encode(String text) {
        StringBuilder out = new StringBuilder();
        for (byte b : text.getBytes(StandardCharsets.UTF_8)) {
            int value = b & 0xFF;
            if (value == ' ') {
                out.append('+');
            } else if (isUnreserved(value)) {
                out.append((char) value);
            } else {
                out.append('%')
                        .append(hex(value >> 4))
                        .append(hex(value & 0xF));
            }
        }
        return out.toString();
    }

    static String decode(String text) {
        byte[] buffer = new byte[text.length()];
        int length = 0;
        int index = 0;
        while (index < text.length()) {
            char current = text.charAt(index);
            if (current == '+') { buffer[length++] = (byte) ' '; index++; continue; }
            if (current == '%' && index + 2 < text.length()) {
                int high = Character.digit(text.charAt(index + 1), 16);
                int low = Character.digit(text.charAt(index + 2), 16);
                if (high >= 0 && low >= 0) {
                    buffer[length++] = (byte) ((high << 4) | low);
                    index += 3;
                    continue;
                }
            }
            buffer[length++] = (byte) current;
            index++;
        }
        return new String(buffer, 0, length, StandardCharsets.UTF_8);
    }

    static boolean isUnreserved(int value) {
        return (value >= 'A' && value <= 'Z')
                || (value >= 'a' && value <= 'z')
                || (value >= '0' && value <= '9')
                || value == '-' || value == '_' || value == '.' || value == '~';
    }

    static char hex(int nibble) {
        return Character.toUpperCase(Character.forDigit(nibble, 16));
    }
}