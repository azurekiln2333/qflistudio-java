public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static int[][] buildTable(String a, String b) {
        int[][] dp = new int[a.length() + 1][b.length() + 1];
        for (int i = 1; i <= a.length(); i++) {
            for (int j = 1; j <= b.length(); j++) {
                if (a.charAt(i - 1) == b.charAt(j - 1)) {
                    dp[i][j] = dp[i - 1][j - 1] + 1;
                } else {
                    dp[i][j] = Math.max(dp[i - 1][j], dp[i][j - 1]);
                }
            }
        }
        return dp;
    }

    static String lcs(String a, String b) {
        int[][] dp = buildTable(a, b);
        StringBuilder sb = new StringBuilder();
        int i = a.length();
        int j = b.length();
        while (i > 0 && j > 0) {
            if (a.charAt(i - 1) == b.charAt(j - 1)) {
                sb.append(a.charAt(i - 1));
                i--;
                j--;
            } else if (dp[i - 1][j] >= dp[i][j - 1]) {
                i--;
            } else {
                j--;
            }
        }
        return sb.reverse().toString();
    }

    public static void main(String[] args) {
        String a = "agbdba";
        int best = buildTable(a, new StringBuilder(a).reverse().toString())[a.length()][a.length()];
        require(best == 5, "exercise116 the LPS length of agbdba is 5 as a subsequence");
        require(buildTable("abcde", "edcba")[5][5] == 1, "exercise116 a distinct-character string has LPS 1");
        require(buildTable("", "")[0][0] == 0, "exercise116 the empty string has LPS 0");
        require(buildTable("aab", "baa")[3][3] == 2, "exercise116 aab has LPS 2");
        System.out.println("length=" + buildTable("AGGTAB", "GXTXAYB")[6][7]);
        System.out.println("lcs=" + lcs("AGGTAB", "GXTXAYB"));
        System.out.println("none=" + lcs("abc", "xyz"));
        System.out.println("self=" + lcs("java", "java"));
    }
}