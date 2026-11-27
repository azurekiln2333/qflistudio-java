import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.PriorityQueue;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static List<Integer> reference(int[] values, int k) {
        int[] sorted = values.clone();
        java.util.Arrays.sort(sorted);
        List<Integer> result = new ArrayList<>();
        for (int i = sorted.length - Math.min(Math.max(k, 0), sorted.length); i < sorted.length; i++) {
            result.add(sorted[i]);
        }
        return result;
    }

    static List<Integer> topK(int[] values, int k) {
        if (k <= 0) {
            return List.of();
        }
        PriorityQueue<Integer> heap = new PriorityQueue<>();
        for (int value : values) {
            if (heap.size() < k) {
                heap.add(value);
            } else if (value > heap.peek()) {
                heap.poll();
                heap.add(value);
            }
        }
        List<Integer> result = new ArrayList<>(heap);
        Collections.sort(result);
        return result;
    }

    public static void main(String[] args) {
        require(topK(new int[] {}, 3).isEmpty(), "empty");
        require(topK(new int[] {1, 2}, 0).isEmpty(), "k zero");
        require(topK(new int[] {1, 2}, -1).isEmpty(), "k negative");
        require(topK(new int[] {7, 3, 9, 1, 9, 5, 8}, 3).equals(List.of(8, 9, 9)), "duplicates");
        require(topK(new int[] {2, 1}, 1).equals(List.of(2)), "k one");
        require(topK(new int[] {2, 1}, 5).equals(List.of(1, 2)), "k above length");
        for (int length = 0; length <= 20; length++) {
            int[] values = new int[length];
            for (int i = 0; i < length; i++) {
                values[i] = (i * 7 + length) % 11 - 5;
            }
            for (int k = -1; k <= length + 2; k++) {
                require(topK(values, k).equals(reference(values, k)), "sorted reference n=" + length + " k=" + k);
            }
        }
        System.out.println("exercise273=OK");
    }
}
