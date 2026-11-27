import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.IntBuffer;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        ByteBuffer big = ByteBuffer.allocate(4).order(ByteOrder.BIG_ENDIAN);
        big.putInt(0x01020304);
        big.flip();
        System.out.print("big=");
        while (big.hasRemaining()) {
            System.out.print(String.format("%02X", big.get() & 0xFF));
        }
        System.out.println();
        ByteBuffer little = ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN);
        little.putInt(0x01020304);
        little.flip();
        System.out.print("little=");
        while (little.hasRemaining()) {
            System.out.print(String.format("%02X", little.get() & 0xFF));
        }
        System.out.println();
        ByteBuffer numbers = ByteBuffer.allocate(10).order(ByteOrder.BIG_ENDIAN);
        numbers.putInt(7).putInt(9).put((byte) 0).put((byte) 0);
        require(numbers.position() == 10, "position before flip");
        System.out.println("position=" + numbers.position());
        numbers.flip();
        require(numbers.remaining() == 10, "remaining after flip");
        System.out.println("remaining=" + numbers.remaining());
        IntBuffer view = numbers.asIntBuffer();
        require(view.limit() == 2, "view limit");
        System.out.println("viewLimit=" + view.limit());
        int first = view.get();
        int second = view.get();
        require(first == 7 && second == 9, "view values");
        System.out.println("firstTwo=" + first + "," + second);
        require(!view.hasRemaining(), "view exhausted");
        require(numbers.remaining() - view.limit() * Integer.BYTES == 2, "two tail bytes outside view");
        require(numbers.get(8) == 0 && numbers.get(9) == 0, "tail bytes");
        System.out.println("tail=" + numbers.get(8) + "," + numbers.get(9));
        System.out.println("exercise171=OK");
    }
}
