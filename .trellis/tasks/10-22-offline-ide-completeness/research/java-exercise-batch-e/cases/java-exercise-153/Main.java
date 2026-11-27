import java.util.OptionalDouble;
import java.util.OptionalInt;
import java.util.stream.IntStream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        OptionalInt max = IntStream.of(4, 8, 15, 16, 23, 42).max();
        int[] values = {4, 8, 15, 16, 23, 42};
        int maxValue = java.util.Arrays.stream(values).max().orElse(0);
        require(maxValue == 42, "exercise153 a non-empty array keeps its maximum");
        System.out.println("max=" + max.getAsInt());
        OptionalInt emptyMax = IntStream.empty().max();
        System.out.println("emptyMax=" + emptyMax.orElse(-1));
        System.out.println("emptyPresent=" + emptyMax.isPresent());
        OptionalDouble average = IntStream.rangeClosed(1, 4).average();
        System.out.println("average=" + average.getAsDouble());
        System.out.println("averageOr=" + IntStream.empty().average().orElse(0.0));
        System.out.println("boxed=" + IntStream.of(2, 4).boxed().map(value -> value + 1).toList());
        values = new int[0];
        require(java.util.Arrays.stream(values).max().orElse(0) == 0, "exercise153 an empty array returns the 0 fallback");
        values = new int[] {-5, -2, -9};
        require(java.util.Arrays.stream(values).max().orElse(0) == -2, "exercise153 a negative-only array keeps a negative maximum");
        require(maxValue == 42, "exercise153 maxValue keeps the first result");
    }
}