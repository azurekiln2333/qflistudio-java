import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final class LengthName implements Comparable<LengthName> {
        private final String value;

        LengthName(String value) {
            this.value = value;
        }

        @Override
        public int compareTo(LengthName other) {
            return Integer.compare(value.length(), other.value.length());
        }

        @Override
        public String toString() {
            return value;
        }
    }
    static <T extends Comparable<T>> T maxOf(List<T> values) {
        T best = values.get(0);
        for (T value : values) {
            if (value.compareTo(best) > 0) {
                best = value;
            }
        }
        return best;
    }

    static final class Weight implements Comparable<Weight> {
        private final int grams;

        Weight(int grams) {
            this.grams = grams;
        }

        @Override
        public int compareTo(Weight other) {
            return Integer.compare(grams, other.grams);
        }

        @Override
        public String toString() {
            return grams + "g";
        }
    }

    public static void main(String[] args) {
        System.out.println("maxInt=" + maxOf(List.of(3, 8, 1)));
        System.out.println("maxWeight=" + maxOf(List.of(new Weight(120), new Weight(400))));
        System.out.println("comparable=" + (new Weight(5) instanceof Comparable));
        require(maxOf(List.of(new LengthName("a"), new LengthName("bbb"))).toString().equals("bbb"), "exercise232 longest wins");
        require(maxOf(List.of(new LengthName("aa"), new LengthName("bb"))).toString().equals("aa"), "exercise232 tie keeps first");
        System.out.println("maxLength=" + maxOf(List.of(new LengthName("a"), new LengthName("bbb"), new LengthName("cc"))));
        boolean emptyThrew232 = false;
        try {
            maxOf(java.util.List.<LengthName>of());
        } catch (RuntimeException expected232) {
            emptyThrew232 = true;
        }
        require(emptyThrew232, "exercise232 empty list has no maximum");
        System.out.println("emptyThrows=" + emptyThrew232);
        System.out.println("exercise232=OK");
    }
}
