public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static int distance(String source, String target) {
        int[] previous = new int[target.length() + 1];
        for (int j = 0; j <= target.length(); j++) {
            previous[j] = 2 * j;
        }
        for (int i = 1; i <= source.length(); i++) {
            int[] current = new int[target.length() + 1];
            current[0] = 2 * i;
            for (int j = 1; j <= target.length(); j++) {
                int insert = current[j - 1] + 2;
                int delete = previous[j] + 2;
                int replace = previous[j - 1]
                        + (source.charAt(i - 1) == target.charAt(j - 1) ? 0 : 1);
                current[j] = Math.min(insert, Math.min(delete, replace));
            }
            previous = current;
        }
        return previous[target.length()];
    }

    public static void main(String[] args) throws Exception {
        require(distance("", "abc") == 6, "initial row");
        require(distance("abc", "") == 6, "initial column");
        require(distance("a", "b") == 1, "replacement cost");
        require(distance("abc", "abc") == 0, "equal cost");
        require(distance("a", "bc") == 3, "replacement and insertion");
        require(distance("kitten", "sitting") == 4, "two replacements and insertion");
        System.out.println("exercise115=OK");
    }
}
