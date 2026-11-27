import java.nio.BufferOverflowException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        ByteBuffer numbers = ByteBuffer.allocate(10).order(ByteOrder.BIG_ENDIAN);
        numbers.putInt(7).putInt(9);
        int before = numbers.position();
        boolean thrown = false;
        try {
            numbers.putInt(11);
        } catch (BufferOverflowException expected) {
            thrown = true;
        }
        require(thrown, "third putInt must overflow before flip");
        require(before == 8, "two ints fill eight bytes");
        require(numbers.position() == 8, "failed write does not advance position");
        require(numbers.limit() == 10, "limit stays at capacity");
        System.out.println("overflow=BufferOverflowException");
        System.out.println("positionAtThrow=" + numbers.position());
        System.out.println("exercise171negative=OK");
    }
}
