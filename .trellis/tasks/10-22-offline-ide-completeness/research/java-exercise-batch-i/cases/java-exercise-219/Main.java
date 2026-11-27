import java.math.BigDecimal;
import java.util.Arrays;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    public static void main(String[] args) {
        double nan = Double.NaN;
        System.out.println("nanEquals=" + (nan == nan));
        System.out.println("isNan=" + Double.isNaN(nan));
        System.out.println("zeroEquals=" + (0.0 == -0.0));
        System.out.println("zeroCompared=" + Double.compare(0.0, -0.0));
        System.out.println("pointThree=" + (0.1 + 0.2));
        System.out.println("pointThreeEquals=" + (0.1 + 0.2 == 0.3));
        System.out.println("tolerant=" + (Math.abs(0.1 + 0.2 - 0.3) < 1e-9));
        System.out.println("bigDecimal=" + new BigDecimal("0.1").add(new BigDecimal("0.2")));
        double[] values = {3.0, Double.NaN, -0.0, 0.0, 1.0};
        Arrays.sort(values);
        System.out.println("sorted=" + Arrays.toString(values));
        System.out.println("compareNaN=" + Double.compare(1.0, Double.NaN));
        BigDecimal difference219 = new BigDecimal("1.0").subtract(new BigDecimal("0.9")).subtract(new BigDecimal("0.1"));
        require(difference219.toPlainString().equals("0.0"), "exercise219 exact decimal zero");
        require(difference219.compareTo(BigDecimal.ZERO) == 0, "exercise219 numeric zero");
        require(!difference219.equals(BigDecimal.ZERO), "exercise219 scale-sensitive equality differs");
        System.out.println("difference=" + difference219.toPlainString());
        System.out.println("exercise219=OK");
    }
}
