import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    record Employee(String name, String team, Integer score) {}

    public static void main(String[] args) {
        List<Employee> staff = new ArrayList<>(List.of(
            new Employee("Ann", "core", 90),
            new Employee("Bob", "core", 75),
            new Employee("Cara", "apps", 90),
            new Employee("Dan", "apps", null)));
        staff.sort(Comparator.comparing(Employee::score, Comparator.nullsFirst(Comparator.<Integer>reverseOrder())));
        for (Employee employee : staff) {
            System.out.println(employee.team() + " " + employee.name() + " " + employee.score());
        }
        long missing = staff.stream().filter(employee -> employee.score() == null).count();
        System.out.println("missing=" + missing);
        require(staff.get(0).score() == null, "exercise134 a null score sorts first");
        require(staff.get(1).score() == 90 && staff.get(2).score() == 90 && staff.get(3).score() == 75, "exercise134 scores descend 90,90,75 after the null");
        require(staff.get(1).name().equals("Ann") && staff.get(2).name().equals("Cara"), "exercise134 equal scores keep insertion order through stable List.sort");
        require(missing == 1, "exercise134 one employee has no score");
    }
}