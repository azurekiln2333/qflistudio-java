import java.util.List;
import java.util.Optional;
import java.util.stream.Collectors;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    record Team(String name, List<String> members) {}

    public static void main(String[] args) {
        List<Team> teams = List.of(
            new Team("core", List.of("ann", "bob")),
            new Team("apps", List.of("cara")));
        List<String> all = teams.stream()
            .flatMap(team -> team.members().stream())
            .collect(Collectors.toList());
        System.out.println("members=" + all);
        System.out.println("count=" + teams.stream().mapToInt(team -> team.members().size()).sum());
        List<Optional<String>> maybe = List.of(Optional.of("x"), Optional.empty(), Optional.of("y"));
        List<String> present = maybe.stream()
            .flatMap(Optional::stream)
            .collect(Collectors.toList());
        System.out.println("present=" + present);
        List<String> letters = List.of("ab", "cd").stream()
            .flatMap(text -> text.chars().mapToObj(c -> String.valueOf((char) c)))
            .collect(Collectors.toList());
        System.out.println("letters=" + letters);
        List<String> unique = teams.stream().flatMap(team -> team.members().stream()).distinct().sorted().collect(Collectors.toList());
        require(unique.equals(List.of("ann", "bob", "cara")), "exercise145 flattened names are sorted and unique");
        List<Team> overlapping = List.of(
            new Team("core", List.of("ann", "bob")),
            new Team("apps", List.of("bob", "cara")));
        List<String> uniqueOverlap = overlapping.stream().flatMap(team -> team.members().stream()).distinct().sorted().collect(Collectors.toList());
        require(uniqueOverlap.equals(List.of("ann", "bob", "cara")), "exercise145 distinct removes the duplicate bob");
        require(overlapping.stream().flatMap(team -> team.members().stream()).count() == 4, "exercise145 the overlapping fixture yields four raw names");
        require(teams.get(0).members().equals(List.of("ann", "bob")) && teams.get(1).members().equals(List.of("cara")), "exercise145 the original Team lists are unchanged");
    }
}