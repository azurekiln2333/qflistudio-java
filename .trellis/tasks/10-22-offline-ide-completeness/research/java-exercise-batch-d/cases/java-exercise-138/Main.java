import java.util.List;
import java.util.stream.Collectors;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    record Stats(long count, int sum) {}

    public static void main(String[] args) {
        List<Integer> values = List.of(4, 8, 15, 16, 23, 42);
        Stats stats = values.stream()
            .collect(Collectors.teeing(
                Collectors.counting(),
                Collectors.summingInt(value -> value),
                Stats::new));
        System.out.println("count=" + stats.count() + " sum=" + stats.sum());
        String range = values.stream()
            .collect(Collectors.teeing(
                Collectors.minBy(Integer::compareTo),
                Collectors.maxBy(Integer::compareTo),
                (min, max) -> min.orElse(0) + ".." + max.orElse(0)));
        System.out.println("range=" + range);
        double average = values.stream()
            .collect(Collectors.teeing(
                Collectors.summingInt(value -> value),
                Collectors.counting(),
                (sum, count) -> sum / (double) count));
        System.out.println("average=" + average);
        String countAndMax = values.stream()
            .collect(Collectors.teeing(Collectors.counting(), Collectors.maxBy(Integer::compareTo), (count, max) -> count + ":" + max.orElse(0)));
        System.out.println("countAndMax=" + countAndMax);
        require(countAndMax.equals("6:42"), "exercise138 six values give count 6 and max 42");
        require(List.<Integer>of().stream().collect(Collectors.teeing(Collectors.counting(), Collectors.maxBy(Integer::compareTo), (count, max) -> count + ":" + max.orElse(0))).equals("0:0"), "exercise138 an empty stream gives 0:0");
        require(List.of(-5, -9).stream().collect(Collectors.teeing(Collectors.counting(), Collectors.maxBy(Integer::compareTo), (count, max) -> count + ":" + max.orElse(0))).equals("2:-9"), "exercise138 all-negative values keep -9 and do not become 0");
    }
}