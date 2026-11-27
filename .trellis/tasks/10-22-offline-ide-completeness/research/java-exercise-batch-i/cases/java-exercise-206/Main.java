import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    public static void main(String[] args) {
        String lines = "a\nb\nb";
        System.out.println("plain=" + count(Pattern.compile("^b"), lines));
        System.out.println("multiline=" + count(
                Pattern.compile("^b", Pattern.MULTILINE), lines));
        System.out.println("dotAll=" + Pattern.compile("a.b").matcher("a\nb").find());
        System.out.println("dotAllFlag=" + Pattern.compile("a.b", Pattern.DOTALL)
                .matcher("a\nb").find());
        System.out.println("ignoreCase=" + Pattern.compile("qfli", Pattern.CASE_INSENSITIVE)
                .matcher("QFLI").find());
        System.out.println("caseSensitive=" + Pattern.compile("qfli").matcher("QFLI").find());
        System.out.println("comments=" + Pattern.compile("a # 中间注释\n b", Pattern.COMMENTS)
                .matcher("ab").find());
        System.out.println("literal=" + Pattern.compile("a.b", Pattern.LITERAL)
                .matcher("a.b").find());
        System.out.println("inline=" + Pattern.compile("(?im)^qfli$").matcher("QFLI").find());
        boolean both206 = Pattern.compile("^a.*b$", Pattern.MULTILINE | Pattern.DOTALL).matcher("a\nx\nb").find();
        require(both206, "exercise206 multiline and dotall match across newline");
        require(!Pattern.compile("^a.*b$", Pattern.MULTILINE).matcher("a\nx\nb").find(), "exercise206 without dotall fails");
        System.out.println("both=" + both206);
        System.out.println("exercise206=OK");
    }

    static int count(Pattern pattern, String input) {
        Matcher matcher = pattern.matcher(input);
        int total = 0;
        while (matcher.find()) {
            total++;
        }
        return total;
    }
}
