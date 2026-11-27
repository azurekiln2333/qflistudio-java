import java.util.LinkedHashMap;
import java.util.Map;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final class LruCache extends LinkedHashMap<String, Integer> {
        private static final long serialVersionUID = 1L;
        private final int capacity;

        LruCache(int capacity) {
            super(capacity, 0.75f, true);
            this.capacity = capacity;
        }

        @Override
        protected boolean removeEldestEntry(Map.Entry<String, Integer> eldest) {
            return size() > capacity;
        }
    }

    public static void main(String[] args) {
        LruCache cache = new LruCache(2);
        cache.put("a", 1);
        cache.put("b", 2);
        cache.put("c", 3);
        System.out.println("filled=" + cache);
        System.out.println("hit=" + cache.get("a"));
        System.out.println("afterHit=" + cache);
        cache.put("d", 4);
        System.out.println("afterPut=" + cache);
        System.out.println("evictedB=" + (cache.get("b") == null));
        System.out.println("size=" + cache.size());
        require(cache.size() <= 2, "exercise127 capacity bound holds");
        require(cache.keySet().equals(java.util.Set.of("c", "d")), "exercise127 keys are c and d after the fourth put");
        require(cache.get("a") == null, "exercise127 a was evicted on the third put");
        require(cache.get("b") == null, "exercise127 b was evicted on the fourth put");
    }
}