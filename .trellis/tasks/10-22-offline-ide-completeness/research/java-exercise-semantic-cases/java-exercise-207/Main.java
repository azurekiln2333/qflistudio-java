import java.util.regex.Pattern;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        String result = "1+1".replaceAll(Pattern.quote("1+1"), "2");
        System.out.println(result);
        String literalDollar = "1+1".replaceAll(Pattern.quote("1+1"),
                java.util.regex.Matcher.quoteReplacement("$2"));
        System.out.println(literalDollar);
        require(result.equals("2"), "literal numeric replacement");
        require(literalDollar.equals("$2"), "quoted replacement");
        boolean rejected = false;
        try {
            "1+1".replaceAll(Pattern.quote("1+1"), "$2");
        } catch (IndexOutOfBoundsException error) {
            rejected = true;
        }
        require(rejected, "unquoted nonexistent group 2");
    }
}
