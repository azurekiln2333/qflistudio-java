import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        Pattern date = Pattern.compile("(?<year>\\d{4})-(?<month>\\d{2})-(?<day>\\d{2})");
        Matcher matcher = date.matcher("2024-10-22");
        System.out.println("groupCount=" + matcher.groupCount());
        if (matcher.matches()) {
            System.out.println("year=" + matcher.group(1));
            System.out.println("month=" + matcher.group(2));
            System.out.println("day=" + matcher.group(3));
            System.out.println("whole=" + matcher.group());
        }
        Pattern pair = Pattern.compile("(?<key>[a-z]+)=(?<value>\\d+)");
        Matcher keyValue = pair.matcher("port=8080;timeout=30");
        while (keyValue.find()) {
            System.out.println("kv=" + keyValue.group("key") + ":"
                    + keyValue.group("value") + "@" + keyValue.start());
        }
        System.out.println("findCount=" + count(pair, "a=1 b=2 c=3"));
        require(matcher.group("year").equals("2024"), "exercise201 the named year group reads 2024");
        require(matcher.group("month").equals("10"), "exercise201 the named month group reads 10");
        require(matcher.group("day").equals("22"), "exercise201 the named day group reads 22");
        require(matcher.groupCount() == 3, "exercise201 three capture groups remain after the rename");
        Matcher shortInput = date.matcher("2024-10");
        boolean noMatch = !shortInput.matches();
        require(noMatch, "exercise201 a short input does not match the date pattern");
        boolean namedGroupRefused = false;
        try {
            shortInput.group("year");
        } catch (IllegalStateException error) {
            namedGroupRefused = true;
        }
        require(namedGroupRefused, "exercise201 a named group is unavailable before a successful match");
        System.out.println("namedYear=" + matcher.group("year"));
        System.out.println("noMatch=" + noMatch);
        System.out.println("staleGroupRefused=" + namedGroupRefused);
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