import java.util.ArrayList;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        List<String> all = new ArrayList<>(List.of("a", "b", "c", "d", "e"));
        List<String> middle = all.subList(1, 4);
        System.out.println("view=" + middle);
        List<String> part = new ArrayList<>(all.subList(1, 3));
        require(part.equals(List.of("b", "c")), "exercise121 the copied slice holds b,c before mutation");
        middle.set(0, "B");
        System.out.println("afterSet=" + all);
        middle.remove("d");
        System.out.println("afterRemove=" + all);
        List<String> copy = new ArrayList<>(all.subList(0, 2));
        all.add("f");
        System.out.println("copy=" + copy);
        System.out.println("copySize=" + copy.size());
        require(part.equals(List.of("b", "c")), "exercise121 the copy is independent of later source mutations");
        part.add("z");
        require(all.indexOf("z") < 0, "exercise121 mutating the copy does not change the source list");
    }
}