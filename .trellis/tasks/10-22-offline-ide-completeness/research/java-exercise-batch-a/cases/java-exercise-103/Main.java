public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        String emoji = "😀";
        String mixed = "Java😀";
        System.out.println(mixed.codePointCount(0, mixed.length()));
        require(mixed.codePointCount(0, mixed.length()) == 5, "exercise103 mixed has five code points");
        require(mixed.length() == 6, "exercise103 mixed has six UTF-16 units");
        require("".codePointCount(0, 0) == 0, "exercise103 empty has zero code points");
        require("😀".codePointCount(0, "😀".length()) == 1, "exercise103 one supplementary character is one code point");
        System.out.println("emojiLength=" + emoji.length());
        System.out.println("mixedLength=" + mixed.length());
        System.out.println("codePoints=" + mixed.codePointCount(0, mixed.length()));
        System.out.println("charAt4=" + (int) mixed.charAt(4));
        System.out.println("codePointAt4=" + mixed.codePointAt(4));
        System.out.println("highSurrogate=" + Character.isHighSurrogate(mixed.charAt(4)));
        System.out.println("lowSurrogate=" + Character.isLowSurrogate(mixed.charAt(5)));
    }
}