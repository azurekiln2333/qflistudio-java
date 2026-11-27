import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<Integer> values = List.of(3, 8, 12, 15);
        System.out.println("anyEven=" + values.stream().anyMatch(value -> value % 2 == 0));
        System.out.println("allEven=" + values.stream().allMatch(value -> value % 2 == 0));
        System.out.println("noneNegative=" + values.stream().noneMatch(value -> value < 0));
        System.out.println("allPositive=" + values.stream().allMatch(value -> value > 0));
        List<Integer> empty = List.of();
        System.out.println("emptyAny=" + empty.stream().anyMatch(value -> true));
        System.out.println("emptyAll=" + empty.stream().allMatch(value -> false));
        System.out.println("emptyNone=" + empty.stream().noneMatch(value -> true));
        System.out.println("anyGreaterThan10=" + values.stream().anyMatch(value -> value > 10));
        boolean safe = values.stream().noneMatch(value -> value < 0);
        System.out.println("safe=" + safe);
        require(safe, "exercise143 the fixture has no negative value");
        require(!List.of(3, -1).stream().noneMatch(value -> value < 0), "exercise143 one negative value makes noneMatch false");
        require(List.<Integer>of().stream().noneMatch(value -> value < 0), "exercise143 an empty stream is vacuously safe");
    }
}