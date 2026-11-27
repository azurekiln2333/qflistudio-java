import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<String> words = new ArrayList<>(List.of("pear", "apple", "Banana"));
        words.sort(Comparator.naturalOrder());
        System.out.println("natural=" + words);
        words.sort(String.CASE_INSENSITIVE_ORDER);
        System.out.println("ignoreCase=" + words);
        words.sort(Comparator.comparingInt(String::length).reversed().thenComparing(Comparator.naturalOrder()));
        System.out.println("byLength=" + words);
        System.out.println("compare=" + "apple".compareTo("banana"));
        System.out.println("equalsIgnoreCase=" + "Java".equalsIgnoreCase("JAVA"));
        List<String> ties = new ArrayList<>(List.of("bb", "aa", "Bb"));
        ties.sort(Comparator.comparingInt(String::length).reversed().thenComparing(Comparator.naturalOrder()));
        require(ties.equals(List.of("Bb", "aa", "bb")), "exercise102 equal lengths fall back to case-sensitive natural order");
        List<String> empty = new ArrayList<>();
        empty.sort(Comparator.comparingInt(String::length).reversed().thenComparing(Comparator.naturalOrder()));
        require(empty.isEmpty(), "exercise102 empty list stays empty");
    }
}