import java.time.Duration;
import java.time.Instant;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    public static void main(String[] args) {
        Instant start = Instant.parse("2024-10-22T08:00:00Z");
        Instant end = start.plus(Duration.ofMinutes(95));
        System.out.println("end=" + end);
        System.out.println("totalMinutes=" + Duration.between(start, end).toMinutes());
        System.out.println("minusThirty=" + end.minusSeconds(30));
        System.out.println("roundTrip=" + Instant.ofEpochMilli(start.toEpochMilli()).equals(start));
        System.out.println("nano=" + start.getNano());
        Duration span = Duration.ofSeconds(3661);
        System.out.println("parts=" + span.toHours() + "h"
                + span.toMinutesPart() + "m" + span.toSecondsPart() + "s");
        System.out.println("negative=" + Duration.ofSeconds(-1).isNegative());
        System.out.println("compared=" + Duration.ofSeconds(60).compareTo(Duration.ofMinutes(1)));
        System.out.println("totalSeconds=" + span.toSeconds());
        Instant exerciseStart208 = Instant.parse("2024-10-22T08:00:00Z");
        Instant exerciseEnd208 = Instant.parse("2025-01-01T00:00:00Z");
        long hours208 = Duration.between(exerciseStart208, exerciseEnd208).toHours();
        require(hours208 == 1696L, "exercise208 forward hours");
        require(Duration.between(exerciseEnd208, exerciseStart208).toHours() == -1696L, "exercise208 reversed hours");
        System.out.println("hours=" + hours208);
        System.out.println("exercise208=OK");
    }
}
