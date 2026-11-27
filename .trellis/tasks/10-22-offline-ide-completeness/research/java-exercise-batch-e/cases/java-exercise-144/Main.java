import java.util.List;
import java.util.Optional;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<Integer> values = List.of(3, 5, 7, 9);
        List<String> words = List.of("a", "bb", "ccc");
        int length = words.stream().map(String::length).reduce(0, Integer::sum);
        require(length == 6, "exercise144 reduced length is 1 + 2 + 3");
        int emptyLength = List.<String>of().stream().map(String::length).reduce(0, Integer::sum);
        require(emptyLength == 0, "exercise144 the identity 0 folds an empty stream to 0");
        List<String> unicode = List.of("😀");
        int unicodeLength = unicode.stream().map(String::length).reduce(0, Integer::sum);
        require(unicodeLength == 2, "exercise144 String::length counts UTF-16 units, so one emoji is 2");
        require(unicode.get(0).codePointCount(0, unicode.get(0).length()) == 1, "exercise144 the same text is one code point");
        Optional<Integer> sum = values.stream().reduce(Integer::sum);
        System.out.println("sum=" + sum.orElse(0));
        int withIdentity = values.stream().reduce(100, Integer::sum);
        System.out.println("withIdentity=" + withIdentity);
        Optional<Integer> max = values.stream().reduce(Integer::max);
        System.out.println("max=" + max.orElseThrow());
        String joined = values.stream().reduce("", (text, value) -> text + value, (left, right) -> left + right);
        System.out.println("joined=" + joined);
        Optional<Integer> emptySum = List.<Integer>of().stream().reduce(Integer::sum);
        System.out.println("emptyPresent=" + emptySum.isPresent());
        System.out.println("emptyIdentity=" + List.<Integer>of().stream().reduce(0, Integer::sum));
    }
}