import java.util.Comparator;
import java.util.List;
import java.util.stream.Collectors;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<String> words = List.of("pear", "apple", "pear", "fig", "apple");
        System.out.println("distinct=" + words.stream().distinct().collect(Collectors.toList()));
        System.out.println("sorted=" + words.stream().distinct().sorted().collect(Collectors.toList()));
        System.out.println("byLength=" + words.stream().distinct()
            .sorted(Comparator.comparingInt(String::length).thenComparing(Comparator.naturalOrder()))
            .collect(Collectors.toList()));
        System.out.println("reversed=" + words.stream().distinct()
            .sorted(Comparator.reverseOrder())
            .collect(Collectors.toList()));
        System.out.println("count=" + words.stream().distinct().count());
        List<String> descendingByLength = words.stream().distinct().sorted(Comparator.comparingInt(String::length).reversed()).collect(Collectors.toList());
        require(descendingByLength.equals(List.of("apple", "pear", "fig")), "exercise146 distinct words ordered by length descending");
        require(descendingByLength.indexOf("pear") < descendingByLength.indexOf("fig"), "exercise146 no alphabetical tie-break is invented");
        List<String> tied = List.of("bb", "aa", "cc");
        List<String> tiedResult = tied.stream().distinct().sorted(Comparator.comparingInt(String::length).reversed()).collect(Collectors.toList());
        require(tiedResult.equals(List.of("bb", "aa", "cc")), "exercise146 equal lengths keep encounter order because Stream.sorted is stable");
    }
}