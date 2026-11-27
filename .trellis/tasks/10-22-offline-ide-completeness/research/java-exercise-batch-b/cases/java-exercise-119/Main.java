import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static String keyOf(String word) {
        int[] count = new int[26];
        for (char c : word.toCharArray()) {
            count[c - 97]++;
        }
        StringBuilder key = new StringBuilder();
        for (int i = 0; i < 26; i++) {
            if (count[i] > 0) {
                key.append((char) ('a' + i)).append(count[i]);
            }
        }
        return key.toString();
    }

    public static void main(String[] args) {
        List<String> words = List.of("eat", "tea", "tan", "ate", "nat", "bat");
        Map<String, List<String>> grouped = new LinkedHashMap<>();
        for (String word : words) {
            grouped.computeIfAbsent(keyOf(word), key -> new ArrayList<>()).add(word);
        }
        System.out.println("groups=" + grouped);
        System.out.println("keys=" + new TreeMap<>(grouped).keySet());
        System.out.println("count=" + grouped.size());
        System.out.println("oneGroup=" + grouped.get(keyOf("eat")));
        require(keyOf("eat").equals(keyOf("tea")), "exercise119 the count key groups anagrams");
        require(!keyOf("eat").equals(keyOf("tan")), "exercise119 the count key separates non-anagrams");
        require(!keyOf("a").equals(keyOf("aaaaaaaaaa")), "exercise119 count 1 and count 10 produce different keys");
        require(keyOf("aab").equals(keyOf("aba")), "exercise119 repeated letters are counted, not sorted");
        require(grouped.get(keyOf("eat")).equals(List.of("eat", "tea", "ate")), "exercise119 the eat group keeps first-appearance order");
    }
}