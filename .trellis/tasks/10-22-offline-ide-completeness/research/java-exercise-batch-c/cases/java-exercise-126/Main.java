import java.util.EnumMap;
import java.util.Map;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    enum Level {
        LOW, MEDIUM, HIGH
    }

    public static void main(String[] args) {
        Level[] samples = {Level.HIGH, Level.LOW, Level.HIGH, Level.MEDIUM, Level.HIGH};
        Map<Level, Integer> counts = new EnumMap<>(Level.class);
        for (Level level : samples) {
            counts.merge(level, 1, Integer::sum);
        }
        Map<Level, Integer> heavy = new EnumMap<>(Level.class);
        counts.forEach((k, v) -> { if (v > 1) { heavy.put(k, v); } });
        require(heavy.equals(Map.of(Level.HIGH, 3)), "exercise126 only HIGH has a count above 1");
        require(!heavy.containsKey(Level.LOW) && !heavy.containsKey(Level.MEDIUM), "exercise126 count 1 entries are excluded");
        Map<Level, Integer> allOne = new EnumMap<>(Level.class);
        allOne.put(Level.LOW, 1);
        Map<Level, Integer> emptyHeavy = new EnumMap<>(Level.class);
        allOne.forEach((k, v) -> { if (v > 1) { emptyHeavy.put(k, v); } });
        require(emptyHeavy.isEmpty(), "exercise126 no entry above 1 yields an empty map");
        System.out.println(counts);
        System.out.println("high=" + counts.get(Level.HIGH));
        System.out.println("low=" + counts.getOrDefault(Level.LOW, 0));
        System.out.println("keys=" + counts.keySet());
        System.out.println("hasMedium=" + counts.containsKey(Level.MEDIUM));
    }
}