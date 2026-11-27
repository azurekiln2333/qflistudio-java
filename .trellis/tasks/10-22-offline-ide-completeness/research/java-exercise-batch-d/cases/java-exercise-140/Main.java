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
        List<Integer> fibonacci = Stream.iterate(new int[] {0, 1}, pair -> new int[] {pair[1], pair[0] + pair[1]})
            .limit(8)
            .map(pair -> pair[0])
            .collect(Collectors.toList());
        System.out.println("fibonacci=" + fibonacci);
        List<Integer> powers = Stream.iterate(1, value -> value * 2)
            .limit(6)
            .collect(Collectors.toList());
        System.out.println("powers=" + powers);
        List<Integer> bounded = Stream.iterate(1, value -> value <= 20, value -> value * 3)
            .collect(Collectors.toList());
        System.out.println("bounded=" + bounded);
        List<Integer> constant = Stream.generate(() -> 7)
            .limit(4)
            .collect(Collectors.toList());
        System.out.println("constant=" + constant);
        List<Integer> tens = Stream.iterate(10, v -> v + 10).limit(5).collect(Collectors.toList());
        System.out.println("tens=" + tens);
        require(tens.equals(List.of(10, 20, 30, 40, 50)), "exercise140 the first five multiples of ten are 10,20,30,40,50");
        require(tens.size() == 5, "exercise140 limit(5) keeps exactly five elements");
        require(Stream.iterate(10, v -> v + 10).limit(6).collect(Collectors.toList()).get(5) == 60, "exercise140 a sixth element would appear without limit(5)");
    }
}