import java.util.Arrays;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static int[] countingSort(int[] values) {
        if (values.length == 0) {
            return new int[0];
        }
        int max = Arrays.stream(values).max().orElse(0);
        if (max > 10000) {
            return values.clone();
        }
        int[] counts = new int[max + 1];
        for (int value : values) {
            counts[value]++;
        }
        for (int i = 1; i < counts.length; i++) {
            counts[i] += counts[i - 1];
        }
        int[] result = new int[values.length];
        for (int i = values.length - 1; i >= 0; i--) {
            int value = values[i];
            counts[value]--;
            result[counts[value]] = value;
        }
        return result;
    }

    public static void main(String[] args) {
        System.out.println(Arrays.toString(countingSort(new int[] {4, 2, 2, 8, 3, 3, 1})));
        System.out.println(Arrays.toString(countingSort(new int[] {0})));
        System.out.println(Arrays.toString(countingSort(new int[] {})));
        System.out.println(Arrays.toString(countingSort(new int[] {5, 5, 5})));
        int[] unchanged = countingSort(new int[] {10001, 3, 7});
        System.out.println("overThreshold=" + Arrays.toString(unchanged));
        int[] boundary = countingSort(new int[] {10000, 0, 5});
        System.out.println("boundary=" + boundary.length + " last=" + boundary[boundary.length - 1]);
        int[] source = new int[] {10001, 3};
        int[] clone = countingSort(source);
        clone[0] = -1;
        require(source[0] == 10001, "exercise156 the returned clone does not share storage with the input");
        require(Arrays.equals(unchanged, new int[] {10001, 3, 7}), "exercise156 a max above the threshold keeps the original order");
        require(boundary[boundary.length - 1] == 10000, "exercise156 a max equal to the threshold still sorts");
        require(countingSort(new int[] {}).length == 0, "exercise156 the empty array still returns empty");
    }
}