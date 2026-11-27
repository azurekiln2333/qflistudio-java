import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static String capture(Runnable action) {
        java.io.PrintStream real = System.out;
        java.io.ByteArrayOutputStream buffer = new java.io.ByteArrayOutputStream();
        System.setOut(new java.io.PrintStream(buffer, true, java.nio.charset.StandardCharsets.UTF_8));
        try {
            action.run();
        } finally {
            System.setOut(real);
        }
        return buffer.toString(java.nio.charset.StandardCharsets.UTF_8);
    }

    public static void main(String[] args) {
        String text = "a中😀";
        String printed = capture(() -> text.codePoints().filter(cp -> cp > 0xFFFF).forEach(cp -> System.out.print(new String(Character.toChars(cp)))));
        System.out.println(printed);
        require(printed.equals("😀"), "exercise104 printed output is the supplementary emoji character");
        int decimalCodepoint = text.codePoints().filter(cp -> cp > 0xFFFF).findFirst().orElse(-1);
        require(decimalCodepoint == 128512, "exercise104 decimalCodepoint=128512 is a separate decimal check, not the printed answer");
        List<String> hex = text.codePoints()
            .mapToObj(cp -> "U+" + Integer.toHexString(cp).toUpperCase())
            .collect(Collectors.toList());
        System.out.println(hex);
        List<String> units = new ArrayList<>();
        text.codePoints().forEach(cp -> units.add(new String(Character.toChars(cp))));
        StringBuilder reversed = new StringBuilder();
        for (int i = units.size() - 1; i >= 0; i--) {
            reversed.append(units.get(i));
        }
        System.out.println("reversed=" + reversed);
        String broken = text.substring(0, 3);
        System.out.println("brokenLength=" + broken.length());
        System.out.println("brokenCodePoints=" + broken.codePointCount(0, broken.length()));
        System.out.println("danglingHigh=" + Character.isHighSurrogate(broken.charAt(2)));
    }
}