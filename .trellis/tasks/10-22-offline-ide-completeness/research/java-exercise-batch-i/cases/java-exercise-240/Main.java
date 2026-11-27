import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    interface Greeter {
        String greet(String name);
    }

    public static void main(String[] args) {
        List<String> log = new ArrayList<>();
        InvocationHandler handler = (Object proxy, Method method, Object[] methodArgs) -> {
            log.add(method.getName());
            String name = (String) methodArgs[0];
            return "hello " + name;
        };
        Greeter greeter = (Greeter) Proxy.newProxyInstance(
                Greeter.class.getClassLoader(),
                new Class<?>[] {Greeter.class},
                handler);
        System.out.println("result=" + greeter.greet("ada"));
        System.out.println("second=" + greeter.greet("lin"));
        System.out.println("calls=" + log);
        System.out.println("isProxy=" + Proxy.isProxyClass(greeter.getClass()));
        List<String> exerciseLog240 = new ArrayList<>();
        InvocationHandler emptyHandler240 = (Object proxy, Method method, Object[] methodArgs) -> {
            exerciseLog240.add(method.getName());
            String name240 = (String) methodArgs[0];
            if (name240.isEmpty()) {
                return "hello unknown";
            }
            return "hello " + name240;
        };
        Greeter emptyGreeter240 = (Greeter) Proxy.newProxyInstance(
                Greeter.class.getClassLoader(),
                new Class<?>[] {Greeter.class},
                emptyHandler240);
        require(emptyGreeter240.greet("").equals("hello unknown"), "exercise240 empty name is unknown");
        require(emptyGreeter240.greet("ann").equals("hello ann"), "exercise240 normal name retained");
        require(exerciseLog240.equals(List.of("greet", "greet")), "exercise240 two greet calls logged");
        System.out.println("empty=" + emptyGreeter240.greet(""));
        System.out.println("exercise240=OK");
    }
}
