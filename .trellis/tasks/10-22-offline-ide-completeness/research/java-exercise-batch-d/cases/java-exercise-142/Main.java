import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<String> log = new ArrayList<>();
        List<Integer> lazy = List.of(1, 2, 3, 4);
        var pipeline = lazy.stream()
            .peek(value -> log.add("peek" + value))
            .map(value -> value * 10);
        System.out.println("beforeTerminal=" + log);
        List<Integer> result = pipeline.collect(Collectors.toList());
        System.out.println("afterTerminal=" + log);
        System.out.println("result=" + result);
        List<String> shortCircuit = new ArrayList<>();
        lazy.stream()
            .peek(value -> shortCircuit.add("p" + value))
            .anyMatch(value -> value == 2);
        System.out.println("shortCircuit=" + shortCircuit);
        List<String> fresh = new ArrayList<>();
        boolean hit = lazy.stream().peek(value -> fresh.add("p" + value)).anyMatch(value -> value == 2);
        System.out.println("hit=" + hit);
        System.out.println("fresh=" + fresh);
        require(hit, "exercise142 anyMatch finds 2");
        require(fresh.equals(List.of("p1", "p2")), "exercise142 short-circuit visits only 1 and 2, not 3 and 4");
        require(fresh.size() == 2, "exercise142 the peek side effect ran exactly twice");
    }
}