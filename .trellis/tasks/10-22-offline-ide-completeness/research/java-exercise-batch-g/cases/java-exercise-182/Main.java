import java.nio.charset.StandardCharsets;
import java.util.Base64;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static String toUrlSafe(String standard) {
        return standard.replace('+', '-').replace('/', '_');
    }

    public static void main(String[] args) {
        byte[] data = new byte[] {(byte) 0xFB, (byte) 0xFF, (byte) 0xBF, 0x01};
        System.out.println("standard=" + Base64.getEncoder().encodeToString(data));
        System.out.println("url=" + Base64.getUrlEncoder().encodeToString(data));
        System.out.println("urlNoPad="
                + Base64.getUrlEncoder().withoutPadding().encodeToString(data));
        System.out.println("standardNoPad="
                + Base64.getEncoder().withoutPadding().encodeToString(data));
        System.out.println("urlDecoded="
                + Base64.getUrlDecoder().decode("-_-_AQ==").length);
        byte[] text = ">>>".getBytes(StandardCharsets.UTF_8);
        System.out.println("textStandard=" + Base64.getEncoder().encodeToString(text));
        System.out.println("textUrl=" + Base64.getUrlEncoder().encodeToString(text));
        try {
            Base64.getDecoder().decode("-_-_AQ==");
            System.out.println("crossDecode=accepted");
        } catch (IllegalArgumentException error) {
            System.out.println("crossDecode=IllegalArgumentException");
        }
        String standard = Base64.getEncoder().encodeToString(data);
        require(toUrlSafe(standard).equals(Base64.getUrlEncoder().encodeToString(data)), "exercise182 the helper matches the JDK URL encoder");
        require(toUrlSafe(standard).endsWith("=="), "exercise182 padding is retained by the helper");
        require(!toUrlSafe(standard).contains("+") && !toUrlSafe(standard).contains("/"), "exercise182 no plus or slash survives the helper");
        require(toUrlSafe("//").equals("__"), "exercise182 every slash becomes an underscore");
        require(toUrlSafe("++").equals("--"), "exercise182 every plus becomes a dash");
    }
}