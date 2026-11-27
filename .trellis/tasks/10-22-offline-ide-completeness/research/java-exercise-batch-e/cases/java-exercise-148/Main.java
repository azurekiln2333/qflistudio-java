import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<String> names = List.of("ann", "bob", "cara");
        List<String> numbered = IntStream.range(0, names.size()).mapToObj(i -> names.get(i) + ":" + names.get(i).length()).collect(Collectors.toList());
        require(numbered.equals(List.of("ann:3", "bob:3", "cara:4")), "exercise148 each name carries its own length");
        require(!numbered.get(0).contains("1."), "exercise148 no index prefix remains");
        List<String> none = List.of();
        List<String> noneMapped = IntStream.range(0, none.size()).mapToObj(i -> none.get(i) + ":" + none.get(i).length()).collect(Collectors.toList());
        require(noneMapped.isEmpty(), "exercise148 an empty list yields an empty result");
        System.out.println(numbered);
        List<String> skipped = IntStream.range(0, names.size())
            .filter(index -> index % 2 == 0)
            .mapToObj(index -> names.get(index))
            .collect(Collectors.toList());
        System.out.println("evenIndex=" + skipped);
        String joined = IntStream.range(0, names.size())
            .mapToObj(index -> names.get(index).toUpperCase())
            .collect(Collectors.joining("/"));
        System.out.println("joined=" + joined);
        System.out.println("lastIndex=" + (IntStream.range(0, names.size()).max().orElse(-1)));
    }
}