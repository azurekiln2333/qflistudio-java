public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        String padded = "  hi  ";
        String input = null;
        boolean empty = input == null || input.strip().isEmpty();
        require(empty, "exercise108 null short-circuits to empty");
        input = "";
        require(input == null || input.strip().isEmpty(), "exercise108 empty string is empty");
        input = "   ";
        require(input.strip().isEmpty(), "exercise108 ASCII spaces are blank");
        input = "\u2003\u3000";
        require(input.strip().isEmpty(), "exercise108 Unicode spaces are blank after strip");
        input = "x";
        require(!(input == null || input.strip().isEmpty()), "exercise108 nonblank input is not empty");
        System.out.println("[" + padded.strip() + "]");
        System.out.println("[" + padded.stripTrailing() + "]");
        System.out.println("blank=" + "   ".isBlank());
        System.out.println("emptyBlank=" + "".isBlank());
        System.out.println("repeat=" + "ab".repeat(3));
        String twoLines = "a" + (char) 10 + "b";
        System.out.println("lines=" + twoLines.lines().count());
        System.out.println("emptyLines=" + "".lines().count());
    }
}