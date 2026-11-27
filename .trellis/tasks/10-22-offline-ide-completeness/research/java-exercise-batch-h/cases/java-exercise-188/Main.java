import java.security.SecureRandom;
import java.util.Arrays;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        SecureRandom random = new SecureRandom();
        byte[] salt = new byte[32];
        random.nextBytes(salt);
        byte[] other = new byte[16];
        random.nextBytes(other);
        System.out.println("saltBytes=" + salt.length);
        System.out.println("notAllZero=" + !allZero(salt));
        System.out.println("freshSalt=" + !Arrays.equals(salt, other));
        int first = random.nextInt(100);
        int second = random.nextInt(100);
        System.out.println("inRange=" + (first >= 0 && first < 100)
                + "," + (second >= 0 && second < 100));
        long big = random.nextLong(1_000_000_000_000L);
        System.out.println("longInRange=" + (big >= 0 && big < 1_000_000_000_000L));
        System.out.println("fiveDraws=" + random.ints(5, 0, 10).count());
        String saltHex = toHex(salt);
        require(salt.length == 32, "exercise188 the salt is 32 bytes");
        require(saltHex.length() == 64, "exercise188 32 bytes render as 64 hex characters");
        require(saltHex.matches("[0-9a-f]{64}"), "exercise188 the rendering uses lowercase hex digits");
        require(Arrays.equals(hexToBytes(saltHex), salt), "exercise188 the hex text decodes back to the same bytes");
        require(!Arrays.equals(salt, other), "exercise188 the two draws differ in length so freshSalt stays deterministic");
        System.out.println("hexLength=" + saltHex.length());
    }

    static boolean allZero(byte[] data) {
        for (byte b : data) {
            if (b != 0) {
                return false;
            }
        }
        return true;
    }

    static String toHex(byte[] data) {
        StringBuilder builder = new StringBuilder(data.length * 2);
        for (byte b : data) {
            builder.append(Character.forDigit((b >> 4) & 0xF, 16));
            builder.append(Character.forDigit(b & 0xF, 16));
        }
        return builder.toString();
    }

    static byte[] hexToBytes(String hex) {
        byte[] data = new byte[hex.length() / 2];
        for (int i = 0; i < data.length; i++) {
            data[i] = (byte) Integer.parseInt(hex.substring(i * 2, i * 2 + 2), 16);
        }
        return data;
    }
}