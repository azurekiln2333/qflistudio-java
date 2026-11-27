import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.TreeSet;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static Map<String, TreeSet<Integer>> buildIndex(List<String> documents) {
        Map<String, TreeSet<Integer>> index = new TreeMap<>();
        for (int id = 0; id < documents.size(); id++) {
            String[] words = documents.get(id).toLowerCase().split(" ");
            for (String word : words) {
                index.computeIfAbsent(word, key -> new TreeSet<>()).add(id);
            }
        }
        return index;
    }

    static List<String> search(Map<String, TreeSet<Integer>> index, List<String> documents, String... words) {
        TreeSet<Integer> result = null;
        for (String word : words) {
            TreeSet<Integer> hits = index.getOrDefault(word, new TreeSet<>());
            if (result == null) {
                result = new TreeSet<>(hits);
            } else {
                result.retainAll(hits);
            }
        }
        return result == null ? List.of() : result.stream().map(documents::get).collect(java.util.stream.Collectors.toList());
    }

    public static void main(String[] args) {
        List<String> documents = List.of(
            "java collections map",
            "java streams map filter",
            "kotlin collections");
        Map<String, TreeSet<Integer>> index = buildIndex(documents);
        System.out.println("words=" + index.keySet());
        System.out.println("java=" + index.get("java"));
        System.out.println("map=" + index.get("map"));
        System.out.println("javaAndMap=" + search(index, documents, "java", "map"));
        System.out.println("collectionsAndJava=" + search(index, documents, "collections", "java"));
        System.out.println("missing=" + search(index, documents, "java", "python"));
        System.out.println("docCount=" + documents.size());
        require(search(index, documents, "java", "map").equals(List.of("java collections map", "java streams map filter")), "exercise160 the two matching documents come back in id order");
        require(search(index, documents, "collections", "java").equals(List.of("java collections map")), "exercise160 the multiword intersection narrows to one document");
        require(search(index, documents, "java", "python").isEmpty(), "exercise160 a missing word yields no document");
        require(search(index, documents).isEmpty(), "exercise160 a query with no words yields no document");
        require(search(index, documents, "Java").isEmpty(), "exercise160 the index is lowercase only");
    }
}