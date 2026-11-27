public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        System.out.println("你的名字");
        System.out.print("这一行");
        System.out.println("接着上一行");
        String originalGreeting = "Hello, Java!";
        require("你的名字".length() == 4, "exercise001 name is four code units");
        require(!"你的名字".equals(originalGreeting), "exercise001 printed literal is not the original greeting");
    }
}