import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws GeneralSecurityException {
        byte[] key = new byte[16];
        for (int i = 0; i < key.length; i++) {
            key[i] = (byte) i;
        }
        byte[] iv = new byte[12];
        iv[11] = 7;
        byte[] plain = "QFLI secret".getBytes(StandardCharsets.UTF_8);
        Cipher encryptor = Cipher.getInstance("AES/GCM/NoPadding");
        encryptor.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(key, "AES"),
                new GCMParameterSpec(128, iv));
        byte[] sealed = encryptor.doFinal(plain);
        System.out.println("plainBytes=" + plain.length);
        System.out.println("sealedBytes=" + sealed.length);
        System.out.println("tagBytes=" + (sealed.length - plain.length));
        System.out.println("sealedHex=" + toHex(sealed));
        Cipher decryptor = Cipher.getInstance("AES/GCM/NoPadding");
        decryptor.init(Cipher.DECRYPT_MODE, new SecretKeySpec(key, "AES"),
                new GCMParameterSpec(128, iv));
        byte[] restored = decryptor.doFinal(sealed);
        require(java.util.Arrays.equals(restored, plain), "same IV success");
        System.out.println("plain=" + new String(restored, StandardCharsets.UTF_8));
        byte[] wrongIv = iv.clone();
        wrongIv[11] = 8;
        Cipher wrongIvDecryptor = Cipher.getInstance("AES/GCM/NoPadding");
        wrongIvDecryptor.init(Cipher.DECRYPT_MODE, new SecretKeySpec(key, "AES"),
                new GCMParameterSpec(128, wrongIv));
        boolean wrongIvRejected = false;
        try {
            wrongIvDecryptor.doFinal(sealed);
        } catch (javax.crypto.AEADBadTagException error) {
            wrongIvRejected = true;
        }
        if (!wrongIvRejected) {
            throw new IllegalStateException("wrong IV accepted");
        }
        System.out.println("wrongIv=rejected");
        require(iv[11] == 7 && wrongIv[11] == 8, "IV clone isolation");
        byte[] tampered = sealed.clone();
        tampered[0] ^= 0x01;
        Cipher checker = Cipher.getInstance("AES/GCM/NoPadding");
        checker.init(Cipher.DECRYPT_MODE, new SecretKeySpec(key, "AES"),
                new GCMParameterSpec(128, iv));
        try {
            checker.doFinal(tampered);
            throw new AssertionError("tampered accepted");
        } catch (javax.crypto.AEADBadTagException error) {
            System.out.println("tampered=rejected");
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
