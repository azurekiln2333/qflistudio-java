import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.ZonedDateTime;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    public static void main(String[] args) {
        ZoneId newYork = ZoneId.of("America/New_York");
        LocalDateTime local = LocalDateTime.of(2024, 3, 10, 1, 30);
        ZonedDateTime beforeGap = ZonedDateTime.of(local, newYork);
        System.out.println("beforeGap=" + beforeGap.toLocalTime()
                + " offset=" + beforeGap.getOffset());
        ZonedDateTime afterGap = ZonedDateTime.of(local.plusHours(1), newYork);
        System.out.println("afterGap=" + afterGap.toLocalTime()
                + " offset=" + afterGap.getOffset());
        System.out.println("utcInstant=" + afterGap.toInstant());
        System.out.println("shanghaiLocal="
                + afterGap.withZoneSameInstant(ZoneId.of("Asia/Shanghai")).toLocalDateTime());
        System.out.println("beforeUtc=" + beforeGap.toInstant());
        System.out.println("hoursBetween=" + java.time.Duration
                .between(beforeGap.toInstant(), afterGap.toInstant()).toMinutes());
        LocalDateTime overlap210 = LocalDateTime.of(2024, 11, 3, 1, 30);
        ZonedDateTime earlier210 = ZonedDateTime.of(overlap210, newYork);
        ZonedDateTime later210 = earlier210.withLaterOffsetAtOverlap();
        require(earlier210.getOffset().equals(java.time.ZoneOffset.ofHours(-4)), "exercise210 earlier offset -04:00");
        require(later210.getOffset().equals(java.time.ZoneOffset.ofHours(-5)), "exercise210 later offset -05:00");
        require(java.time.Duration.between(earlier210.toInstant(), later210.toInstant()).toMinutes() == 60L, "exercise210 offsets one hour apart");
        System.out.println("overlapEarlier=" + earlier210.getOffset());
        System.out.println("overlapLater=" + later210.getOffset());
        System.out.println("exercise210=OK");
    }
}
