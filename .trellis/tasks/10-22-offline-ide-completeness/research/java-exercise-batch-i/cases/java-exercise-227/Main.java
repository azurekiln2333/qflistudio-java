import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
    static final class Player {
        private final String name;
        private final int score;
        private final int level;

        Player(String name, int score, int level) {
            this.name = name;
            this.score = score;
            this.level = level;
        }

        @Override
        public String toString() {
            return name + ":" + score + "/" + level;
        }
    }

    public static void main(String[] args) {
        List<Player> players = new ArrayList<>();
        players.add(new Player("ann", 90, 2));
        players.add(new Player("bob", 90, 1));
        players.add(new Player("cid", 95, 3));
        players.add(new Player("dee", 80, 2));
        Comparator<Player> order = Comparator.comparingInt((Player p) -> p.score)
                .reversed()
                .thenComparing(p -> p.level)
                .thenComparing(p -> p.name);
        players.sort(order);
        System.out.println("order=" + players);
        Comparator<Player> byLevel = Comparator.comparingInt((Player p) -> p.level)
                .thenComparing(Comparator.comparing((Player p) -> p.name).reversed());
        players.sort(byLevel);
        System.out.println("byLevel=" + players);
        Comparator<Player> exerciseByLevel227 = Comparator.comparingInt((Player p) -> p.level).reversed().thenComparingInt(p -> p.score).thenComparing(p -> p.name);
        players.sort(exerciseByLevel227);
        require(players.get(0).toString().equals("cid:95/3"), "exercise227 highest level first");
        require(players.get(1).toString().equals("dee:80/2"), "exercise227 level two lower score first");
        require(players.get(2).toString().equals("ann:90/2"), "exercise227 level two higher score second");
        require(players.get(3).toString().equals("bob:90/1"), "exercise227 lowest level last");
        System.out.println("levelDesc=" + players);
        System.out.println("exercise227=OK");
    }
}
