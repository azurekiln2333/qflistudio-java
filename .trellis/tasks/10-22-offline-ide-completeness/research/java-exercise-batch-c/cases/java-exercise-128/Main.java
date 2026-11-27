import java.util.Map;
import java.util.TreeMap;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        TreeMap<Integer, String> events = new TreeMap<>();
        events.put(10, "login");
        events.put(25, "view");
        events.put(40, "edit");
        events.put(55, "logout");
        System.out.println(events.subMap(20, true, 50, true).size());
        require(events.subMap(20, true, 50, true).size() == 2, "exercise128 range holds 25 and 40");
        require(!events.subMap(20, true, 50, true).containsKey(10), "exercise128 10 is outside the range");
        require(!events.subMap(20, true, 50, true).containsKey(55), "exercise128 55 is outside the range");
        TreeMap<Integer, String> boundary = new TreeMap<>();
        boundary.put(10, "below");
        boundary.put(20, "lowEdge");
        boundary.put(35, "middle");
        boundary.put(50, "highEdge");
        boundary.put(60, "above");
        require(boundary.subMap(20, true, 50, true).size() == 3, "exercise128 inclusive 20 and 50");
        require(boundary.subMap(20, false, 50, false).size() == 1, "exercise128 exclusive edges drop 20 and 50");
        System.out.println("all=" + events);
        System.out.println("upto40=" + events.headMap(40, true));
        System.out.println("from40=" + events.tailMap(40, false));
        System.out.println("window=" + events.subMap(20, true, 50, true));
        System.out.println("floor30=" + events.floorEntry(30).getValue());
        System.out.println("ceiling30=" + events.ceilingEntry(30).getValue());
        System.out.println("first=" + events.firstEntry());
        Map<Integer, String> window = events.subMap(20, true, 50, true);
        System.out.println("windowSize=" + window.size());
    }
}