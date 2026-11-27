import java.util.HashMap;
import java.util.Map;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static String longestUnique(String text) {
        Map<Character, Integer> lastSeen = new HashMap<>();
        int bestStart = 0;
        int bestLength = 0;
        int left = 0;
        for (int right = 0; right < text.length(); right++) {
            char c = text.charAt(right);
            Integer previous = lastSeen.get(c);
            if (previous != null && previous >= left) {
                left = previous + 1;
            }
            lastSeen.put(c, right);
            if (right - left + 1 > bestLength) {
                bestLength = right - left + 1;
                bestStart = left;
            }
        }
        return text.substring(bestStart, bestStart + bestLength);
    }

    public static void main(String[] args) {
        System.out.println("abcabcbb=" + longestUnique("abcabcbb"));
        System.out.println("bbbbb=" + longestUnique("bbbbb"));
        System.out.println("pwwkew=" + longestUnique("pwwkew"));
        System.out.println("empty=" + longestUnique(""));
        System.out.println("single=" + longestUnique("a"));
        System.out.println("allUnique=" + longestUnique("abcdef"));
        require(longestUnique("abcabcbb").equals("abc"), "exercise159 the first maximal window is abc");
        require(longestUnique("pwwkew").equals("wke"), "exercise159 the maximal window is wke");
        require(longestUnique("").isEmpty(), "exercise159 the empty text returns the empty string");
        require(longestUnique("abcdef").equals("abcdef"), "exercise159 an all-unique text returns the whole text");
        require("abcabcbb".contains(longestUnique("abcabcbb")), "exercise159 the returned window is contiguous in the source");
        String window = longestUnique("abcabcbb");
        require(window.chars().distinct().count() == window.length(), "exercise159 the returned window has no repeated character");
    }
}