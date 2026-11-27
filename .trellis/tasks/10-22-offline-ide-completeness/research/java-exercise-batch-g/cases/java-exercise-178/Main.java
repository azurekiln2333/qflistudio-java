import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        String text = "grade A+";
        byte[] utf8 = text.getBytes(StandardCharsets.UTF_8);
        System.out.println("utf8Bytes=" + utf8.length);
        String wrong = new String(utf8, StandardCharsets.ISO_8859_1);
        System.out.println("wrongLength=" + wrong.length());
        System.out.println("firstCode=" + (int) wrong.charAt(0));
        String restored = new String(wrong.getBytes(StandardCharsets.ISO_8859_1),
                StandardCharsets.UTF_8);
        System.out.println("restored=" + restored);
        System.out.println("reversible=" + restored.equals(text));
        byte[] lossy = text.getBytes(StandardCharsets.US_ASCII);
        System.out.println("asciiBytes=" + lossy.length);
        System.out.println("lossy=" + new String(lossy, StandardCharsets.US_ASCII));
        require(utf8.length == 8, "exercise178 the UTF-8 length of ASCII text is 8");
        require(lossy.length == 8, "exercise178 the ASCII byte length is 8 and equals the UTF-8 length");
        require(wrong.length() == 8, "exercise178 the ISO-8859-1 round trip keeps 8 characters");
        require(restored.equals(text), "exercise178 the ISO-8859-1 round trip restores the text");
        require(java.util.Arrays.equals(utf8, lossy), "exercise178 ASCII bytes are identical under UTF-8 and US-ASCII");
        System.out.println("validUtf8=" + isValidUtf8(utf8));
        System.out.println("validBroken=" + isValidUtf8(new byte[] {(byte) 0xC3}));
    }

    static boolean isValidUtf8(byte[] data) {
        try {
            StandardCharsets.UTF_8.newDecoder()
                    .onMalformedInput(CodingErrorAction.REPORT)
                    .onUnmappableCharacter(CodingErrorAction.REPORT)
                    .decode(ByteBuffer.wrap(data));
            return true;
        } catch (CharacterCodingException error) {
            return false;
        }
    }
}