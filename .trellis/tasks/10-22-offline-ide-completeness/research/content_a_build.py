"""Temporary authoring helper for the exclusively owned Java 101..160 module."""
import json
from pathlib import Path

TOPICS = []


def add(id, title, summary, concepts, objective, explain, code, output,
        pitfalls, prompt, hint, answer, level="intermediate"):
    TOPICS.append(dict(id=id, title=f"Java {id:03}：{title}", summary=summary,
                       concepts=concepts.split("、"), objective=objective,
                       explain=explain, code=code.strip(), output=output,
                       pitfalls=pitfalls, prompt=prompt, hint=hint,
                       answer=answer, level=level))


add(101, "UTF-16 长度与 Unicode 码点", "用同一个表情理解 char、代码单元和 Unicode 码点的区别。",
    "UTF-16、码点、codePoints、Character", "能区分 length 与 codePointCount，并遍历完整的补充平面字符。",
    "String 的下标以 UTF-16 代码单元计数，char 也只能保存一个代码单元。表情常由一对代理项组成，所以 length 不一定等于字符数。codePoints 返回完整码点，Character.toChars 可以把码点恢复为字符串；码点仍不等于用户看到的字形簇。",
    r'''public class Main {
    public static void main(String[] args) {
        String text = "A😀中";
        System.out.println("units=" + text.length());
        System.out.println("points=" + text.codePointCount(0, text.length()));
        text.codePoints().forEach(point -> {
            String symbol = new String(Character.toChars(point));
            System.out.println(symbol + ":" + point);
        });
    }
}''', "units=4\npoints=3\nA:65\n😀:128512\n中:20013",
    ["charAt 可能只取得表情的一半代理项。", "组合音标或多个码点组成的表情仍可能显示成一个字形。"],
    "把输入改成两个表情，预测 length 和码点数。", "每个补充平面表情占两个 UTF-16 单元。", 'String text = "😀🚀"; // units=4, points=2')

add(102, "按码点安全截取字符串", "用 offsetByCodePoints 生成不会切断代理对的预览。",
    "offsetByCodePoints、substring、边界检查", "能实现按 Unicode 码点数限制长度的字符串预览函数。",
    "直接 substring(0, limit) 的 limit 是 UTF-16 下标，可能将一个表情截成无效代理项。先统计码点数，再通过 offsetByCodePoints 计算真实结束下标，就能保留完整码点。示例拒绝负数并处理超过原文长度的请求；它不试图处理字形簇分割。",
    r'''public class Main {
    static String preview(String text, int limit) {
        if (limit < 0) {
            throw new IllegalArgumentException("negative limit");
        }
        int count = text.codePointCount(0, text.length());
        int end = text.offsetByCodePoints(0, Math.min(limit, count));
        return text.substring(0, end);
    }

    public static void main(String[] args) {
        String text = "A😀BC";
        System.out.println("two=" + preview(text, 2));
        System.out.println("all=" + preview(text, 20));
        System.out.println("empty=" + preview(text, 0).isEmpty());
    }
}''', "two=A😀\nall=A😀BC\nempty=true",
    ["offsetByCodePoints 的起始位置也是 UTF-16 下标。", "按码点截断仍可能拆开组合音标，需要字形簇时应采用专门分段规则。"],
    "在确实截断时追加一个省略号，未截断时保留原文。", "比较 limit 与 codePointCount，而不是 length。", 'return preview(text, limit) + (text.codePointCount(0, text.length()) > limit ? "…" : "");')

add(103, "Unicode 规范化与等价文本", "把组合音标和预组合字符转换到 NFC 后比较。",
    "Normalizer、NFC、NFD、文本比较", "能解释外观相同的字符串为何不相等，并在合适的文本边界规范化。",
    "同一个 é 可以写成单个 U+00E9，也能写成 e 加 U+0301。String.equals 逐单元比较，因此原始字符串不同。Normalizer 的 NFC 进行规范组合，NFD 进行规范分解；规范化不会自动忽略大小写，也不应随意改写密码或二进制标识。",
    r'''import java.text.Normalizer;

public class Main {
    public static void main(String[] args) {
        String composed = "\u00E9";
        String decomposed = "e\u0301";
        System.out.println("rawEqual=" + composed.equals(decomposed));
        String left = Normalizer.normalize(composed, Normalizer.Form.NFC);
        String right = Normalizer.normalize(decomposed, Normalizer.Form.NFC);
        System.out.println("nfcEqual=" + left.equals(right));
        System.out.println("nfdUnits=" + Normalizer.normalize(left, Normalizer.Form.NFD).length());
    }
}''', "rawEqual=false\nnfcEqual=true\nnfdUnits=2",
    ["NFC 解决规范等价，NFKC 还涉及兼容字符折叠，语义范围不同。", "应在明确的输入边界处理文本，而不是偷偷改变所有字段。"],
    "检查 decomposed 是否已经是 NFC 形式。", "使用 Normalizer.isNormalized 而不是只比较长度。", "System.out.println(Normalizer.isNormalized(decomposed, Normalizer.Form.NFC)); // false")

add(104, "与地区无关的大小写转换", "固定 Locale.ROOT，避免系统语言改变配置键的转换结果。",
    "Locale.ROOT、土耳其语、toLowerCase", "能为协议键和用户展示文本选择不同的大小写转换地区。",
    "不带 Locale 的大小写方法使用默认地区，设备语言不同就可能得到不同结果。土耳其语中大写 I 的小写是无点的 ı。机器配置键可明确使用 Locale.ROOT；用户界面的自然语言文本则应使用用户所需地区，不能假设一种转换适合所有语境。",
    r'''import java.util.Locale;

public class Main {
    public static void main(String[] args) {
        String key = "TITLE";
        System.out.println("root=" + key.toLowerCase(Locale.ROOT));
        System.out.println("turkish=" + key.toLowerCase(Locale.forLanguageTag("tr")));
        System.out.println("upper=" + "java".toUpperCase(Locale.ROOT));
        System.out.println("same=" + "Java".equalsIgnoreCase("JAVA"));
    }
}''', "root=title\nturkish=tıtle\nupper=JAVA\nsame=true",
    ["默认 Locale 属于外部环境，不适合决定协议字段的含义。", "equalsIgnoreCase 不执行 Unicode 规范化，也不等于所有语言的排序规则。"],
    "把混合大小写的配置键 JdK_Home 转成稳定的小写。", "直接给 toLowerCase 传 Locale.ROOT。", 'String normalized = "JdK_Home".toLowerCase(Locale.ROOT); // jdk_home')

add(105, "strip 与 Unicode 空白", "对比 trim、strip、isBlank，清理带全角空白的输入。",
    "strip、trim、isBlank、Character.isWhitespace", "能选择合适的空白判断和边缘清理方法，并认识其边界。",
    "trim 主要去掉编码不大于 U+0020 的边缘字符；strip 依据 Character.isWhitespace 识别更多 Unicode 空白，例如全角空格。isBlank 检查整个字符串是否为空或全是这种空白。不是所有视觉上的空格都由 isWhitespace 识别，例如不换行空格需要按需求另行处理。",
    r'''public class Main {
    public static void main(String[] args) {
        String value = "\u3000 Java \u3000";
        System.out.println("trimUnits=" + value.trim().length());
        System.out.println("strip=[" + value.strip() + "]");
        System.out.println("blank=" + "\t\u3000\n".isBlank());
        System.out.println("nbspBlank=" + "\u00A0".isBlank());
    }
}''', "trimUnits=8\nstrip=[Java]\nblank=true\nnbspBlank=false",
    ["strip 不会删掉字符串中间的空白。", "不能把所有不可见字符都当作空白删除，标识符和排版需求不同。"],
    "只去掉左侧 Unicode 空白，并保留右侧空白。", "String.stripLeading 专门处理开头。", 'System.out.println("[" + value.stripLeading() + "]"); // [Java 　]')

add(106, "lines 统一处理文本行", "兼容 LF、CRLF 和 CR，过滤空白行并保留行号。",
    "String.lines、行结束符、IntStream", "能将多种换行格式的文本转成逻辑行，并区分空行与末尾换行。",
    "String.lines 识别 LF、CRLF 和 CR，返回不含行结束符的有序流。字符串末尾的行结束符不会额外生成最后一个空字符串。示例先保留原始行号，再按 strip 后是否为空决定输出；这样过滤空行不会错误地重新编号。",
    r'''import java.util.List;

public class Main {
    public static void main(String[] args) {
        String input = "alpha\r\n \rbeta\ngamma\n";
        List<String> lines = input.lines().toList();
        System.out.println("lines=" + lines.size());
        for (int index = 0; index < lines.size(); index++) {
            String line = lines.get(index).strip();
            if (!line.isEmpty()) {
                System.out.println((index + 1) + ":" + line);
            }
        }
    }
}''', "lines=4\n1:alpha\n3:beta\n4:gamma",
    ["lines 得到的是流，消费后不能再次复用。", "需要保留末尾空字段的协议解析不能直接套用 lines 的规则。"],
    "统计逻辑行中有多少行只包含空白。", "在原始 lines 流上使用 String::isBlank。", "long blanks = input.lines().filter(String::isBlank).count(); // 1")

add(107, "格式化表格与固定地区", "用 String.format 的宽度、精度和显式地区输出稳定表格。",
    "String.format、Locale.ROOT、宽度、精度", "能对齐文本列并稳定输出小数点，同时解释宽度与截断的区别。",
    "格式中的负宽度让内容左对齐，正宽度右对齐；浮点精度指定小数位数。String.format 默认受地区影响，小数分隔符可能变成逗号，因此示例传入 Locale.ROOT。宽度只是最小宽度，不会自动裁掉超长文本；复杂汉字终端对齐还涉及显示列宽。",
    r'''import java.util.Locale;

public class Main {
    public static void main(String[] args) {
        System.out.println(String.format(Locale.ROOT, "|%-6s|%6s|", "item", "price"));
        System.out.println(String.format(Locale.ROOT, "|%-6s|%6.2f|", "tea", 3.5));
        System.out.println(String.format(Locale.ROOT, "|%-6s|%6.2f|", "bread", 12.0));
        System.out.println(String.format(Locale.ROOT, "hex=%04X", 42));
    }
}''', "|item  | price|\n|tea   |  3.50|\n|bread | 12.00|\nhex=002A",
    ["格式参数类型错误会在运行时抛出格式异常。", "字符串宽度不保证等于终端实际显示宽度。"],
    "把整数 7 输出为四位十进制，不足时补零。", "使用 %04d。", 'System.out.println(String.format(Locale.ROOT, "%04d", 7)); // 0007')

add(108, "字面量替换与路径片段", "用 String.replace 精确替换字符，不把点号当正则。",
    "replace、replaceAll、字面量、不可变字符串", "能在无需正则时完成精确替换，并保留原始字符串。",
    "replace(CharSequence, CharSequence) 匹配字面量，replaceAll 的第一个参数是正则。把点号传给 replaceAll 会匹配任意字符，常让扩展名处理出错。示例只演示文本转换，不把替换分隔符等同于安全的文件路径解析；真正操作文件应使用 Path。",
    r'''public class Main {
    public static void main(String[] args) {
        String name = "report.v1.txt";
        String escaped = name.replace(".", "_");
        System.out.println("literal=" + escaped);
        System.out.println("regex=" + "a.b".replaceAll(".", "_"));
        System.out.println("original=" + name);
        System.out.println("slashes=" + "src\\demo\\Main.java".replace('\\', '/'));
    }
}''', "literal=report_v1_txt\nregex=___\noriginal=report.v1.txt\nslashes=src/demo/Main.java",
    ["替换字符串不修改原来的 String，需要接住返回值。", "把分隔符换成斜杠并不消除 .. 或符号链接等路径风险。"],
    "只把文件名中的 v1 改为 v2，保持所有点号。", "replace 的目标可以是多个字符。", 'System.out.println(name.replace("v1", "v2")); // report.v2.txt')

add(109, "StringJoiner 的空值与合并", "为列表拼接分隔符、前后缀，并定义空列表展示。",
    "StringJoiner、setEmptyValue、merge", "能在不手写首尾分隔符分支的情况下构造列表文本。",
    "StringJoiner 将分隔符和前后缀放在一个对象里，每次 add 只加入元素。setEmptyValue 定义尚未加入任何元素时的结果；一旦加入元素就恢复正常格式。merge 将另一个 joiner 的内容合并进来，不把对方前后缀当成数据，适合分段构建报告。",
    r'''import java.util.StringJoiner;

public class Main {
    public static void main(String[] args) {
        StringJoiner result = new StringJoiner(", ", "[", "]");
        result.setEmptyValue("(none)");
        System.out.println("empty=" + result);
        result.add("Java").add("Dart");
        StringJoiner extra = new StringJoiner(", ", "<", ">");
        extra.add("C").add("C++");
        result.merge(extra);
        System.out.println("joined=" + result);
    }
}''', "empty=(none)\njoined=[Java, Dart, C, C++]",
    ["空字符串也是一个已加入的元素，不会触发 setEmptyValue。", "merge 不会转义元素里的分隔符，不适合直接充当 CSV 编码器。"],
    "用竖线连接 a、b、c，不要添加前后缀。", "String.join 适合已经完整存在的元素集合。", 'System.out.println(String.join("|", "a", "b", "c")); // a|b|c')

add(110, "StringBuilder 的局部编辑", "用 insert、delete、replace 和 reverse 完成一段可变文本编辑。",
    "StringBuilder、insert、delete、reverse", "能按 UTF-16 下标修改构建器内容，并理解反转的 Unicode 边界。",
    "StringBuilder 适合在一个局部任务里进行多次编辑，避免每一步都产生不可变 String。insert 在指定下标前插入，delete 和 replace 使用左闭右开区间。reverse 会尽量保持原有合法代理对完整，但不会把组合音标或复杂表情作为字形簇整体处理。",
    r'''public class Main {
    public static void main(String[] args) {
        StringBuilder text = new StringBuilder("draft.txt");
        text.insert(0, "note-");
        text.replace(5, 10, "final");
        text.delete(text.length() - 4, text.length());
        System.out.println("edited=" + text);
        System.out.println("reversed=" + new StringBuilder("A😀B").reverse());
        System.out.println("capacityEnough=" + (text.capacity() >= text.length()));
    }
}''', "edited=note-final\nreversed=B😀A\ncapacityEnough=true",
    ["前一次编辑会改变后续下标，不能照搬原字符串位置。", "StringBuilder 不提供多线程同步，也不等于字形簇编辑器。"],
    "在最终文本后追加 -v2，然后输出结果。", "append 可以连续调用，并返回同一个构建器。", 'text.append("-v2"); // note-final-v2')

add(111, "LinkedHashSet 保序去重", "去重用户输入，同时保留第一次出现的次序。",
    "LinkedHashSet、插入顺序、去重", "能根据首次出现顺序生成稳定的去重结果，并解释删除后重加的效果。",
    "HashSet 不承诺遍历顺序，LinkedHashSet 在哈希查找之外维护插入次序。重复 add 已有元素不会移动其位置；删除后重新加入会成为新的末尾元素。示例适合整理最近导入的标签，但不把自然排序和插入排序混为一谈。",
    r'''import java.util.LinkedHashSet;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        LinkedHashSet<String> tags = new LinkedHashSet<>(List.of("java", "ohos", "java", "offline"));
        System.out.println("first=" + tags);
        System.out.println("addedAgain=" + tags.add("ohos"));
        tags.remove("java");
        tags.add("java");
        System.out.println("reinserted=" + tags);
    }
}''', "first=[java, ohos, offline]\naddedAgain=false\nreinserted=[ohos, offline, java]",
    ["保序是首次插入次序，不是最近访问次序。", "集合元素的 equals/hashCode 相关字段不应在入集合后改变。"],
    "为列表 b、a、b、c、a 生成首次出现顺序的去重列表。", "将 LinkedHashSet 再传给 ArrayList 构造器。", 'var unique = new java.util.ArrayList<>(new LinkedHashSet<>(List.of("b", "a", "b", "c", "a"))); // [b, a, c]')

add(112, "TreeSet 的范围视图", "对有序分数集合做区间查询，并观察视图回写原集合。",
    "NavigableSet、subSet、floor、ceiling", "能明确左右端点是否包含，并解释有序集合视图的联动。",
    "TreeSet 依靠比较规则保持元素排序，subSet 返回指定区间的实时视图而不是副本。四参数形式清楚表达两个端点的开闭；从视图删除元素会影响原集合。floor 寻找不大于目标的最大值，ceiling 寻找不小于目标的最小值，缺失时返回 null。",
    r'''import java.util.List;
import java.util.NavigableSet;
import java.util.TreeSet;

public class Main {
    public static void main(String[] args) {
        TreeSet<Integer> scores = new TreeSet<>(List.of(40, 60, 75, 90, 100));
        NavigableSet<Integer> middle = scores.subSet(60, true, 90, false);
        System.out.println("range=" + middle);
        middle.remove(75);
        System.out.println("all=" + scores);
        System.out.println("floor80=" + scores.floor(80));
        System.out.println("ceiling80=" + scores.ceiling(80));
    }
}''', "range=[60, 75]\nall=[40, 60, 90, 100]\nfloor80=60\nceiling80=90",
    ["向范围视图加入区间外元素会抛 IllegalArgumentException。", "比较结果为零就被视为重复，即使 equals 不同也只保留一个。"],
    "复制出大于等于 90 的集合，让后续修改不影响 scores。", "用 tailSet 取视图，再用 TreeSet 构造器复制。", "TreeSet<Integer> high = new TreeSet<>(scores.tailSet(90, true)); // [90, 100]")

add(113, "EnumSet 表达有限选项", "用类型安全的枚举集合组合编辑器能力。",
    "EnumSet、枚举、complementOf、集合运算", "能组合、移除和补全一组枚举选项，避免魔法位掩码。",
    "当选项来自固定枚举时，EnumSet 以紧凑形式保存集合并按枚举声明顺序迭代。of 创建已知选项，complementOf 计算同一枚举空间中的补集。它不能加入 null，也不能混入另一种枚举；空集合应通过 noneOf 显式指定类型。",
    r'''import java.util.EnumSet;

public class Main {
    enum Feature {
        RUN, FORMAT, ANALYZE, DEBUG
    }

    public static void main(String[] args) {
        EnumSet<Feature> enabled = EnumSet.of(Feature.RUN, Feature.ANALYZE);
        enabled.add(Feature.FORMAT);
        System.out.println("enabled=" + enabled);
        System.out.println("missing=" + EnumSet.complementOf(enabled));
        enabled.remove(Feature.RUN);
        System.out.println("canRun=" + enabled.contains(Feature.RUN));
    }
}''', "enabled=[RUN, FORMAT, ANALYZE]\nmissing=[DEBUG]\ncanRun=false",
    ["枚举声明顺序决定迭代顺序，不是添加顺序。", "不要用序号长期存储选项，修改枚举声明会改变 ordinal。"],
    "创建一个空能力集合，再一次加入所有能力。", "noneOf 指定类型，allOf 生成全集。", "EnumSet<Feature> features = EnumSet.noneOf(Feature.class); features.addAll(EnumSet.allOf(Feature.class));")

add(114, "只读视图与独立快照", "对比 unmodifiableList 与 List.copyOf 对原列表变化的反应。",
    "只读视图、List.copyOf、别名、浅复制", "能选择需要实时反映数据的只读视图或需要隔离结构变化的快照。",
    "Collections.unmodifiableList 只禁止通过包装器修改，原列表变化仍然可见。List.copyOf 产生不随原列表结构变化的不可修改快照，同时拒绝 null。两者都不是对元素对象的深复制；列表里如果放可变对象，元素本身仍可能被修改。",
    r'''import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        List<String> source = new ArrayList<>(List.of("A", "B"));
        List<String> view = Collections.unmodifiableList(source);
        List<String> snapshot = List.copyOf(source);
        source.add("C");
        System.out.println("view=" + view);
        System.out.println("snapshot=" + snapshot);
        try {
            view.add("D");
        } catch (UnsupportedOperationException expected) {
            System.out.println("viewWrite=blocked");
        }
    }
}''', "view=[A, B, C]\nsnapshot=[A, B]\nviewWrite=blocked",
    ["不能从方法名里推断底层对象也不可变。", "copyOf 是浅复制，不能替代可变元素的防御性复制。"],
    "创建一个可以修改且不联动 source 结构的新列表。", "ArrayList 构造器复制元素引用，但拥有独立结构。", "List<String> editable = new ArrayList<>(source); editable.remove(0);")

add(115, "Arrays.asList 的数组后备视图", "验证固定长度列表与原数组之间的双向修改。",
    "Arrays.asList、固定长度、数组视图、装箱", "能区分可设置元素、可改变长度，以及基本类型数组传入时的陷阱。",
    "Arrays.asList 用原引用数组作为后备，set 会写回数组，数组元素变化也会出现在列表里。列表不能 add 或 remove，因为长度属于数组。int[] 不会自动拆成 Integer 元素；作为一个参数传入时会形成仅含这个数组的列表。",
    r'''import java.util.Arrays;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        String[] array = {"red", "green", "blue"};
        List<String> view = Arrays.asList(array);
        view.set(1, "lime");
        array[2] = "cyan";
        System.out.println("array=" + Arrays.toString(array));
        System.out.println("view=" + view);
        System.out.println("primitiveSize=" + Arrays.asList(new int[] {1, 2, 3}).size());
        try {
            view.add("black");
        } catch (UnsupportedOperationException expected) {
            System.out.println("resize=blocked");
        }
    }
}''', "array=[red, lime, cyan]\nview=[red, lime, cyan]\nprimitiveSize=1\nresize=blocked",
    ["固定长度不等于不可修改，set 通常仍然可用。", "int[] 不能强转成 Integer[]，需要流装箱或逐个转换。"],
    "把 int[] {1,2,3} 转成整数列表。", "Arrays.stream 生成 IntStream，boxed 负责装箱。", "List<Integer> numbers = Arrays.stream(new int[] {1, 2, 3}).boxed().toList();")

add(116, "subList 批量删除区间", "用列表视图清除一段元素，并创建安全分页副本。",
    "subList、左闭右开、结构修改、分页", "能用 subList.clear 删除连续区间，并在跨方法保存前复制视图。",
    "subList 返回原列表某个区间的视图，clear 会一次删除这一段。端点以当前列表下标为准，结束位置不包含在内。拿到视图后若从外部直接改变父列表结构，视图语义会失效；需要长期保存的分页结果应立即复制成独立列表。",
    r'''import java.util.ArrayList;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        List<String> names = new ArrayList<>(List.of("A", "B", "C", "D", "E"));
        List<String> page = new ArrayList<>(names.subList(1, 4));
        names.subList(1, 3).clear();
        System.out.println("remaining=" + names);
        System.out.println("savedPage=" + page);
        System.out.println("emptyRange=" + names.subList(1, 1).isEmpty());
    }
}''', "remaining=[A, D, E]\nsavedPage=[B, C, D]\nemptyRange=true",
    ["不要在父列表发生结构改变后继续操作旧 subList。", "分页结束下标要限制在 size 范围内，起始下标也需要验证。"],
    "从 remaining 中复制前两项，长度不足时取全部。", "结束位置使用 Math.min(2, names.size())。", "List<String> first = new ArrayList<>(names.subList(0, Math.min(2, names.size())));")

add(117, "Iterator.remove 安全筛除", "遍历待办列表时通过迭代器删除匹配元素。",
    "Iterator.remove、遍历删除、迭代器状态", "能在遍历中合法删除元素，并说明 remove 的调用顺序。",
    "增强 for 背后使用迭代器，循环里直接 list.remove 会与迭代状态冲突。显式 Iterator 的 remove 删除最近一次 next 返回的元素，并同步维护迭代状态。每次 next 后最多调用一次 remove；只想按谓词筛除时 removeIf 往往更简洁。",
    r'''import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        List<String> tasks = new ArrayList<>(List.of("done:build", "todo:test", "done:format", "todo:run"));
        Iterator<String> iterator = tasks.iterator();
        int removed = 0;
        while (iterator.hasNext()) {
            String task = iterator.next();
            if (task.startsWith("done:")) {
                iterator.remove();
                removed++;
            }
        }
        System.out.println("removed=" + removed);
        System.out.println("tasks=" + tasks);
    }
}''', "removed=2\ntasks=[todo:test, todo:run]",
    ["没有先 next 就 remove，或连续 remove 两次，都会破坏调用约定。", "不是每种迭代器都支持 remove，不可修改集合会拒绝它。"],
    "把同样的筛除逻辑改写为 removeIf。", "谓词为 true 的元素会被移除。", 'tasks.removeIf(task -> task.startsWith("done:"));')

add(118, "ListIterator 双向编辑", "边遍历边替换并插入元素，再反向读取结果。",
    "ListIterator、游标、set、add、previous", "能区分列表迭代器的游标位置、最近返回元素和插入位置。",
    "ListIterator 在元素之间维护游标，可以向前或向后移动。set 改写最近返回的元素，add 在游标处插入并把游标放到新元素之后，因此新插入项不会被当前向前遍历立即再次处理。add 后不能马上 set，必须先重新 next 或 previous。",
    r'''import java.util.ArrayList;
import java.util.List;
import java.util.ListIterator;

public class Main {
    public static void main(String[] args) {
        List<String> names = new ArrayList<>(List.of("a", "b", "c"));
        ListIterator<String> cursor = names.listIterator();
        while (cursor.hasNext()) {
            if (cursor.next().equals("b")) {
                cursor.set("B");
                cursor.add("after-B");
            }
        }
        System.out.println("edited=" + names);
        List<String> backward = new ArrayList<>();
        while (cursor.hasPrevious()) {
            backward.add(cursor.previous());
        }
        System.out.println("backward=" + backward);
    }
}''', "edited=[a, B, after-B, c]\nbackward=[c, after-B, B, a]",
    ["游标在元素之间，nextIndex 不等于最近返回元素的下标。", "遍历期间仍不能从外部随意改变列表结构。"],
    "在开始遍历前插入一个 start 元素，并保持后续遍历从 a 开始。", "刚创建的迭代器位于首元素前，add 后游标会越过新增元素。", 'ListIterator<String> cursor = names.listIterator(); cursor.add("start");')

add(119, "集合交集判断与出现次数", "利用 frequency、disjoint 和 retainAll 检查标签重合。",
    "Collections.frequency、disjoint、retainAll、集合交集", "能区分计数、是否重合和实际交集三种问题。",
    "frequency 计算与目标相等的元素出现次数，disjoint 判断两个集合是否没有共同元素，retainAll 则会原地保留交集。想保护原数据时应先复制；如果只需要一个布尔结果，不必创建完整交集。LinkedHashSet 让示例结果保持首次出现顺序。",
    r'''import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

public class Main {
    public static void main(String[] args) {
        List<String> requested = List.of("run", "test", "run", "format");
        Set<String> supported = Set.of("run", "format");
        System.out.println("runCount=" + Collections.frequency(requested, "run"));
        System.out.println("disjoint=" + Collections.disjoint(requested, supported));
        Set<String> common = new LinkedHashSet<>(requested);
        common.retainAll(supported);
        System.out.println("common=" + common);
        System.out.println("originalSize=" + requested.size());
    }
}''', "runCount=2\ndisjoint=false\ncommon=[run, format]\noriginalSize=4",
    ["retainAll 会修改接收者，不会返回一个新的交集集合。", "集合交集会去重，不能替代需要保留重复次数的多重集合算法。"],
    "判断请求中是否含任何 unsupported 能力。", "判断 supported 是否包含 requested 的全部元素。", "System.out.println(!supported.containsAll(requested)); // true")

add(120, "列表旋转与局部反转", "用 Collections.rotate、swap 和 reverse 实现轮换顺序。",
    "Collections.rotate、swap、reverse、列表修改", "能预测正负旋转方向，并仅反转指定区间。",
    "rotate 将元素循环移动，正数向右，负数向左，距离可以超过列表长度。swap 交换两个下标，reverse 原地反转顺序。把 subList 传给 reverse 可以只处理一个区间，但所有这些操作都要求列表支持 set，不能直接修改 List.of 的结果。",
    r'''import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        List<String> order = new ArrayList<>(List.of("A", "B", "C", "D"));
        Collections.rotate(order, 1);
        System.out.println("rotate=" + order);
        Collections.swap(order, 0, 3);
        System.out.println("swap=" + order);
        Collections.reverse(order.subList(1, 4));
        System.out.println("partialReverse=" + order);
    }
}''', "rotate=[D, A, B, C]\nswap=[C, A, B, D]\npartialReverse=[C, D, B, A]",
    ["这些方法原地修改列表，不返回一个新列表。", "传入不可修改的列表会失败，必要时先创建 ArrayList。"],
    "将初始 A、B、C、D 向左旋转一位。", "负距离向左移动。", "Collections.rotate(order, -1); // 对初始列表得到 [B, C, D, A]")


def emit():
    target = Path(r"D:\MyNewProjects\qfli_studio_core\tool\java_content\java_topics_collections.dart")
    quote = lambda value: json.dumps(value, ensure_ascii=False).replace("$", r"\$")
    lines = ["import 'java_topic.dart';", "", "/// Java 101..160: Unicode, collections, streams, Optional and practical algorithms.",
             "/// Every program is a standalone Java 17 Main.java with deterministic stdout.",
             "/// Only JDK APIs are used; no network, external packages or wall-clock input.",
             "const List<JavaTopic> javaCollectionTopics = <JavaTopic>["]
    for item in TOPICS:
        lines.extend(["  JavaTopic(", f"    id: {item['id']},"])
        for key in ("level", "title", "summary"):
            lines.append(f"    {key}: {quote(item[key])},")
        lines.append("    concepts: <String>[" + ", ".join(map(quote, item["concepts"])) + "],")
        for key in ("objective", "explain"):
            lines.append(f"    {key}: {quote(item[key])},")
        lines.append("    code: r'''" + item["code"] + "''',")
        lines.append("    output: " + quote(item["output"]) + ",")
        lines.append("    pitfalls: <String>[" + ", ".join(map(quote, item["pitfalls"])) + "],")
        lines.extend(["    tasks: <JavaTask>[", "      JavaTask("])
        for key in ("prompt", "hint", "answer"):
            lines.append(f"        {key}: {quote(item[key])},")
        lines.extend(["      ),", "    ],", "  ),"])
    lines.append("];")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(TOPICS)} topics: {target}")


if __name__ == "__main__":
    emit()
