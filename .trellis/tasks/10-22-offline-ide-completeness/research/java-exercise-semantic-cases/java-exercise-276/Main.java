import java.util.LinkedHashMap;
import java.util.Map;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final class LruCache<K, V> extends LinkedHashMap<K, V> {
        private final int capacity;

        LruCache(int capacity) {
            super(16, 0.75f, true);
            this.capacity = capacity;
        }

        @Override
        protected boolean removeEldestEntry(Map.Entry<K, V> eldest) {
            return size() > capacity;
        }
    }

    public static void main(String[] args) {
        LruCache<String, Integer> cache = new LruCache<>(3);
        cache.put("a", 1);
        cache.put("b", 2);
        cache.get("a");
        cache.put("c", 3);
        require(cache.keySet().toString().equals("[b, a, c]"), "pre-eviction order");
        require(cache.containsKey("b"), "b exists at original print");
        System.out.println("containsA=" + cache.containsKey("a"));
        System.out.println("containsB=" + cache.containsKey("b"));
        System.out.println("order=" + cache.keySet());
        System.out.println("accessA=" + cache.get("a"));
        require(cache.keySet().toString().equals("[b, c, a]"), "second get a order");
        cache.put("d", 4);
        require(!cache.containsKey("b"), "b evicted only after d");
        require(cache.keySet().toString().equals("[c, a, d]"), "post-eviction order");
        System.out.println("afterEvict=" + cache.keySet());
    }
}
