import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static int memoryCalls;
    static int diskCalls;

    static Optional<String> memoryProbe() {
        memoryCalls++;
        return Optional.of("mem");
    }

    static Optional<String> diskProbe() {
        diskCalls++;
        return Optional.empty();
    }

    static String expensive(String tag) {
        System.out.println("computed " + tag);
        return tag;
    }

    public static void main(String[] args) {
        Optional<String> present = Optional.of("java");
        Optional<String> empty = Optional.empty();
        System.out.println("mapped=" + present.map(String::length).orElse(0));
        System.out.println("chained=" + empty.map(String::length).map(length -> length * 2).orElse(-1));
        System.out.println("withOrElse=" + present.orElse(expensive("fallback")));
        System.out.println("withOrElseGet=" + present.orElseGet(() -> expensive("supplier")));
        System.out.println("emptyOrElseGet=" + empty.orElseGet(() -> expensive("onlyWhenEmpty")));
        List<String> list = new ArrayList<>(List.of("a"));
        List<String> fallback = Optional.ofNullable(list).orElseGet(ArrayList::new);
        require(fallback == list, "exercise151 a present list is returned as the same instance");
        require(fallback.equals(List.of("a")), "exercise151 the returned list keeps its element");
        List<String> created = Optional.<List<String>>ofNullable(null).orElseGet(ArrayList::new);
        require(created.isEmpty(), "exercise151 a null value creates an empty list");
        created.add("x");
        require(created.equals(List.of("x")), "exercise151 the created fallback is mutable, unlike List.of()");
        String probed = memoryProbe().or(Main::diskProbe).or(() -> Optional.of("default")).orElse("none");
        require(probed.equals("mem"), "exercise151 a present value short-circuits the chain");
        require(memoryCalls == 1 && diskCalls == 0, "exercise151 a present value never calls the fallback supplier");
        String missed = Optional.<String>empty().or(Main::diskProbe).or(() -> Optional.of("default")).orElse("none");
        require(missed.equals("default"), "exercise151 an empty source falls through to the default");
        require(diskCalls == 1, "exercise151 the fallback supplier runs exactly once");
    }
}