import java.util.HashMap;
import java.util.Map;
import java.util.Optional;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final Map<String, String> SETTINGS = new HashMap<>();

    static {
        SETTINGS.put("theme", "dark");
        SETTINGS.put("timeout", "30");
    }

    static int intSettingOrZero(String key) {
        return Optional.ofNullable(SETTINGS.get(key))
                .filter(value -> value.matches("[0-9]+"))
                .flatMap(value -> {
                    try {
                        return Optional.of(Integer.parseInt(value));
                    } catch (NumberFormatException error) {
                        return Optional.<Integer>empty();
                    }
                })
                .orElse(0);
    }

    static Optional<Integer> intSetting(String key) {
        return Optional.ofNullable(SETTINGS.get(key))
            .filter(value -> value.chars().allMatch(Character::isDigit))
            .map(Integer::parseInt);
    }

    public static void main(String[] args) {
        require(intSettingOrZero("missing") == 0, "missing");
        String[] invalid = {"", "abc", "2147483648", " 30", "30 ", "+30", "-30", "１２"};
        for (String value : invalid) {
            SETTINGS.put("probe", value);
            require(intSettingOrZero("probe") == 0, "invalid: " + value);
        }
        SETTINGS.put("probe", "30");
        require(intSettingOrZero("probe") == 30, "valid");
        SETTINGS.put("probe", "0030");
        require(intSettingOrZero("probe") == 30, "leading zeros");
        SETTINGS.put("probe", "2147483647");
        require(intSettingOrZero("probe") == Integer.MAX_VALUE, "int boundary");
        System.out.println("exercise152=OK");
    }
}
