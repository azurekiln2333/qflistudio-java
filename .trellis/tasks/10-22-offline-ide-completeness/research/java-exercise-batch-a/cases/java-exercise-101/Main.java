public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    public static void main(String[] args) {
        String original = "hello";
        String upper = original.toUpperCase();
        System.out.println("original=" + original);
        System.out.println("upper=" + upper);
        String literal = "java";
        String created = new String("java");
        System.out.println("literalEqCreated=" + (literal == created));
        System.out.println("equals=" + literal.equals(created));
        System.out.println("internEq=" + (created.intern() == literal));
        String folded = "ja" + "va";
        System.out.println("foldedEq=" + (folded == literal));
        String joined = "ja" + "v".concat("a");
        boolean beforeIntern = joined == literal;
        require(!beforeIntern, "exercise101 joined is a distinct instance before intern()");
        System.out.println(joined.intern() == literal);
        require(joined.intern() == literal, "exercise101 the exact answer prints true");
        boolean afterInternCall = joined == literal;
        require(!afterInternCall, "exercise101 joined reference is unchanged by the intern() call");
        System.out.println("joinedEq=" + (joined == literal));
    }
}