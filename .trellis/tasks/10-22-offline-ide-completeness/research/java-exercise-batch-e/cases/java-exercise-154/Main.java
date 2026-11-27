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

    static final List<String> CACHE = List.of("cached");
    static final List<String> DISK = List.of();

    static Optional<String> fromCache() {
        System.out.println("try cache");
        return CACHE.stream().findFirst();
    }

    static Optional<String> fromDisk() {
        System.out.println("try disk");
        return DISK.stream().findFirst();
    }

    static Optional<String> fromNetwork() {
        System.out.println("try network");
        return Optional.of("generated");
    }

    public static void main(String[] args) {
        String value = fromCache()
            .or(Main::fromDisk)
            .or(Main::fromNetwork)
            .orElseThrow(() -> new IllegalStateException("no source"));
        System.out.println("value=" + value);
        Optional<String> first = Optional.of("hit")
            .or(Main::fromNetwork);
        System.out.println("lazyHit=" + first.get());
        try {
            Optional.empty().or(Main::fromDisk).orElseThrow(() -> new IllegalStateException("all empty"));
        } catch (IllegalStateException e) {
            System.out.println("error=" + e.getMessage());
        }
        String chained = fromCache().or(Main::fromDisk).or(() -> Optional.of("default")).orElse("none");
        require(chained.equals("cached"), "exercise154 a memory hit wins the chain");
        String probed = memoryProbe().or(Main::diskProbe).or(() -> Optional.of("default")).orElse("none");
        require(probed.equals("mem"), "exercise154 a present memory value is kept");
        require(memoryCalls == 1 && diskCalls == 0, "exercise154 a memory hit never consults disk");
        String missed = Optional.<String>empty().or(Main::diskProbe).or(() -> Optional.of("default")).orElse("none");
        require(missed.equals("default"), "exercise154 an empty disk falls through to the default");
        require(diskCalls == 1, "exercise154 disk is consulted exactly once");
        String none = Optional.<String>empty().or(() -> Optional.<String>empty()).orElse("none");
        require(none.equals("none"), "exercise154 orElse supplies the last resort when every source is empty");
    }
}