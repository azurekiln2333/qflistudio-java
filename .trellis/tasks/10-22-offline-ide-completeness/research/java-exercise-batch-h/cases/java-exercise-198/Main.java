import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InvalidClassException;
import java.io.ObjectInputFilter;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.io.Serializable;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static class Safe implements Serializable {
        private static final long serialVersionUID = 1L;
        private final String label = "safe";
    }

    static class Forbidden implements Serializable {
        private static final long serialVersionUID = 1L;
        private final String label = "forbidden";
    }

    static class Bulk implements Serializable {
        private static final long serialVersionUID = 1L;
        private final byte[] payload = new byte[4096];
    }

    public static void main(String[] args) throws IOException, ClassNotFoundException {
        ObjectInputFilter filter = ObjectInputFilter.Config.createFilter(
                "Main$Safe;!*");
        byte[] safe = write(new Safe());
        byte[] forbidden = write(new Forbidden());
        System.out.println("safeAccepted=" + (read(safe, filter) instanceof Safe));
        try {
            read(forbidden, filter);
            System.out.println("forbidden=accepted");
        } catch (InvalidClassException error) {
            System.out.println("forbidden=rejected");
        }
        try {
            read(forbidden, null);
            System.out.println("withoutFilter=accepted");
        } catch (InvalidClassException error) {
            System.out.println("withoutFilter=rejected");
        }
        ObjectInputFilter tiny = ObjectInputFilter.Config.createFilter(
                "Main$*;maxbytes=8");
        try {
            read(safe, tiny);
            System.out.println("maxbytesLimited=accepted");
        } catch (InvalidClassException error) {
            System.out.println("maxbytesLimited=rejected");
        }
        ObjectInputFilter roomy = ObjectInputFilter.Config.createFilter("Main$*;maxbytes=1000000");
        ObjectInputFilter capped = ObjectInputFilter.Config.createFilter("Main$*;maxbytes=64");
        byte[] bulk = write(new Bulk());
        boolean roomySmall = read(write(new Safe()), roomy) instanceof Safe;
        boolean roomyOversize = read(bulk, roomy) instanceof Bulk;
        require(roomySmall, "exercise198 the known small object passes the roomy cap");
        require(roomyOversize, "exercise198 the oversize object passes the roomy cap");
        boolean oversizeRejected = false;
        try {
            read(bulk, capped);
        } catch (InvalidClassException error) {
            oversizeRejected = true;
        }
        require(oversizeRejected, "exercise198 the 64 byte cap rejects the oversize object");
        System.out.println("roomySmall=" + roomySmall);
        System.out.println("roomyOversize=" + roomyOversize);
        System.out.println("cappedRejected=" + oversizeRejected);
    }

    static byte[] write(Object value) throws IOException {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        try (ObjectOutputStream out = new ObjectOutputStream(buffer)) {
            out.writeObject(value);
        }
        return buffer.toByteArray();
    }

    static Object read(byte[] data, ObjectInputFilter filter)
            throws IOException, ClassNotFoundException {
        try (ObjectInputStream in = new ObjectInputStream(new ByteArrayInputStream(data))) {
            if (filter != null) {
                in.setObjectInputFilter(filter);
            }
            return in.readObject();
        }
    }
}