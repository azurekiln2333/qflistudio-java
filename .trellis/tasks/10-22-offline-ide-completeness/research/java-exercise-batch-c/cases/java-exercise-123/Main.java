import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<String> fixed = Arrays.asList("a", "b", "c");
        int[] arr = {3, -1, 7, 0};
        List<Integer> list = Arrays.stream(arr).boxed().collect(java.util.stream.Collectors.toList());
        require(list.equals(List.of(3, -1, 7, 0)), "exercise123 boxed list keeps values including negatives");
        list.add(42);
        require(list.size() == 5, "exercise123 boxed list can grow");
        arr[0] = 99;
        require(list.get(0) == 3, "exercise123 boxed list is independent of the source array");
        fixed.set(0, "A");
        System.out.println("fixed=" + fixed);
        List<String> immutable = List.of("x", "y");
        System.out.println("immutable=" + immutable);
        List<String> mutable = new ArrayList<>(fixed);
        mutable.add("d");
        System.out.println("mutable=" + mutable);
        boolean rejected = false;
        try {
            immutable.add("z");
        } catch (UnsupportedOperationException e) {
            rejected = true;
            System.out.println("immutableAddRejected=" + rejected);
        }
        require(rejected, "exercise123 the immutable list rejects add with UnsupportedOperationException");
        require(immutable.equals(List.of("x", "y")), "exercise123 the immutable list is unchanged after the rejection");
        try {
            fixed.add("d");
        } catch (UnsupportedOperationException e) {
            System.out.println("fixedAddRejected=true");
        }
    }
}