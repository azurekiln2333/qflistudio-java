import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.nio.charset.StandardCharsets;
import java.io.IOException;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) throws IOException {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (DataOutputStream out = new DataOutputStream(bytes)) {
            out.writeByte(1);
            out.writeShort(300);
            out.writeInt(70_000);
            out.writeLong(9_000_000_000L);
            byte[] nameBytes = "日志".getBytes(StandardCharsets.UTF_8);
            out.writeInt(nameBytes.length);
            out.write(nameBytes);
            out.writeBoolean(true);
        }
        byte[] payload = bytes.toByteArray();
        System.out.println("size=" + payload.length);
        try (DataInputStream in = new DataInputStream(new ByteArrayInputStream(payload))) {
            System.out.println("flag=" + in.readByte());
            System.out.println("code=" + in.readShort());
            System.out.println("count=" + in.readInt());
            System.out.println("stamp=" + in.readLong());
            int length = in.readInt(); byte[] raw = new byte[length]; in.readFully(raw); String name = new String(raw, StandardCharsets.UTF_8);
            System.out.println("label=" + name);
            System.out.println("ok=" + in.readBoolean());
            System.out.println("left=" + in.available());
        }
        String big = "a".repeat(70_000);
        ByteArrayOutputStream bigBytes = new ByteArrayOutputStream();
        try (DataOutputStream bigOut = new DataOutputStream(bigBytes)) {
            byte[] bigRaw = big.getBytes(StandardCharsets.UTF_8);
            bigOut.writeInt(bigRaw.length);
            bigOut.write(bigRaw);
        }
        try (DataInputStream bigIn = new DataInputStream(new ByteArrayInputStream(bigBytes.toByteArray()))) {
            int bigLength = bigIn.readInt();
            byte[] bigBack = new byte[bigLength];
            bigIn.readFully(bigBack);
            require(bigLength == 70_000, "exercise173 the length prefix carries more than 65535");
            require(new String(bigBack, StandardCharsets.UTF_8).equals(big), "exercise173 the large payload round-trips");
        }
        try {
            int negativeLength = -1;
            byte[] none = new byte[negativeLength];
            require(none.length == 0, "exercise173 a negative length must not allocate");
        } catch (NegativeArraySizeException expected) {
            System.out.println("negativeRejected=true");
        }
        try {
            byte[] shortPayload = {0, 0, 0, 5, 'a'};
            DataInputStream shortIn = new DataInputStream(new ByteArrayInputStream(shortPayload));
            int shortLength = shortIn.readInt();
            byte[] shortRaw = new byte[shortLength];
            shortIn.readFully(shortRaw);
            require(false, "exercise173 a truncated payload must fail");
        } catch (java.io.EOFException expected) {
            System.out.println("truncatedRejected=true");
        }
    }
}