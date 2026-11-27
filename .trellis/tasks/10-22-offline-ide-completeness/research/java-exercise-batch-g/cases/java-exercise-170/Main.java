import java.nio.ByteBuffer;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        ByteBuffer buffer = ByteBuffer.allocate(16);
        System.out.println("capacity=" + buffer.capacity());
        buffer.put((byte) 'A').put((byte) 'B').put((byte) 'C');
        System.out.println("afterPut=" + buffer.position() + "/" + buffer.limit());
        buffer.flip();
        System.out.println("afterFlip=" + buffer.position() + "/" + buffer.limit());
        System.out.println("first=" + (char) buffer.get());
        System.out.println("remaining=" + buffer.remaining());
        buffer.compact();
        System.out.println("afterCompact=" + buffer.position() + "/" + buffer.limit());
        buffer.clear();
        System.out.println("afterClear=" + buffer.position() + "/" + buffer.limit());
        System.out.println("hasRemaining=" + buffer.hasRemaining());
        ByteBuffer observed = ByteBuffer.allocate(3);
        observed.put((byte) 'A').put((byte) 'B').put((byte) 'C');
        observed.flip();
        System.out.println((char) observed.get() + " remaining=" + observed.remaining()); System.out.println((char) observed.get() + " remaining=" + observed.remaining()); System.out.println((char) observed.get() + " remaining=" + observed.remaining());
        require(observed.remaining() == 0, "exercise170 remaining reaches 0 after the third get");
        require(!observed.hasRemaining(), "exercise170 hasRemaining is false when the buffer is empty");
        try {
            observed.get();
            throw new AssertionError("exercise170 an extra get after empty must throw");
        } catch (java.nio.BufferUnderflowException expected) {
            System.out.println("underflow=true");
        }
    }
}