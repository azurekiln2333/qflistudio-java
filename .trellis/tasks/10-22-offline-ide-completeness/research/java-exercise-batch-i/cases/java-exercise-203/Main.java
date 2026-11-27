import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    public static void main(String[] args) {
        String text = "price 100 USD, cost 250 CNY";
        print("cny", "\\d+(?= CNY)", text);
        print("price", "(?<=price )\\d+", text);
        print("notUsd", "\\b(?!USD\\b)\\w+\\b", "USD RMB EUR");
        print("word", "\\bc\\w*\\b", "cat cut ct ac");
        print("varLookbehind", "(?<=ab+)c", "abbc");
        System.out.println("badRange=" + compile("[z-a]"));
        Pattern p203 = Pattern.compile("\\d+(?=\\s[A-Z]{3})");
        Matcher m203 = p203.matcher(text);
        StringBuilder units203 = new StringBuilder();
        while (m203.find()) {
            if (units203.length() > 0) {
                units203.append(",");
            }
            units203.append(m203.group());
        }
        require(units203.toString().equals("100,250"), "exercise203 three-letter units");
        require(!p203.matcher("7 usd").find(), "exercise203 lowercase unit rejected");
        Matcher two203 = p203.matcher("5 AB, 6 ABCD");
        StringBuilder twoUnits203 = new StringBuilder();
        while (two203.find()) {
            if (twoUnits203.length() > 0) {
                twoUnits203.append(",");
            }
            twoUnits203.append(two203.group());
        }
        require(twoUnits203.toString().equals("6"), "exercise203 two-letter AB rejected and ABCD prefix accepted");
        System.out.println("units=" + units203);
        System.out.println("exercise203=OK");
    }

    static void print(String label, String regex, String input) {
        Matcher matcher = Pattern.compile(regex).matcher(input);
        while (matcher.find()) {
            System.out.println(label + "=" + matcher.group());
        }
    }

    static boolean compile(String regex) {
        try {
            Pattern.compile(regex);
            return true;
        } catch (RuntimeException error) {
            return false;
        }
    }
}
