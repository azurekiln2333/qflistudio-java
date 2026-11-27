import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.Stream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<Integer> values = List.of(1, 2, 3, 4, 5, 6);
        List<Integer> repeated = values.stream()
            .<Integer>mapMulti((value, downstream) -> {
                if (value % 2 == 0) {
                    downstream.accept(value);
                    downstream.accept(value * 10);
                }
            })
            .collect(Collectors.toList());
        System.out.println("repeated=" + repeated);
        List<String> pairs = values.stream()
            .<String>mapMulti((value, downstream) -> {
                downstream.accept("v" + value);
                if (value > 4) {
                    downstream.accept("big" + value);
                }
            })
            .collect(Collectors.toList());
        System.out.println("pairs=" + pairs);
        System.out.println("count=" + pairs.size());
        System.out.println("viaStream=" + Stream.of(1, 2, 3).mapMulti((Integer value, java.util.function.Consumer<Integer> out) -> out.accept(value * 2)).collect(Collectors.toList()));
        values = List.of(-3, -2, -1, 0, 1);
        List<Integer> squares = values.stream().<Integer>mapMulti((value, out) -> { if (value % 2 != 0) { out.accept(value * value); } }).collect(Collectors.toList());
        require(squares.equals(List.of(9, 1, 1)), "exercise147 negative odd squares");
        System.out.println("squares=" + squares);
        System.out.println("exercise147=OK");
    }
}
