import java.util.LinkedHashSet;
import java.util.Set;
import java.util.TreeSet;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        String[] visits = {"home", "search", "home", "detail", "search", "home"};
        Set<String> ordered = new LinkedHashSet<>();
        int repeats = 0;
        for (String page : visits) {
            if (!ordered.add(page)) {
                repeats++;
            }
        }
        java.util.List<String> firstThree = new java.util.ArrayList<>(ordered).subList(0, 3);
        System.out.println(firstThree);
        require(firstThree.equals(java.util.List.of("home", "search", "detail")), "exercise120 the first three pages keep first-appearance order");
        java.util.List<String> small = new java.util.ArrayList<>(java.util.List.of("home", "search"));
        require(small.subList(0, Math.min(3, small.size())).equals(java.util.List.of("home", "search")), "exercise120 the fewer-than-three policy caps the end at the size");
        System.out.println("ordered=" + ordered);
        System.out.println("repeats=" + repeats);
        System.out.println("size=" + ordered.size());
        System.out.println("sorted=" + new TreeSet<>(ordered));
        System.out.println("duplicateAdd=" + ordered.add("home"));
    }
}