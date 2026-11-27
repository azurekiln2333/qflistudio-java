import java.util.Arrays;
import java.util.regex.Pattern;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    public static void main(String[] args) {
        System.out.println("all=" + Arrays.toString("a,b,,c".split(",")));
        System.out.println("limit2=" + Arrays.toString("a,b,,c".split(",", 2)));
        System.out.println("limitNeg=" + Arrays.toString("a,b,,c".split(",", -1)));
        System.out.println("trailing=" + Arrays.toString("a,b,,".split(",")));
        System.out.println("trailingNeg=" + Arrays.toString("a,b,,".split(",", -1)));
        System.out.println("trimmed=" + Arrays.toString("  a  b  ".split("\\s+")));
        System.out.println("digits=" + Arrays.toString(Pattern.compile("\\d+")
                .split("a1b22c333")));
        System.out.println("fields=" + "id,,3".split(",", -1).length);
        String[] escaped205 = "1.2.3".split("\\.");
        require(escaped205.length == 3, "exercise205 escaped dot has three parts");
        require(escaped205[0].equals("1") && escaped205[1].equals("2") && escaped205[2].equals("3"), "exercise205 parts are 1 2 3");
        String[] wildcard205 = "1.2.3".split(".");
        require(wildcard205.length == 0, "exercise205 wildcard dot yields empty array");
        System.out.println("escaped=" + Arrays.toString(escaped205));
        System.out.println("wildcardLen=" + wildcard205.length);
        System.out.println("exercise205=OK");
    }
}
