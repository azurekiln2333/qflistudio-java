import java.text.Normalizer;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static boolean same(String a, String b) {
        return Normalizer.normalize(a, Normalizer.Form.NFD).equals(Normalizer.normalize(b, Normalizer.Form.NFD));
    }

    public static void main(String[] args) {
        String composed = "café";
        String decomposed = "cafe" + (char) 0x0301;
        System.out.println("equals=" + composed.equals(decomposed));
        String nfc = Normalizer.normalize(decomposed, Normalizer.Form.NFC);
        System.out.println("nfcEquals=" + composed.equals(nfc));
        System.out.println("composedLength=" + composed.length());
        System.out.println("decomposedLength=" + decomposed.length());
        String nfd = Normalizer.normalize(composed, Normalizer.Form.NFD);
        System.out.println("nfdLength=" + nfd.length());
        System.out.println("nfdEquals=" + nfd.equals(decomposed));
        require(same(composed, decomposed), "exercise105 composed and decomposed café are NFD equal");
        require(!same(composed, "cafe"), "exercise105 a base-only string is not NFD equal");
        boolean nullRejected;
        try {
            same(null, "a");
            nullRejected = false;
        } catch (NullPointerException expected) {
            nullRejected = true;
        }
        require(nullRejected, "exercise105 a null argument is rejected with NullPointerException");
    }
}