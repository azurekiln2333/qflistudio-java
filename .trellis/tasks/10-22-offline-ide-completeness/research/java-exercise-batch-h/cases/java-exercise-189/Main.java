import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final byte[] SALT = {1, 2, 3, 4, 5, 6, 7, 8};

    public static void main(String[] args) throws GeneralSecurityException {
        byte[] first = derive("password", 1000);
        byte[] second = derive("password", 1000);
        byte[] other = derive("Password", 1000);
        System.out.println("bytes=" + first.length);
        System.out.println("stable=" + Arrays.equals(first, second));
        System.out.println("caseSensitive=" + !Arrays.equals(first, other));
        System.out.println("hex=" + toHex(first));
        System.out.println("iterationsMatter=" + !Arrays.equals(first, derive("password", 2000)));
        System.out.println("saltMatters=" + !Arrays.equals(first, deriveWithSalt("password", 1000,
                new byte[] {9, 9, 9, 9, 9, 9, 9, 9})));
        require(first.length == 16, "exercise189 a 128 bit key is 16 bytes");
        require(first.length * 8 == 128, "exercise189 the derived key keeps the requested bit length");
        require(Arrays.equals(first, derive("password", 1000)), "exercise189 the same inputs derive the same key");
        require(!Arrays.equals(first, derive("Password", 1000)), "exercise189 the password stays case sensitive");
        require(!Arrays.equals(first, derive("password", 2000)), "exercise189 the iteration count still matters");
        require(toHex(first).equals("5ce847a8c3daa60b98da70c6b0603129"), "exercise189 the derived key matches an independent PBKDF2-HMAC-SHA256 computation");
        System.out.println("keyBits=" + (first.length * 8));
    }

    static byte[] derive(String password, int iterations) throws GeneralSecurityException {
        return deriveWithSalt(password, iterations, SALT);
    }

    static byte[] deriveWithSalt(String password, int iterations, byte[] salt)
            throws GeneralSecurityException {
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, iterations, 128);
        try {
            return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
                    .generateSecret(spec)
                    .getEncoded();
        } finally {
            spec.clearPassword();
        }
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