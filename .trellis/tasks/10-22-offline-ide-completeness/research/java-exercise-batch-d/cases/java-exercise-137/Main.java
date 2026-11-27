import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.stream.Collectors;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    record Item(String sku, int qty) {}

    public static void main(String[] args) {
        List<Item> items = List.of(new Item("a", 2), new Item("b", 1), new Item("a", 3));
        Map<String, Integer> merged = items.stream()
            .collect(Collectors.toMap(Item::sku, Item::qty, Integer::max, TreeMap::new));
        System.out.println("merged=" + merged);
        Map<String, String> joined = items.stream()
            .collect(Collectors.toMap(Item::sku, item -> "q" + item.qty, (left, right) -> left + "+" + right, TreeMap::new));
        System.out.println("joined=" + joined);
        try {
            items.stream().collect(Collectors.toMap(Item::sku, Item::qty));
        } catch (IllegalStateException e) {
            System.out.println("duplicateRejected=true");
        }
        Map<String, Integer> unique = List.of(new Item("x", 5)).stream()
            .collect(Collectors.toMap(Item::sku, Item::qty));
        System.out.println("unique=" + unique);
        require(merged.get("a") == 3, "exercise137 the duplicate a keeps the larger quantity 3");
        require(merged.get("a") != 5, "exercise137 the sum rule would give 5 and must be rejected");
        require(merged.get("b") == 1, "exercise137 the single b quantity is unchanged");
        Map<String, Integer> negatives = List.of(new Item("n", -2), new Item("n", -7)).stream()
            .collect(Collectors.toMap(Item::sku, Item::qty, Integer::max, TreeMap::new));
        require(negatives.get("n") == -2, "exercise137 max keeps -2 over -7 for negative quantities");
    }
}