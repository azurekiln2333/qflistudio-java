import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<String> names = new ArrayList<>(List.of("ann", "", "bob", "  "));
        names.removeIf(String::isBlank);
        names.replaceAll(String::toUpperCase);
        System.out.println("names=" + names);
        Map<String, Integer> stock = new HashMap<>();
        stock.put("pen", 2);
        stock.computeIfAbsent("book", key -> 0);
        stock.merge("pen", 3, Integer::sum);
        stock.compute("book", (key, value) -> value + 5);
        System.out.println("stock=" + new TreeMap<>(stock));
        stock.computeIfPresent("pen", (key, value) -> value == 0 ? null : value - 1);
        System.out.println("afterCompute=" + new TreeMap<>(stock));
        List<String> words = List.of("a", "b", "a", "c", "a", "b");
        Map<String, Integer> counts = new HashMap<>();
        for (String word : words) {
            counts.merge(word, 1, Integer::sum);
        }
        require(counts.equals(Map.of("a", 3, "b", 2, "c", 1)), "exercise133 exact frequency map");
        require(counts.get("c") == 1, "exercise133 missing key starts at 1");
        Map<String, Integer> single = new HashMap<>();
        single.merge("solo", 1, Integer::sum);
        single.merge("solo", 1, Integer::sum);
        require(single.get("solo") == 2, "exercise133 repeated word increments");
    }
}