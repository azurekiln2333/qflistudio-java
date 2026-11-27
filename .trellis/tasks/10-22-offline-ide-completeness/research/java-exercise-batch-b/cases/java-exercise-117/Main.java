public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static int longestLength(String text) {
        return longest(text).length();
    }

    static String longest(String text) {
        int bestStart = 0;
        int bestLength = 0;
        for (int center = 0; center < text.length(); center++) {
            int odd = expand(text, center, center);
            int even = expand(text, center, center + 1);
            int length = Math.max(odd, even);
            if (length > bestLength) {
                bestLength = length;
                bestStart = center - (length - 1) / 2;
            }
        }
        return text.substring(bestStart, bestStart + bestLength);
    }

    static int expand(String text, int left, int right) {
        while (left >= 0 && right < text.length() && text.charAt(left) == text.charAt(right)) {
            left--;
            right++;
        }
        return right - left - 1;
    }

    public static void main(String[] args) {
        System.out.println("babad=" + longest("babad"));
        System.out.println("cbbd=" + longest("cbbd"));
        System.out.println("aba=" + longest("aba"));
        System.out.println("single=" + longest("x"));
        require(longestLength("") == 0, "exercise117 the empty string has palindrome length 0");
        require(longestLength("babad") == 3, "exercise117 an odd palindrome has length 3");
        require(longestLength("cbbd") == 2, "exercise117 an even palindrome has length 2");
        require(longestLength("x") == 1, "exercise117 a single character has length 1");
        require(longestLength("babad") == longest("babad").length(), "exercise117 the length wrapper agrees with the substring helper");
    }
}