import java.util.IntSummaryStatistics;
import java.util.stream.IntStream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        System.out.println("sum=" + IntStream.rangeClosed(1, 5).sum());
        System.out.println("range=" + IntStream.range(0, 3).boxed().toList());
        IntSummaryStatistics stats = IntStream.of(4, 8, 15, 16, 23, 42).summaryStatistics();
        System.out.println("count=" + stats.getCount() + " min=" + stats.getMin() + " max=" + stats.getMax());
        System.out.println("sumAll=" + stats.getSum());
        System.out.println("average=" + stats.getAverage());
        System.out.println("squares=" + IntStream.rangeClosed(1, 4).map(value -> value * value).boxed().toList());
        System.out.println("evens=" + IntStream.rangeClosed(1, 6).filter(value -> value % 2 == 0).count());
        int total = IntStream.rangeClosed(1, 100).filter(v -> v % 3 == 0).sum();
        System.out.println("total=" + total);
        require(total == 1683, "exercise139 multiples of three from 1 to 100 sum to 1683");
        require(IntStream.rangeClosed(1, 99).filter(v -> v % 3 == 0).sum() == total, "exercise139 ending the range at 99 does not change the sum because 100 is not a multiple of three");
        require(IntStream.rangeClosed(1, 100).filter(v -> v % 3 == 0).max().orElse(-1) == 99, "exercise139 the largest kept multiple is 99");
        require(IntStream.rangeClosed(1, 100).filter(v -> v % 3 == 0).count() == 33, "exercise139 thirty-three multiples are kept");
    }
}