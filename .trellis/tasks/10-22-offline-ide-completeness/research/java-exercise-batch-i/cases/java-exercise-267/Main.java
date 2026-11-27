import java.util.Iterator;
import java.util.NoSuchElementException;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    static final class Range implements Iterable<Integer> {
        private final int start;
        private final int end;

        Range(int start, int end) {
            this.start = start;
            this.end = end;
        }

        Iterable<Integer> descending() {
            return () -> new Iterator<Integer>() {
                private long cursor = (long) end - 1L;
                private boolean done = false;

                @Override
                public boolean hasNext() {
                    return !done && cursor >= start;
                }

                @Override
                public Integer next() {
                    if (!hasNext()) {
                        throw new NoSuchElementException();
                    }
                    int value = (int) cursor;
                    if (cursor == start) {
                        done = true;
                    } else {
                        cursor--;
                    }
                    return value;
                }
            };
        }

        @Override
        public Iterator<Integer> iterator() {
            return new Iterator<Integer>() {
                private int current = start;

                @Override
                public boolean hasNext() {
                    return current < end;
                }

                @Override
                public Integer next() {
                    if (!hasNext()) {
                        throw new NoSuchElementException();
                    }
                    return current++;
                }
            };
        }
    }

    public static void main(String[] args) {
        Range range = new Range(2, 5);
        StringBuilder builder = new StringBuilder();
        for (int value : range) {
            builder.append(value).append(";");
        }
        int sum = 0;
        for (int value : range) {
            sum += value;
        }
        System.out.println("values=" + builder);
        System.out.println("sum=" + sum);
        Iterator<Integer> iterator = range.iterator();
        while (iterator.hasNext()) {
            System.out.println("next=" + iterator.next());
        }
        try {
            new Range(5, 5).iterator().next();
        } catch (NoSuchElementException error) {
            System.out.println("exhausted=true");
        }
        StringBuilder descending267 = new StringBuilder();
        for (int value : range.descending()) {
            descending267.append(value);
        }
        require(descending267.toString().equals("432"), "exercise267 descending yields 4 3 2");
        StringBuilder second267 = new StringBuilder();
        for (int value : range.descending()) {
            second267.append(value);
        }
        require(second267.toString().equals("432"), "exercise267 second iteration independent");
        require(!new Range(5, 5).descending().iterator().hasNext(), "exercise267 empty descending exhausted");
        StringBuilder min267 = new StringBuilder();
        int minCount267 = 0;
        for (int value : new Range(Integer.MIN_VALUE, Integer.MIN_VALUE + 1).descending()) {
            min267.append(value);
            minCount267++;
        }
        require(minCount267 == 1 && min267.toString().equals("-2147483648"), "exercise267 MIN singleton yields one value");
        require(!new Range(Integer.MIN_VALUE, Integer.MIN_VALUE).descending().iterator().hasNext(), "exercise267 MIN empty range is empty");
        StringBuilder single267 = new StringBuilder();
        for (int value : new Range(7, 8).descending()) {
            single267.append(value);
        }
        require(single267.toString().equals("7"), "exercise267 singleton yields 7");
        Iterator<Integer> exhausted267 = new Range(5, 5).descending().iterator();
        require(!exhausted267.hasNext(), "exercise267 empty range has no element");
        boolean exhaustedThrew267 = false;
        try {
            exhausted267.next();
        } catch (NoSuchElementException expected267) {
            exhaustedThrew267 = true;
        }
        require(exhaustedThrew267, "exercise267 exhausted next throws");
        System.out.println("descending=" + descending267);
        System.out.println("exercise267=OK");
    }
}
