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

    public static void main(String[] args) {
        List<Integer> scores = List.of(88, 42, 95, 61, 30, 77);
        Map<Boolean, List<Integer>> split = scores.stream()
            .collect(Collectors.partitioningBy(score -> score >= 60));
        System.out.println("pass=" + split.get(true));
        System.out.println("fail=" + split.get(false));
        Map<Boolean, Long> counts = scores.stream()
            .collect(Collectors.partitioningBy(score -> score >= 75, Collectors.counting()));
        System.out.println("counts=" + new TreeMap<>(counts));
        Map<Boolean, Double> averages = scores.stream()
            .collect(Collectors.partitioningBy(score -> score >= 60, Collectors.averagingInt(score -> score)));
        System.out.println("avgPass=" + averages.get(true));
        System.out.println("avgFail=" + averages.get(false));
        System.out.println("keys=" + new java.util.TreeSet<>(split.keySet()));
        require(counts.get(true) == 3, "exercise136 three scores reach the 75 line");
        require(counts.get(false) == 3, "exercise136 three scores fall below the 75 line");
        require(counts.get(true) + counts.get(false) == scores.size(), "exercise136 every score is partitioned exactly once");
        require(List.of(75, 74).stream().collect(Collectors.partitioningBy(score -> score >= 75)).get(true).equals(List.of(75)), "exercise136 the 75 threshold is inclusive");
        require(split.get(true).equals(List.of(88, 95, 61, 77)), "exercise136 the legacy split view keeps its own 60 threshold");
        require(split.keySet().size() == 2, "exercise136 partitioning keeps both boolean keys");
    }
}