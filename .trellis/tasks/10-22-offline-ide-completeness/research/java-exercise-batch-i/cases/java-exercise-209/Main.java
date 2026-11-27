import java.time.LocalDate;
import java.time.Period;
import java.time.temporal.ChronoUnit;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    public static void main(String[] args) {
        LocalDate start = LocalDate.of(2024, 1, 31);
        System.out.println("plusMonth=" + start.plusMonths(1));
        LocalDate leapDay = start.plusDays(29);
        System.out.println("plusDays=" + leapDay);
        System.out.println("leapYear=" + leapDay.isLeapYear());
        LocalDate from = LocalDate.of(2020, 2, 29);
        LocalDate to = LocalDate.of(2024, 3, 1);
        System.out.println("period=" + Period.between(from, to));
        System.out.println("totalDays=" + ChronoUnit.DAYS.between(from, to));
        System.out.println("totalMonths=" + ChronoUnit.MONTHS.between(from, to));
        System.out.println("isBefore=" + start.isBefore(leapDay));
        System.out.println("dayOfWeek=" + LocalDate.of(2024, 10, 22).getDayOfWeek());
        System.out.println("lengthOfMonth=" + LocalDate.of(2024, 2, 1).lengthOfMonth());
        System.out.println("withDay=" + start.withDayOfMonth(30));
        long mondays209 = LocalDate.of(2024, 1, 1).datesUntil(LocalDate.of(2025, 1, 1)).filter(d -> d.getDayOfWeek() == java.time.DayOfWeek.MONDAY).count();
        long mondays2023 = LocalDate.of(2023, 1, 1).datesUntil(LocalDate.of(2024, 1, 1)).filter(d -> d.getDayOfWeek() == java.time.DayOfWeek.MONDAY).count();
        require(mondays209 == 53L, "exercise209 2024 has 53 Mondays");
        require(mondays2023 == 52L, "exercise209 2023 has 52 Mondays");
        require(LocalDate.of(2024, 12, 30).getDayOfWeek() == java.time.DayOfWeek.MONDAY, "exercise209 last Monday 2024-12-30");
        require(!LocalDate.of(2025, 1, 1).datesUntil(LocalDate.of(2025, 1, 1)).findAny().isPresent(), "exercise209 end is exclusive");
        System.out.println("mondays2024=" + mondays209);
        System.out.println("exercise209=OK");
    }
}
