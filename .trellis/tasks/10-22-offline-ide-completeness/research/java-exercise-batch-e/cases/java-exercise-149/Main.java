import java.util.List;
import java.util.stream.Collectors;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    record Product(String name, int price) {}

    public static void main(String[] args) {
        List<Product> products = List.of(
            new Product("pen", 3),
            new Product("book", 12),
            new Product("bag", 25));
        System.out.println(products.stream().map(Product::name).collect(Collectors.joining()));
        System.out.println(products.stream().map(Product::name).collect(Collectors.joining(", ")));
        System.out.println(products.stream().map(Product::name).collect(Collectors.joining(", ", "[", "]")));
        System.out.println(products.stream().collect(Collectors.mapping(Product::name, Collectors.joining("+"))));
        String csv = products.stream()
            .map(product -> product.name() + ":" + product.price())
            .collect(Collectors.joining(";", "{", "}"));
        System.out.println("csv=" + csv);
        String trimmed = products.stream()
            .map(Product::name)
            .collect(Collectors.collectingAndThen(Collectors.joining(","), text -> text.substring(0, text.indexOf(","))));
        System.out.println("trimmed=" + trimmed);
        String priceCsv = products.stream().map(product -> String.valueOf(product.price())).collect(Collectors.joining(","));
        System.out.println("priceCsv=" + priceCsv);
        require(priceCsv.equals("3,12,25"), "exercise149 exactly 3,12,25 with commas and no spaces");
        require(!priceCsv.startsWith(",") && !priceCsv.endsWith(","), "exercise149 no edge commas");
        require(priceCsv.split(",").length == 3, "exercise149 exactly three prices");
        String emptyCsv = List.<Product>of().stream().map(product -> String.valueOf(product.price())).collect(Collectors.joining(","));
        require(emptyCsv.isEmpty(), "exercise149 an empty stream joins to an empty string");
    }
}