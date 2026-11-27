import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final Pattern LINE = Pattern.compile("(?<level>[A-Z]+) (?<time>[0-9]{2}:[0-9]{2}) (?<msg>.*)");

    static String parse(String line) {
        Matcher matcher = LINE.matcher(line);
        if (!matcher.matches()) {
            return "invalid: " + line;
        }
        return matcher.group("level") + "/" + matcher.group("time") + "/" + matcher.group("msg");
    }

    public static void main(String[] args) {
        System.out.println(parse("INFO 09:30 service started"));
        System.out.println(parse("ERROR 10:01 disk full"));
        System.out.println(parse("debug 10:02 short level"));
        System.out.println(parse("INFO 9:03 bad time"));
        System.out.println("groups=" + LINE.matcher("WARN 11:59 slow").groupCount());
        require(parse("INFO 09:30 ").equals("INFO/09:30/"), "exercise113 an empty message after the required space matches");
        require(parse("INFO 09:30").equals("invalid: INFO 09:30"), "exercise113 the required space before the message is not optional");
        require(parse("WARN 11:59 slow").equals("WARN/11:59/slow"), "exercise113 a nonempty message is preserved");
        require(parse("debug 10:02 short level").startsWith("invalid: "), "exercise113 a lowercase level is rejected");
        require(parse("INFO 9:03 bad time").startsWith("invalid: "), "exercise113 a one-digit hour is rejected");
        require(LINE.matcher("WARN 11:59 ").groupCount() == 3, "exercise113 named groups stay three");
    }
}