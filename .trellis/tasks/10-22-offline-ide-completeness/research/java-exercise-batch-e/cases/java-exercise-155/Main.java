import java.util.Arrays;
import java.util.Comparator;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    record Book(String title, int pages) {}

    public static void main(String[] args) {
        Book[] books = {
            new Book("beta", 300),
            new Book("alpha", 120),
            new Book("gamma", 300),
            new Book("delta", 80)
        };
        Arrays.sort(books, Comparator.comparingInt(Book::pages).reversed().thenComparing(Book::title));
        for (Book book : books) {
            System.out.println(book.title() + " " + book.pages());
        }
        int[] numbers = {9, 4, 7, 1, 5};
        Arrays.sort(numbers);
        System.out.println("sortedNumbers=" + Arrays.toString(numbers));
        System.out.println("index5=" + Arrays.binarySearch(numbers, 5));
        System.out.println("index6=" + Arrays.binarySearch(numbers, 6));
        System.out.println("first=" + books[0].title());
        require(books[0].pages() == 300 && books[0].title().equals("beta"), "exercise155 the first book is the 300-page beta");
        require(books[1].title().equals("gamma") && books[1].pages() == 300, "exercise155 equal pages fall back to title ascending");
        require(books[2].title().equals("alpha") && books[3].title().equals("delta"), "exercise155 the remaining order is alpha then delta");
        require(books[2].pages() == 120 && books[3].pages() == 80, "exercise155 pages descend after the tie");
    }
}