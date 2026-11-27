import java.util.ArrayDeque;
import java.util.Arrays;
import java.util.Deque;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static int[] maxWindow(int[] values, int k) {
        if (k <= 0 || values.length == 0) {
            return new int[0];
        }
        int[] result = new int[values.length - k + 1];
        Deque<Integer> index = new ArrayDeque<>();
        int at = 0;
        for (int i = 0; i < values.length; i++) {
            if (!index.isEmpty() && index.peekFirst() <= i - k) {
                index.pollFirst();
            }
            while (!index.isEmpty() && values[index.peekLast()] >= values[i]) {
                index.pollLast();
            }
            index.offerLast(i);
            if (i >= k - 1) {
                result[at] = values[index.peekFirst()];
                at++;
            }
        }
        return result;
    }

    public static void main(String[] args) {
        int[] values = {1, 3, -1, -3, 5, 3, 6, 7};
        System.out.println(Arrays.toString(maxWindow(values, 3)));
        System.out.println(Arrays.toString(maxWindow(values, 1)));
        System.out.println(Arrays.toString(maxWindow(values, 8)));
        System.out.println(Arrays.toString(maxWindow(values, 0)));
        require(Arrays.equals(maxWindow(values, 3), new int[] {-1, -3, -3, -3, 3, 3}), "exercise131 k=3 minima");
        require(Arrays.equals(maxWindow(new int[] {2, 2, 2}, 2), new int[] {2, 2}), "exercise131 equal elements");
        require(Arrays.equals(maxWindow(values, 1), new int[] {1, 3, -1, -3, 5, 3, 6, 7}), "exercise131 k=1 keeps every value");
        require(maxWindow(values, -1).length == 0, "exercise131 invalid k returns empty");
        require(maxWindow(new int[0], 3).length == 0, "exercise131 empty input returns empty");
    }
}