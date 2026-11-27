import java.util.ArrayList;
import java.util.List;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final class Playlist {
        private final String name;
        private final List<String> songs;

        Playlist(String name, List<String> songs) {
            this.name = name;
            this.songs = List.copyOf(songs);
        }

        List<String> songs() {
            return new ArrayList<>(songs);
        }

        String describe() {
            return name + ":" + songs.size() + ":" + songs;
        }
    }

    public static void main(String[] args) {
        List<String> source = new ArrayList<>(List.of("intro", "verse"));
        Playlist playlist = new Playlist("mix", source);
        source.add("outro");
        System.out.println("source=" + source);
        System.out.println("playlist=" + playlist.describe());
        List<String> view = playlist.songs();
        view.add("extra");
        require(view.size() == 3, "exercise125 returned list is mutable");
        require(playlist.describe().equals("mix:2:[intro, verse]"), "exercise125 playlist is isolated from the returned list");
        require(source.equals(List.of("intro", "verse", "outro")), "exercise125 the original source list is unchanged");
        require(playlist.songs() != playlist.songs(), "exercise125 each call returns a fresh copy");
    }
}