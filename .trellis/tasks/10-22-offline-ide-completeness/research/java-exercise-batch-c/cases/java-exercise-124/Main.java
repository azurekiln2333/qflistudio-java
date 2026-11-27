import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<Integer> numbers = new ArrayList<>(List.of(5, 3, 9, 1, 7));
        Collections.sort(numbers, java.util.Comparator.reverseOrder());
        require(numbers.equals(List.of(9, 7, 5, 3, 1)), "exercise124 descending order");
        List<Integer> duplicateTie = new ArrayList<>(List.of(2, 4, 2));
        Collections.sort(duplicateTie, java.util.Comparator.reverseOrder());
        require(duplicateTie.equals(List.of(4, 2, 2)), "exercise124 descending sort keeps duplicates");
        require(numbers instanceof ArrayList, "exercise124 keeps the original list type");
        System.out.println("sorted=" + numbers);
        List<Integer> ascending = new ArrayList<>(numbers);
        Collections.sort(ascending);
        System.out.println("ascending=" + ascending);
        System.out.println("indexOf7=" + Collections.binarySearch(ascending, 7));
        System.out.println("missing4=" + Collections.binarySearch(ascending, 4));
        require(ascending.equals(List.of(1, 3, 5, 7, 9)), "exercise124 the binary-search copy is explicitly ascending");
        require(Collections.binarySearch(ascending, 7) == 3, "exercise124 binarySearch finds 7 at index 3");
        require(Collections.binarySearch(ascending, 4) < 0, "exercise124 binarySearch reports 4 as absent");
        require(numbers.equals(List.of(9, 7, 5, 3, 1)), "exercise124 the descending list is unchanged by the ascending copy");
        Collections.swap(numbers, 0, 4);
        System.out.println("swapped=" + numbers);
        Collections.reverse(numbers);
        System.out.println("reversed=" + numbers);
        System.out.println("max=" + Collections.max(numbers));
        System.out.println("min=" + Collections.min(numbers));
    }
}