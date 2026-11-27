public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static boolean isPalindrome(String text) {
        int left = 0;
        int right = text.length() - 1;
        while (left < right) {
            char a = text.charAt(left);
            char b = text.charAt(right);
            if (!Character.isDigit(a)) {
                left++;
            } else if (!Character.isDigit(b)) {
                right--;
            } else if (Character.toLowerCase(a) != Character.toLowerCase(b)) {
                return false;
            } else {
                left++;
                right--;
            }
        }
        return true;
    }

    public static void main(String[] args) {
        System.out.println("plain=" + isPalindrome("noon"));
        System.out.println("sentence=" + isPalindrome("A man, a plan, a canal: Panama"));
        System.out.println("negative=" + isPalindrome("java"));
        System.out.println("single=" + isPalindrome("x"));
        System.out.println("empty=" + isPalindrome(""));
        require(isPalindrome("12a21"), "exercise111 letters inside a digit string are skipped on both sides");
        require(isPalindrome("1221!"), "exercise111 a trailing non-digit is skipped from the right");
        require(isPalindrome("!1221"), "exercise111 a leading non-digit is skipped from the left");
        require(!isPalindrome("1231"), "exercise111 differing digits are not a palindrome");
        require(!isPalindrome("12x31"), "exercise111 a skipped inner character does not rescue a mismatch");
        require(isPalindrome("abc"), "exercise111 a string with no digits is skipped entirely under the digit-only policy");
        require(!Character.isDigit('a') && Character.isDigit('7'), "exercise111 the predicate is digit-only");
    }
}