import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.io.Serializable;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    record User(String name, int level, String email) implements Serializable {
    }

    record Score(int value) implements Serializable {
        Score {
            if (value < 0 || value > 100) {
                throw new IllegalArgumentException("out of range: " + value);
            }
        }
    }

    public static void main(String[] args) throws IOException, ClassNotFoundException {
        User user = new User("lichengyu", 7, "lichengyu@example.com");
        byte[] bytes = write(user);
        User restored = (User) read(bytes);
        System.out.println("restored=" + restored);
        System.out.println("equals=" + restored.equals(user));
        System.out.println("isRecord=" + restored.getClass().isRecord());
        System.out.println("components=" + restored.getClass().getRecordComponents().length);
        System.out.println("scoreRoundTrip=" + read(write(new Score(50))));
        try {
            new Score(200);
            System.out.println("rangeCheck=missing");
        } catch (IllegalArgumentException error) {
            System.out.println("rangeCheck=IllegalArgumentException");
        }
        require(restored.getClass().getRecordComponents().length == 3, "exercise199 the record has three components");
        require("lichengyu@example.com".equals(restored.email()), "exercise199 the email component round trips through serialization");
        require(restored.name().equals("lichengyu"), "exercise199 the name component is retained");
        require(restored.level() == 7, "exercise199 the level component is retained");
        System.out.println("emailRoundTrip=" + "lichengyu@example.com".equals(restored.email()));
    }

    static byte[] write(Object value) throws IOException {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        try (ObjectOutputStream out = new ObjectOutputStream(buffer)) {
            out.writeObject(value);
        }
        return buffer.toByteArray();
    }

    static Object read(byte[] data) throws IOException, ClassNotFoundException {
        try (ObjectInputStream in = new ObjectInputStream(new ByteArrayInputStream(data))) {
            return in.readObject();
        }
    }
}