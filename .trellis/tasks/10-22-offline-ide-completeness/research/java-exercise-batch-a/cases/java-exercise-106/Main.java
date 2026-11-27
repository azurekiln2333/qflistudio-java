import java.util.Locale;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        Locale turkish = Locale.forLanguageTag("tr");
        String raw = "istanbul";
        Locale previousDefault = Locale.getDefault();
        Locale.setDefault(turkish);
        String key = raw.toUpperCase(Locale.ROOT);
        Locale.setDefault(previousDefault);
        require(key.equals("ISTANBUL"), "exercise106 Locale.ROOT uppercase is stable");
        require(!key.equals(raw.toUpperCase(turkish)), "exercise106 Locale.ROOT differs from Turkish default");
        require("".toUpperCase(Locale.ROOT).isEmpty(), "exercise106 empty string stays empty");
        require("i".toUpperCase(Locale.ROOT).equals("I"), "exercise106 dotted i uppercases to I under ROOT");
        require("i".toUpperCase(turkish).equals("\u0130"), "exercise106 dotted i uppercases to dotted capital I under Turkish");
        System.out.println("root=" + "istanbul".toUpperCase(Locale.ROOT));
        System.out.println("turkish=" + "istanbul".toUpperCase(turkish));
        System.out.println("turkishLower=" + "I".toLowerCase(turkish));
        System.out.println("rootLower=" + "I".toLowerCase(Locale.ROOT));
        System.out.println("turkishDotless=" + "ı".toUpperCase(turkish));
    }
}