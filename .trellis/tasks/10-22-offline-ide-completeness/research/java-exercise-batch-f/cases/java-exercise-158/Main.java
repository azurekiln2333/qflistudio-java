import java.util.Arrays;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static int[] prefix(int[] values) {
        int[] prefix = new int[values.length + 1];
        for (int i = 0; i < values.length; i++) {
            prefix[i + 1] = prefix[i] + values[i];
        }
        return prefix;
    }

    static int range(int[] prefix, int left, int right) {
        return prefix[right] - prefix[left];
    }

    public static void main(String[] args) {
        int[] values = {3, 1, 4, 1, 5, 9, 2};
        int[] prefix = prefix(values);
        System.out.println("prefix=" + Arrays.toString(prefix));
        System.out.println("sum0to7=" + range(prefix, 0, 7));
        System.out.println("sum1to4=" + range(prefix, 1, 4));
        System.out.println("sum0to0=" + range(prefix, 0, 0));
        System.out.println("full=" + prefix[values.length]);
        System.out.println("average=" + (prefix[values.length] / (double) values.length));
        int total = range(prefix, 2, 6);
        System.out.println("total=" + total);
        require(total == 19, "exercise158 indices 2 through 5 sum to 19");
        require(total == range(prefix, 2, 5) + values[5], "exercise158 the half-open end 6 keeps index 5");
        require(range(prefix, 3, 3) == 0, "exercise158 an empty range sums to zero");
    }
}