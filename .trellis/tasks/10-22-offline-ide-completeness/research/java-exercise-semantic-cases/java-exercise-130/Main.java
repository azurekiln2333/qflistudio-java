import java.util.ArrayDeque;
import java.util.Deque;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static String check(String text) {
        Deque<Character> stack = new ArrayDeque<>();
        for (int i = 0; i < text.length(); i++) {
            char c = text.charAt(i);
            if (c == '(' || c == '[' || c == '{') {
                stack.push(c);
            } else if (c == ')' || c == ']' || c == '}') {
                if (stack.isEmpty()) {
                    return "unexpected at " + i;
                }
                char open = stack.pop();
                if ((c == ')' && open != '(') || (c == ']' && open != '[')
                        || (c == '}' && open != '{')) {
                    return "mismatch at " + i;
                }
            }
        }
        return stack.isEmpty() ? "ok" : "unclosed " + stack.size();
    }

    public static void main(String[] args) throws Exception {
        require(check("{}").equals("ok"), "curly pair");
        require(check("{[()]}").equals("ok"), "nested three bracket types");
        require(check("{]").equals("mismatch at 1"), "curly mismatch");
        require(check("(}").equals("mismatch at 1"), "closing curly mismatch");
        require(check("}").equals("unexpected at 0"), "unexpected curly");
        require(check("{").equals("unclosed 1"), "unclosed curly");
        require(check("(a[b]c)").equals("ok"), "old round/square behavior");
        System.out.println("exercise130=OK");
    }
}
