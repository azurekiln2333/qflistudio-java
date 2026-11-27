import java.util.LinkedHashMap;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        Pattern pattern = Pattern.compile("(?<key>[a-z]+)=(?<value>[a-z0-9]+)");
        String text = "port=8080 host=localhost retries=3";
        Map<String, String> values = new LinkedHashMap<>();
        Matcher matcher = pattern.matcher(text);
        while (matcher.find()) {
            values.put(matcher.group("key"), matcher.group("value"));
        }
        int port = Integer.parseInt(values.get("port"));
        require("localhost".equals(values.get("host")), "named host");
        require(port == 8080 && values.size() == 3, "numeric port/string collector");
        System.out.println("host=" + values.get("host"));
        System.out.println("port=" + port);
        System.out.println("count=" + values.size());
    }
}
