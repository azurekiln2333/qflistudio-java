import java.nio.charset.StandardCharsets;
import java.security.InvalidKeyException;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws NoSuchAlgorithmException, InvalidKeyException {
        byte[] tag = hmac("Jefe", "what do ya want for nothing?");
        System.out.println("tag=" + toHex(tag));
        System.out.println("bytes=" + tag.length);
        System.out.println("deterministic="
                + Arrays.equals(tag, hmac("Jefe", "what do ya want for nothing?")));
        System.out.println("keyMatters="
                + !Arrays.equals(tag, hmac("jefe", "what do ya want for nothing?")));
        System.out.println("dataMatters="
                + !Arrays.equals(tag, hmac("Jefe", "what do ya want for nothing!")));
        System.out.println("verify=" + Arrays.equals(tag, hmac("Jefe", "what do ya want for nothing?")));
        boolean emptyKeyRejected = false;
        String emptyKeyMessage = "";
        try {
            new SecretKeySpec(new byte[0], "HmacSHA256");
        } catch (IllegalArgumentException error) {
            emptyKeyRejected = true;
            emptyKeyMessage = error.getMessage();
        }
        require(emptyKeyRejected, "exercise186 an empty key is refused by the key spec");
        require(emptyKeyMessage != null && !emptyKeyMessage.isEmpty(), "exercise186 the refusal carries a message");
        require(tag.length == 32, "exercise186 HMAC-SHA256 yields 32 bytes");
        require(toHex(tag).equals("5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"), "exercise186 the tag matches the RFC 4231 test case 2 vector");
        require(Arrays.equals(tag, hmac("Jefe", "what do ya want for nothing?")), "exercise186 the non-empty key path still produces a tag");
        System.out.println("emptyKeyRejected=" + emptyKeyRejected);
    }

    static byte[] hmac(String key, String message)
            throws NoSuchAlgorithmException, InvalidKeyException {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(key.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
        return mac.doFinal(message.getBytes(StandardCharsets.UTF_8));
    }

    static String toHex(byte[] data) {
        StringBuilder builder = new StringBuilder(data.length * 2);
        for (byte b : data) {
            builder.append(Character.forDigit((b >> 4) & 0xF, 16));
            builder.append(Character.forDigit(b & 0xF, 16));
        }
        return builder.toString();
    }
}