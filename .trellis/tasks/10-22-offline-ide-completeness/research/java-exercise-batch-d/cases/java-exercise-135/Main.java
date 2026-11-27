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

    record Order(String customer, String product, int amount) {}

    public static void main(String[] args) {
        List<Order> orders = List.of(
            new Order("ann", "pen", 3),
            new Order("bob", "book", 2),
            new Order("ann", "book", 5),
            new Order("bob", "pen", 1),
            new Order("ann", "pen", 4));
        Map<String, Integer> totals = orders.stream()
            .collect(Collectors.groupingBy(Order::customer, TreeMap::new, Collectors.summingInt(Order::amount)));
        System.out.println("totals=" + totals);
        Map<String, Map<String, Integer>> byProduct = orders.stream()
            .collect(Collectors.groupingBy(Order::customer, TreeMap::new,
                Collectors.groupingBy(Order::product, TreeMap::new, Collectors.summingInt(Order::amount))));
        System.out.println("byProduct=" + byProduct);
        Map<String, Integer> distinct = orders.stream()
            .collect(Collectors.groupingBy(Order::customer, Collectors.mapping(Order::product, Collectors.collectingAndThen(Collectors.toSet(), java.util.Set::size))));
        System.out.println("distinct=" + new TreeMap<>(distinct));
        Map<String, Long> counts = orders.stream()
            .collect(Collectors.groupingBy(Order::customer, TreeMap::new, Collectors.counting()));
        System.out.println("counts=" + counts);
        System.out.println("annPens=" + byProduct.get("ann").get("pen"));
        require(distinct.get("ann") == 2, "exercise135 ann has two distinct products despite two pen orders");
        require(distinct.get("bob") == 2, "exercise135 bob has two distinct products");
        require(distinct.size() == 2, "exercise135 both customers are present");
    }
}