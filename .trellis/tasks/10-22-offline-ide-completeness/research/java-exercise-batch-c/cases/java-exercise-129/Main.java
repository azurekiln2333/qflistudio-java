import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.PriorityQueue;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static List<Integer> topK(int[] values, int k) {
        PriorityQueue<Integer> heap = new PriorityQueue<>(Collections.reverseOrder());
        for (int value : values) {
            heap.offer(value);
            if (heap.size() > k) {
                heap.poll();
            }
        }
        List<Integer> result = new ArrayList<>(heap);
        result.sort(Collections.reverseOrder());
        return result;
    }

    public static void main(String[] args) {
        int[] scores = {88, 95, 70, 99, 62, 91};
        System.out.println("top3=" + topK(scores, 3));
        System.out.println("top1=" + topK(scores, 1));
        System.out.println("topAll=" + topK(scores, scores.length));
        System.out.println("topZero=" + topK(scores, 0));
        require(new java.util.HashSet<>(topK(scores, 3)).equals(java.util.Set.of(62, 70, 88)), "exercise129 smallest three membership");
        require(topK(scores, 3).equals(List.of(88, 70, 62)), "exercise129 returned order stays descending");
        require(topK(scores, 0).isEmpty(), "exercise129 k=0 returns an empty list");
        require(topK(new int[0], 3).isEmpty(), "exercise129 empty input returns an empty list");
    }
}