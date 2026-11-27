import java.util.Locale;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws Exception {
        String padded = String.format(Locale.ROOT, "%05d", 42);
        require(padded.equals("00042"), "left padding");
        System.out.println("exercise107=OK");
    }
}
