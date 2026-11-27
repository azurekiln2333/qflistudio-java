import java.util.List;
import java.util.stream.Collectors;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<Integer> values = List.of(2, 4, 6, 7, 8, 10);
        System.out.println("takeWhile=" + values.stream().takeWhile(value -> value % 2 == 0).collect(Collectors.toList()));
        System.out.println("dropWhile=" + values.stream().dropWhile(value -> value % 2 == 0).collect(Collectors.toList()));
        System.out.println("filter=" + values.stream().filter(value -> value % 2 == 0).collect(Collectors.toList()));
        List<String> lines = List.of("header", "data1", "data2", "footer");
        System.out.println("body=" + lines.stream().dropWhile(line -> line.equals("header")).takeWhile(line -> !line.equals("footer")).collect(Collectors.toList()));
        List<Integer> numbers = List.of(-3, -1, 2, -5);
        List<Integer> negativePrefix = numbers.stream().takeWhile(value -> value < 0).collect(Collectors.toList());
        System.out.println("negativePrefix=" + negativePrefix);
        require(negativePrefix.equals(List.of(-3, -1)), "exercise141 takeWhile keeps only the leading negative run");
        require(numbers.stream().filter(value -> value < 0).collect(Collectors.toList()).equals(List.of(-3, -1, -5)), "exercise141 filter would wrongly retain -5");
    }
}