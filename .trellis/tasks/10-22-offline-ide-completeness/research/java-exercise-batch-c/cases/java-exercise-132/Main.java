import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<Integer> numbers = new ArrayList<>(List.of(1, 2, 3, 4, 5, 6));
        Iterator<Integer> iterator = numbers.iterator();
        while (iterator.hasNext()) {
            if (iterator.next() % 2 == 0) {
                iterator.remove();
            }
        }
        System.out.println("afterIterator=" + numbers);
        List<Integer> failing = new ArrayList<>(List.of(1, 2, 3));
        try {
            for (Integer value : failing) {
                if (value == 2) {
                    failing.remove(value);
                }
            }
        } catch (java.util.ConcurrentModificationException e) {
            System.out.println("cmeCaught=true");
        }
        System.out.println("afterFailure=" + failing);
        List<Integer> safe = new ArrayList<>(List.of(1, 2, 3));
        safe.removeIf(value -> value == 2);
        System.out.println("removeIf=" + safe);
        List<Integer> list = new ArrayList<>(List.of(1, 2, 3, 4, 5, 6));
        list.removeIf(value -> value < 3);
        require(list.equals(List.of(3, 4, 5, 6)), "exercise132 removes all values below 3");
        require(list.contains(3), "exercise132 3 is retained");
        List<Integer> emptyList = new ArrayList<>();
        emptyList.removeIf(value -> value < 3);
        require(emptyList.isEmpty(), "exercise132 empty list stays empty");
    }
}