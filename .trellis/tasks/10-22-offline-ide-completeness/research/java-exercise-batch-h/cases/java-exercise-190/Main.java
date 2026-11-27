import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        byte[] expected = "token-abc".getBytes(StandardCharsets.UTF_8);
        byte[] same = "token-abc".getBytes(StandardCharsets.UTF_8);
        byte[] firstDiffers = "Token-abc".getBytes(StandardCharsets.UTF_8);
        byte[] lastDiffers = "token-abd".getBytes(StandardCharsets.UTF_8);
        byte[] shorter = "token-ab".getBytes(StandardCharsets.UTF_8);
        System.out.println("same=" + MessageDigest.isEqual(expected, same));
        System.out.println("firstDiffers=" + MessageDigest.isEqual(expected, firstDiffers));
        System.out.println("lastDiffers=" + MessageDigest.isEqual(expected, lastDiffers));
        System.out.println("shorter=" + MessageDigest.isEqual(expected, shorter));
        System.out.println("manualSame=" + constantTimeEquals(expected, same));
        System.out.println("manualDiffers=" + constantTimeEquals(expected, lastDiffers));
        System.out.println("manualShorter=" + constantTimeEquals(expected, shorter));
        byte[] expectedDigest = sha256(expected);
        require(expectedDigest.length == 32, "exercise190 each digest is 32 bytes");
        require(sha256(shorter).length == 32, "exercise190 a shorter input still yields 32 bytes");
        require(MessageDigest.isEqual(expectedDigest, sha256(same)), "exercise190 equal inputs compare equal after hashing");
        require(!MessageDigest.isEqual(expectedDigest, sha256(firstDiffers)), "exercise190 a first position difference is still detected");
        require(!MessageDigest.isEqual(expectedDigest, sha256(shorter)), "exercise190 hashing a shorter input does not hide the difference");
        System.out.println("digestSame=" + MessageDigest.isEqual(expectedDigest, sha256(expected)));
        System.out.println("digestShorter=" + MessageDigest.isEqual(expectedDigest, sha256(shorter)));
    }

    static boolean constantTimeEquals(byte[] left, byte[] right) {
        if (left.length != right.length) {
            return false;
        }
        int diff = 0;
        for (int i = 0; i < left.length; i++) {
            diff |= left[i] ^ right[i];
        }
        return diff == 0;
    }

    static byte[] sha256(byte[] data) {
        try {
            return MessageDigest.getInstance("SHA-256").digest(data);
        } catch (NoSuchAlgorithmException error) {
            throw new IllegalStateException(error);
        }
    }
}