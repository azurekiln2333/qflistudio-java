public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        String raw = "a1b22c333";
        String masked = raw.replaceAll("[0-9]+", "#");
        require(masked.equals("a#b#c#"), "exercise110 a1b22c333 becomes a#b#c#");
        require("a12b".replaceAll("[0-9]+", "#").equals("a#b"), "exercise110 digit runs coalesce into one hash");
        require(!"a12b".replaceAll("[0-9]+", "#").equals("a##b"), "exercise110 a per-digit replacement would insert two hashes");
        require("abc".replaceAll("[0-9]+", "#").equals("abc"), "exercise110 text without digits is unchanged");
        System.out.println("digits=" + raw.replaceAll("[0-9]", "#"));
        System.out.println("first=" + raw.replaceFirst("[0-9]+", "#"));
        System.out.println("literal=" + raw.replace("22", "-"));
        System.out.println("literalDot=" + "a.b".replace(".", "*"));
        System.out.println("regexDot=" + "a.b".replaceAll(".", "*"));
        System.out.println("same=" + "a.b".replaceAll("[.]", "*"));
    }
}