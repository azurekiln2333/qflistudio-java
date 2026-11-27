import java.util.ArrayList;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static int[] prefixFunction(String pattern) {
        int[] table = new int[pattern.length()];
        int matched = 0;
        for (int i = 1; i < pattern.length(); i++) {
            while (matched > 0 && pattern.charAt(i) != pattern.charAt(matched)) {
                matched = table[matched - 1];
            }
            if (pattern.charAt(i) == pattern.charAt(matched)) {
                matched++;
            }
            table[i] = matched;
        }
        return table;
    }

    static int search(String text, String pattern) {
        if (pattern.isEmpty()) {
            return 0;
        }
        int[] table = prefixFunction(pattern);
        int matched = 0;
        for (int i = 0; i < text.length(); i++) {
            while (matched > 0 && text.charAt(i) != pattern.charAt(matched)) {
                matched = table[matched - 1];
            }
            if (text.charAt(i) == pattern.charAt(matched)) {
                matched++;
            }
            if (matched == pattern.length()) {
                return i - pattern.length() + 1;
            }
        }
        return -1;
    }

    public static void main(String[] args) {
        System.out.println(java.util.Arrays.toString(prefixFunction("ababaca")));
        System.out.println(search("ababababaca", "ababaca"));
        System.out.println(search("aaaaa", "aa"));
        System.out.println(search("abc", "z"));
        require(search("ababababaca", "ababaca") == 4, "exercise114 the only occurrence is index 4");
        require(search("aaaaa", "aa") == 0, "exercise114 the first of repeated overlapping matches is index 0");
        require(search("abcabc", "cab") == 2, "exercise114 an interior match is found");
        require(search("abc", "z") == -1, "exercise114 an absent pattern returns -1");
        require(search("abc", "") == 0, "exercise114 an empty pattern follows the String.indexOf policy of index 0");
        require(search("", "a") == -1, "exercise114 an empty text has no nonempty pattern");
    }
}