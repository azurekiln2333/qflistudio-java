import java.util.ArrayList;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final long BASE = 31;
    static final long MOD = 1000000007L;

    static List<Integer> search(String text, String pattern) {
        List<Integer> hits = new ArrayList<>();
        int m = pattern.length();
        if (m == 0 || m > text.length()) {
            return hits;
        }
        long target = 0;
        long window = 0;
        long highest = 1;
        for (int i = 0; i < m; i++) {
            target = (target * BASE + pattern.charAt(i)) % MOD;
            window = (window * BASE + text.charAt(i)) % MOD;
            if (i < m - 1) {
                highest = highest * BASE % MOD;
            }
        }
        for (int start = 0; start + m <= text.length(); start++) {
            if (window == target && text.regionMatches(start, pattern, 0, m)) {
                hits.add(start);
            }
            if (start + m < text.length()) {
                long out = text.charAt(start) * highest % MOD;
                window = ((window - out + MOD) % MOD * BASE + text.charAt(start + m)) % MOD;
            }
        }
        return hits;
    }

    public static void main(String[] args) {
        System.out.println(search("abracadabra", "abra"));
        System.out.println(search("aaaa", "aa"));
        System.out.println(search("abc", "d"));
        System.out.println(search("abc", "abcd"));
        require(BASE == 31, "exercise118 BASE is now 31");
        require(search("abracadabra", "abra").equals(List.of(0, 7)), "exercise118 BASE 31 keeps both non-overlapping hits");
        require(search("aaaa", "aa").equals(List.of(0, 1, 2)), "exercise118 BASE 31 keeps overlapping hits");
        require(search("abc", "d").isEmpty(), "exercise118 an absent pattern has no hits");
        require(search("abc", "abcd").isEmpty(), "exercise118 a longer pattern has no hits");
    }
}