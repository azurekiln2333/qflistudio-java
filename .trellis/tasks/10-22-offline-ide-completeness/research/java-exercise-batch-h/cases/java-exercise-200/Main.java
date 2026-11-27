import java.io.ObjectStreamClass;
import java.io.ObjectStreamField;
import java.io.Serializable;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static class WithUid implements Serializable {
        private static final long serialVersionUID = 42L;
        private int count;
        private String name;
        private transient String cache;
    }

    static class WithoutUid implements Serializable {
        private int count;
        private String[] tags;
        private long stamp;
    }

    public static void main(String[] args) {
        ObjectStreamClass declared = ObjectStreamClass.lookup(WithUid.class);
        System.out.println("declaredUid=" + declared.getSerialVersionUID());
        System.out.println("declaredFields=" + declared.getFields().length);
        System.out.println("declaredTransientSkipped="
                + !hasField(declared, "cache"));
        ObjectStreamClass computed = ObjectStreamClass.lookup(WithoutUid.class);
        System.out.println("computedNonZero=" + (computed.getSerialVersionUID() != 0L));
        System.out.println("computedStable=" + (computed.getSerialVersionUID()
                == ObjectStreamClass.lookup(WithoutUid.class).getSerialVersionUID()));
        System.out.println("computedFields=" + computed.getFields().length);
        System.out.println("simpleName=" + computed.getName().endsWith("WithoutUid"));
        require(declared.getSerialVersionUID() == 42L, "exercise200 the explicit serial version uid stays 42");
        require(hasField(computed, "stamp"), "exercise200 the added field appears in the descriptor");
        require(computed.getFields().length == 3, "exercise200 the changed class serializes three fields");
        require(computed.getSerialVersionUID() != 0L, "exercise200 the default uid is computed");
        require(computed.getSerialVersionUID() == ObjectStreamClass.lookup(WithoutUid.class).getSerialVersionUID(), "exercise200 the computed uid is stable across lookups");
        require(!hasField(declared, "cache"), "exercise200 the transient field stays out of the descriptor");
        System.out.println("stampPresent=" + hasField(computed, "stamp"));
    }

    static boolean hasField(ObjectStreamClass descriptor, String name) {
        for (ObjectStreamField field : descriptor.getFields()) {
            if (field.getName().equals(name)) {
                return true;
            }
        }
        return false;
    }
}