import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<Integer> values = List.of(3, 1, 2);
        List<Integer> immutable = values.stream().sorted().toList();
        System.out.println("immutable=" + immutable);
        List<Integer> collected = values.stream().sorted().collect(Collectors.toList());
        collected.add(99);
        System.out.println("collected=" + collected);
        List<Integer> copy = new ArrayList<>(immutable);
        copy.add(0, 100);
        System.out.println("copy=" + copy);
        try {
            immutable.add(4);
        } catch (UnsupportedOperationException e) {
            System.out.println("immutableRejected=true");
        }
        System.out.println("original=" + values);
        List<Integer> result = new ArrayList<>(values.stream().filter(v -> v > 1).toList());
        require(result.equals(List.of(3, 2)), "exercise150 filtered result keeps encounter order 3, 2 and is not sorted");
        result.add(7);
        require(result.equals(List.of(3, 2, 7)), "exercise150 the copy accepts an append");
        require(values.equals(List.of(3, 1, 2)), "exercise150 the original list is unchanged");
    }
}