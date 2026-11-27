import java.util.Arrays;
import java.util.List;
import java.util.StringJoiner;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        String csv = "a,b,,c";
        System.out.println(Arrays.toString(csv.split(",")));
        System.out.println(Arrays.toString(csv.split(",", -1)));
        System.out.println(Arrays.toString(csv.split(",", 2)));
        System.out.println(String.join("|", "x", "y", "z"));
        StringJoiner joiner = new StringJoiner(",", "[", "]");
        joiner.add("1").add("2");
        System.out.println(joiner);
        String[] parts = csv.split(",", -1);
        System.out.println("size=" + parts.length);
        require(parts.length == 4, "exercise109 a,b,,c splits into four entries");
        require(parts[2].isEmpty(), "exercise109 the middle empty field is retained");
        String[] trailing = "a,b,,".split(",", -1);
        require(trailing.length == 4, "exercise109 negative limit retains trailing empties");
        require(trailing[2].isEmpty() && trailing[3].isEmpty(), "exercise109 both trailing fields are empty");
        require("a,b,,".split(",").length == 2, "exercise109 default split drops trailing empties");
    }
}