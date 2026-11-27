import java.time.DayOfWeek;
import java.time.LocalDate;
import java.time.temporal.TemporalAdjusters;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    public static void main(String[] args) {
        LocalDate friday = LocalDate.of(2024, 10, 25);
        System.out.println("dayOfWeek=" + friday.getDayOfWeek());
        System.out.println("nextMonday=" + friday.with(
                TemporalAdjusters.next(DayOfWeek.MONDAY)));
        System.out.println("nextOrSame=" + friday.with(
                TemporalAdjusters.nextOrSame(DayOfWeek.FRIDAY)));
        System.out.println("previousFriday=" + friday.with(
                TemporalAdjusters.previous(DayOfWeek.FRIDAY)));
        System.out.println("firstDay=" + friday.with(TemporalAdjusters.firstDayOfMonth()));
        System.out.println("lastDay=" + friday.with(TemporalAdjusters.lastDayOfMonth()));
        System.out.println("secondFriday=" + friday.with(
                TemporalAdjusters.dayOfWeekInMonth(2, DayOfWeek.FRIDAY)));
        System.out.println("nextMonthFirst=" + friday.with(
                TemporalAdjusters.firstDayOfNextMonth()));
        System.out.println("lastDayFeb=" + LocalDate.of(2024, 2, 10).with(
                TemporalAdjusters.lastDayOfMonth()));
        LocalDate octoberEnd212 = LocalDate.of(2024, 10, 25).with(TemporalAdjusters.lastDayOfMonth());
        while (octoberEnd212.getDayOfWeek() == DayOfWeek.SATURDAY || octoberEnd212.getDayOfWeek() == DayOfWeek.SUNDAY) {
            octoberEnd212 = octoberEnd212.minusDays(1);
        }
        require(octoberEnd212.equals(LocalDate.of(2024, 10, 31)), "exercise212 October last weekday unchanged");
        LocalDate juneEnd212 = LocalDate.of(2024, 6, 30);
        while (juneEnd212.getDayOfWeek() == DayOfWeek.SATURDAY || juneEnd212.getDayOfWeek() == DayOfWeek.SUNDAY) {
            juneEnd212 = juneEnd212.minusDays(1);
        }
        require(juneEnd212.equals(LocalDate.of(2024, 6, 28)), "exercise212 Sunday backs to Friday");
        LocalDate febEnd212 = LocalDate.of(2024, 2, 10).with(TemporalAdjusters.lastDayOfMonth());
        require(febEnd212.equals(LocalDate.of(2024, 2, 29)), "exercise212 leap February last day");
        System.out.println("lastWeekday=" + octoberEnd212);
        System.out.println("exercise212=OK");
    }
}
