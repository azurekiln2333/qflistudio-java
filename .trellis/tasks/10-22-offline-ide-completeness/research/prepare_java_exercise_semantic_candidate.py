"""Prepare review-only Java exercise scalars and explicitly UNRUN fixtures.

This script reads a pinned core commit and never writes core, its index, or any
product file. It runs no SDK/JDK/build/device commands. Outputs are confined to
this task's research directory. Java execution remains a separate owner gate.
"""

import ast
import copy
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import textwrap


RESEARCH = Path(__file__).resolve().parent
CORE = RESEARCH.parents[3].parent / "qfli_studio_core"
BASE = "2f9039a3ba95449679b17257b0313c1ee3644a2c"
INPUT_SHA256 = {
    "assets/content/tutorials.json": "5d1e6342519fcc646e8e63c724e3787dc4c8677279acc0fb8a0a0be9eb64192e",
    "assets/tutorials/java.json": "95be7d1144b651cd37555c8c4c4d8cd9132d7988233fd815111cfce128f72712",
    "assets/content/examples.json": "d0241afee654ec0da38a92861cf551765f92704939930ea84ffa92fd7375aec2",
    "tool/java_content/java_topics_collections.dart": "e3a031ed2a7f82fcbcf1bea6aa9c877e3f6092d37b73695bbe051870636ffbef",
    "tool/java_content/java_topics_io_time.dart": "3eb194e51a061012ef45fede375e1be96b0d77d85f7d41d3cb57e9aa5c7fb0a5",
    "tool/java_content/java_topics_language.dart": "a930f9f5b1b1be723e9767058b76907047c1f35a2e787b5169311aa558f70c51",
}
NEW_IDS = [112, 115, 130, 152, 187, 207, 220, 252, 273, 276, 277]
IDS = sorted([107, 161, *NEW_IDS])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(value):
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def code(value):
    return textwrap.dedent(value).strip("\n")


def unique_replace(source, old, new):
    require(old and source.count(old) == 1, "Missing/repeated exact anchor: " + repr(old[:100]))
    return source.replace(old, new, 1)


def method(source, signature, indent="    "):
    start = indent + signature
    require(source.count(start) == 1, "Missing/repeated method: " + signature)
    begin = source.index(start)
    closing = source.find("\n" + indent + "}", begin)
    require(closing >= 0, "Missing closing method brace: " + signature)
    return source[begin:closing + len(indent) + 2]


def replace_method(source, signature, replacement, steps, indent="    "):
    old = method(source, signature, indent)
    new = textwrap.indent(replacement, indent)
    steps.append({"operation": "unique-exact-replacement", "old": old, "new": new})
    return unique_replace(source, old, new)


def replace_exact(source, old, new, steps):
    steps.append({"operation": "unique-exact-replacement", "old": old, "new": new})
    return unique_replace(source, old, new)


def lessons(document, legacy):
    if legacy:
        rows = [row for chapter in document["chapters"] for row in chapter["lessons"]]
    else:
        rows = []
        for entry in document["entries"]:
            if entry["language"] == "java":
                require(len(entry["lessons"]) == 1, "Unexpected lesson count")
                row = entry["lessons"][0]
                rows.append({**row, "id": entry["id"], "tasks": row["exercises"]})
    require(len(rows) == 280, "Expected independently fixed 280-topic inventory")
    require({row["id"] for row in rows} == {f"java-tutorial-{n:03}" for n in range(1, 281)}, "Topic IDs drifted")
    require(all(len(row["tasks"]) == 1 for row in rows), "Expected one contextual task")
    return {int(row["id"].rsplit("-", 1)[1]): row for row in rows}


def task_refs(document, legacy):
    if legacy:
        return {int(row["id"].rsplit("-", 1)[1]): row["tasks"][0]
                for chapter in document["chapters"] for row in chapter["lessons"]}
    return {int(row["id"].rsplit("-", 1)[1]): row["lessons"][0]["exercises"][0]
            for row in document["entries"] if row["language"] == "java"}


DISTANCE = code('''
static int distance(String source, String target) {
    int[] previous = new int[target.length() + 1];
    for (int j = 0; j <= target.length(); j++) {
        previous[j] = 2 * j;
    }
    for (int i = 1; i <= source.length(); i++) {
        int[] current = new int[target.length() + 1];
        current[0] = 2 * i;
        for (int j = 1; j <= target.length(); j++) {
            int insert = current[j - 1] + 2;
            int delete = previous[j] + 2;
            int replace = previous[j - 1]
                    + (source.charAt(i - 1) == target.charAt(j - 1) ? 0 : 1);
            current[j] = Math.min(insert, Math.min(delete, replace));
        }
        previous = current;
    }
    return previous[target.length()];
}
''')

BRACKETS = code('''
static String check(String text) {
    Deque<Character> stack = new ArrayDeque<>();
    for (int i = 0; i < text.length(); i++) {
        char c = text.charAt(i);
        if (c == '(' || c == '[' || c == '{') {
            stack.push(c);
        } else if (c == ')' || c == ']' || c == '}') {
            if (stack.isEmpty()) {
                return "unexpected at " + i;
            }
            char open = stack.pop();
            if ((c == ')' && open != '(') || (c == ']' && open != '[')
                    || (c == '}' && open != '{')) {
                return "mismatch at " + i;
            }
        }
    }
    return stack.isEmpty() ? "ok" : "unclosed " + stack.size();
}
''')

CONFIG = code('''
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
''')

REGEX_MAIN = code('''
public static void main(String[] args) {
    Pattern pattern = Pattern.compile("(?<key>[a-z]+)=(?<value>[a-z0-9]+)");
    String text = "port=8080 host=localhost retries=3";
    Map<String, String> values = new LinkedHashMap<>();
    Matcher matcher = pattern.matcher(text);
    while (matcher.find()) {
        values.put(matcher.group("key"), matcher.group("value"));
    }
    int port = Integer.parseInt(values.get("port"));
    System.out.println("host=" + values.get("host"));
    System.out.println("port=" + port);
    System.out.println("count=" + values.size());
}
''')

WRONG_IV = code('''
byte[] wrongIv = iv.clone();
wrongIv[11] = 8;
Cipher wrongIvDecryptor = Cipher.getInstance("AES/GCM/NoPadding");
wrongIvDecryptor.init(Cipher.DECRYPT_MODE, new SecretKeySpec(key, "AES"),
        new GCMParameterSpec(128, wrongIv));
boolean wrongIvRejected = false;
try {
    wrongIvDecryptor.doFinal(sealed);
} catch (javax.crypto.AEADBadTagException error) {
    wrongIvRejected = true;
}
if (!wrongIvRejected) {
    throw new IllegalStateException("wrong IV accepted");
}
System.out.println("wrongIv=rejected");
''')

LITERAL_REPLACEMENT = code('''
String result = "1+1".replaceAll(Pattern.quote("1+1"), "2");
System.out.println(result);
String literalDollar = "1+1".replaceAll(Pattern.quote("1+1"),
        java.util.regex.Matcher.quoteReplacement("$2"));
System.out.println(literalDollar);
''')

TOP_K = code('''
static List<Integer> topK(int[] values, int k) {
    if (k <= 0) {
        return List.of();
    }
    PriorityQueue<Integer> heap = new PriorityQueue<>();
    for (int value : values) {
        if (heap.size() < k) {
            heap.add(value);
        } else if (value > heap.peek()) {
            heap.poll();
            heap.add(value);
        }
    }
    List<Integer> result = new ArrayList<>(heap);
    Collections.sort(result);
    return result;
}
''')

FIND_WITHOUT_COMPRESSION = code('''
int find(int value) {
    int root = value;
    while (parent[root] != root) {
        root = parent[root];
    }
    return root;
}
''')

TRIANGLE = code('''
public class Main {
    sealed interface Shape permits Circle, Square, Rect, Triangle {
    }

    record Circle(double radius) implements Shape {
    }

    record Square(double side) implements Shape {
    }

    record Rect(double width, double height) implements Shape {
    }

    record Triangle(double base, double height) implements Shape {
    }

    static String describe(Shape shape) {
        if (shape instanceof Circle circle) {
            return "circle r=" + circle.radius();
        }
        if (shape instanceof Square square) {
            return "square side=" + square.side();
        }
        if (shape instanceof Rect rect) {
            return "rect " + rect.width() + "x" + rect.height();
        }
        if (shape instanceof Triangle triangle) {
            return "triangle " + triangle.base() + "x" + triangle.height();
        }
        throw new IllegalStateException("unreachable");
    }

    public static void main(String[] args) {
        Shape[] shapes = {new Circle(2), new Square(3), new Rect(4, 5), new Triangle(6, 7)};
        for (Shape shape : shapes) {
            System.out.println(describe(shape));
        }
        System.out.println("sealed=" + Shape.class.isSealed());
        System.out.println("permitted=" + Shape.class.getPermittedSubclasses().length);
    }
}
''')


def solutions(original):
    encode = method(original[220]["code"], "static byte[] encode(").strip()
    encode = unique_replace(encode,
        "        try (DataOutputStream out = new DataOutputStream(buffer)) {\n",
        "        try (DataOutputStream out = new DataOutputStream(buffer)) {\n"
        "            out.writeInt(0x51464C49);\n            out.writeByte(1);\n")
    # Strip only the class-member indentation, preserving the complete methods.
    encode = textwrap.dedent("    " + encode)
    decode = method(original[220]["code"], "static Map<String, String> decode(")
    decode = unique_replace(decode,
        "        try (DataInputStream in = new DataInputStream(new ByteArrayInputStream(payload))) {\n",
        "        try (DataInputStream in = new DataInputStream(new ByteArrayInputStream(payload))) {\n"
        "            if (in.readInt() != 0x51464C49) {\n"
        "                throw new IOException(\"bad magic\");\n            }\n"
        "            if (in.readUnsignedByte() != 1) {\n"
        "                throw new IOException(\"unsupported version\");\n            }\n")
    decode = textwrap.dedent(decode)
    corruption = code('''
    static boolean corrupted(byte[] payload) {
        byte[] copy = payload.clone();
        try (DataInputStream in = new DataInputStream(new ByteArrayInputStream(payload))) {
            in.readInt();
            in.readUnsignedByte();
            int keyLength = in.readUnsignedByte();
            if (keyLength == 0) {
                throw new IOException("no record to corrupt");
            }
            in.skipNBytes(keyLength);
            int valueLength = in.readUnsignedShort();
            if (valueLength == 0) {
                throw new IOException("no value to corrupt");
            }
            int valueOffset = payload.length - in.available();
            copy[valueOffset] ^= 1;
        } catch (IOException error) {
            return true;
        }
        try {
            decode(copy);
            return false;
        } catch (IOException | RuntimeException error) {
            return true;
        }
    }
    ''')
    store = "\n\n".join([encode, decode, corruption])
    corrections = {
        107: {"prompt": "把 42 输出成宽度 5、左侧补零的字符串。"},
        112: {
            "prompt": "整体替换 main，使用命名分组收集给定文本中的字符串值，输出 host、整数 port 和字段数。",
            "hint": "value 要同时接收字母和数字；Map 改为 String 值，仅在读取 port 时 parseInt。复用原有导入。",
            "answer": REGEX_MAIN,
        },
        115: {
            "hint": "整体替换 distance；空串边界也要乘 2，相同字符的替换代价为 0。",
            "answer": DISTANCE,
        },
        130: {
            "hint": "整体替换 check，同时补全左括号、右括号和不匹配判断三个分支。",
            "answer": BRACKETS,
        },
        152: {
            "prompt": "在 Main 类中新增 intSettingOrZero(String key)：仅接受非空 ASCII 十进制非负整数；缺失、空串、空白、符号、非数字或 int 溢出统一返回 0。",
            "hint": "先用 [0-9]+ 排除空串、空白和符号，再在 flatMap 内捕获 parseInt 的 NumberFormatException，最后 orElse(0)。",
            "answer": CONFIG,
        },
        161: {"answer": 'Path sub = Files.createDirectories(dir.resolve("sub")); '
                'Path child = sub.resolve("note.txt"); '
                'Files.writeString(child, "练习", StandardCharsets.UTF_8); '
                'Files.delete(child); Files.delete(sub);'},
        187: {
            "prompt": "保留加密与成功解密使用的 iv[11] = 7 和原密文；在成功解密之后、原有篡改测试之前，插入仅用错误 IV（最后一字节为 8）解密原密文的测试。",
            "hint": "clone 原 IV，只修改克隆；用独立 Cipher 解密未篡改的 sealed，并单独捕获 AEADBadTagException。",
            "answer": WRONG_IV,
        },
        207: {
            "prompt": '把用户输入 "1+1" 用 replaceAll 字面替换成 "2"；再独立替换为字面量 "$2"，分别输出结果。',
            "hint": '替换串 "2" 没有特殊字符；字面量 "$2" 要用 java.util.regex.Matcher.quoteReplacement，避免把它解释为第 2 捕获组。',
            "answer": LITERAL_REPLACEMENT,
        },
        220: {
            "prompt": "整体替换 encode、decode 和 corrupted：记录前增加 4 字节魔数与 1 字节版本号；decode 先校验两者，保留每条 value 的 CRC 校验；corrupted 仍应篡改首条 value。",
            "hint": "先写/readInt 魔数 0x51464C49，再写/readUnsignedByte 版本 1；两项不符分别抛 IOException。不要继续按旧偏移篡改新头部。",
            "answer": store,
        },
        252: {
            "prompt": "新增 Triangle(double base, double height)，加入 permits、record、instanceof 分支和样例；保留末尾 throw，使完整程序能在 Java 17 编译。",
            "hint": "Java 17 不会把这个 instanceof 链作为保证返回的穷尽分支；删掉末尾 throw 是另一个预期编译失败的实验。",
            "answer": TRIANGLE,
        },
        273: {
            "prompt": "整体替换 topK：k<=0 返回空列表，未满 k 时直接入堆，满后仅当 value 大于堆顶才替换；结果仍升序。解释何时省去堆操作。",
            "hint": "先处理 k<=0 和初始填充，再读取 peek；候选替换时仍需 poll 后 add，相等或较小的值可直接跳过。",
            "answer": TOP_K,
        },
        276: {
            "hint": "保持原调用顺序：第一次 get a 在 put c 之前；containsB 的打印在 put d 之前；打印 accessA 时又访问一次 a。",
            "answer": "容量改为 3 后，原有输出依次为：\ncontainsA=true\ncontainsB=true\norder=[b, a, c]\naccessA=1\nafterEvict=[c, a, d]\n"
                      "put a、put b、get a 后顺序是 [b, a]；put c 后是 [b, a, c]，此时没有淘汰且 containsB 仍为 true。第二次 get a 后为 [b, c, a]；put d 才淘汰 b。若在 put d 后额外查询 containsKey(\"b\")，结果才是 false。",
        },
        277: {
            "prompt": "只移除 find 的路径压缩，保留按大小合并；依次 union(0,1)、union(1,2)、union(2,3)、union(3,4)、union(4,5)，给出 parent 数组和 find(5) 的向上跳转次数。",
            "hint": "整体替换 find 为只有找根循环的版本，union 保持不变；合并时参与比较的是根的 size，并非原始参数。",
            "answer": FIND_WITHOUT_COMPRESSION + "\n\n依次合并后的 parent 为 [0, 0, 0, 0, 0, 0]；find(5) 只沿 5 -> 0 跳转 1 次（循环体执行 1 次），根为 0。按大小合并仍在，不能仅靠移除路径压缩得到长链。",
        },
    }
    return corrections, {"encode": encode, "decode": decode, "corrupted": corruption}


def dart_literal(value):
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'").replace("$", "\\$").replace("\r", "\\r").replace("\n", "\\n").replace("\t", "\\t") + "'"


def dart_field(source, topic, field):
    marker = f"    id: {topic},"
    require(source.count(marker) == 1, "Missing/repeated topic anchor")
    begin = source.index(marker)
    end = source.find("\n  JavaTopic(", begin)
    if end < 0:
        end = len(source)
    block = source[begin:end]
    task = block.index("    tasks: <JavaTask>[")
    require(block[task:].count("JavaTask(") == 1, "Unexpected task count")
    matches = list(re.finditer(r"\b" + field + r":\s*", block[task:]))
    require(len(matches) == 1, "Missing/repeated task field")
    first = begin + task + matches[0].end()
    position = first
    last = first
    values = []
    token = re.compile(r"'(?:\\.|[^'\\])*'", re.S)
    while True:
        match = token.match(source, position)
        require(match is not None, "Unsupported task literal at " + source[position:position + 30])
        # Existing task literals use normal single-quoted Dart strings. Python
        # decodes the shared escapes after the Dart-only interpolation escape.
        values.append(ast.literal_eval(match[0].replace("\\$", "$")))
        last = match.end()
        position = last
        while position < len(source) and source[position].isspace():
            position += 1
        if source[position] in ",)":
            break
        require(source[position] == "'", "Unexpected task expression")
    return first, last, "".join(values)


def apply_spans(before, spans):
    position = 0
    parts = []
    untouched = []
    for begin, end, old, new in sorted(spans):
        require(begin >= position and before[begin:end] == old, "Overlapping/stale scalar anchor")
        untouched.append(before[position:begin])
        parts.extend([untouched[-1], new])
        position = end
    untouched.append(before[position:])
    parts.append(untouched[-1])
    after = "".join(parts)
    # Reset exact changed spans in memory, proving every other character is
    # byte-identical when strict UTF-8 is encoded again (including line ends).
    restored = []
    position = 0
    for i, (_, _, old, new) in enumerate(sorted(spans)):
        size = len(untouched[i])
        require(after[position:position + size] == untouched[i], "Untouched segment drift")
        restored.extend([after[position:position + size], old])
        position += size + len(new)
    restored.append(after[position:])
    require("".join(restored) == before, "Protected bytes changed")
    return after, sha("".join(untouched))


def patch_json(before, legacy, corrections):
    document = json.loads(before)
    expected = copy.deepcopy(document)
    refs = task_refs(expected, legacy)
    spans = []
    for topic, fields in corrections.items():
        for field, new in fields.items():
            old = refs[topic][field]
            require(old != new, "Unexpected already-corrected pinned baseline")
            old_token = json.dumps(old, ensure_ascii=False)
            new_token = json.dumps(new, ensure_ascii=False)
            require(before.count(old_token) == 1, "Missing/repeated JSON scalar")
            begin = before.index(old_token)
            spans.append((begin, begin + len(old_token), old_token, new_token))
            refs[topic][field] = new
    after, untouched = apply_spans(before, spans)
    require(json.loads(after) == expected, "JSON changes escaped approved scalar fields")
    restored = json.loads(after)
    restored_refs = task_refs(restored, legacy)
    originals = task_refs(document, legacy)
    for topic, fields in corrections.items():
        for field in fields:
            restored_refs[topic][field] = originals[topic][field]
    require(restored == document, "Protected decoded document drift")
    return after, {"changedFields": len(spans), "untouchedSegmentsSha256": untouched,
                   "protectedDocumentEqual": True, "protectedDocumentSha256": sha(canonical(document))}


def patch_dart(before, name, originals, corrections):
    spans = []
    for topic, fields in corrections.items():
        if author_file(topic) != name:
            continue
        for field, new in fields.items():
            begin, end, old = dart_field(before, topic, field)
            require(old == originals[topic]["tasks"][0][field], "Author/asset baseline mismatch")
            spans.append((begin, end, before[begin:end], dart_literal(new)))
    after, untouched = apply_spans(before, spans)
    for topic, fields in corrections.items():
        if author_file(topic) == name:
            for field, new in fields.items():
                require(dart_field(after, topic, field)[2] == new, "Dart literal round-trip mismatch")
    return after, {"changedFields": len(spans), "untouchedSegmentsSha256": untouched,
                   "allUntouchedByteSegmentsEqual": True}


def author_file(topic):
    suffix = "collections" if topic <= 160 else "io_time" if topic <= 220 else "language"
    return f"tool/java_content/java_topics_{suffix}.dart"


ASSERT_HELPER = code('''
static void require(boolean condition, String message) {
    if (!condition) {
        throw new AssertionError(message);
    }
}
''')


def fixtures(original, corrections, store_methods):
    cases = []

    def finish(topic, source, steps, checks, expected, *, suffix="", kind="positive-runtime", solution=None):
        if kind == "positive-runtime":
            source = unique_replace(source, "public class Main {", "public class Main {\n" + textwrap.indent(ASSERT_HELPER, "    ") + "\n")
            steps.append({"operation": "unique-exact-replacement", "old": "public class Main {", "new": "public class Main {\n" + textwrap.indent(ASSERT_HELPER, "    ") + "\n"})
        replay = original[topic]["code"]
        for step in steps:
            replay = unique_replace(replay, step["old"], step["new"])
        require(replay == source, "Fixture assembly replay mismatch")
        cases.append({"topic": topic, "caseId": f"java-exercise-{topic:03}{suffix}", "kind": kind,
                      "source": source + "\n", "steps": steps, "checks": checks,
                      "expectedStdout": expected, "solutionFragment": solution})

    def standard(topic, replacements, body, checks):
        source = original[topic]["code"]
        steps = []
        for signature, replacement, indent in replacements:
            source = replace_method(source, signature, replacement, steps, indent)
        main = "public static void main(String[] args) throws Exception {\n" + textwrap.indent(code(body), "    ") + f'\n    System.out.println("exercise{topic}=OK");\n' + "}"
        source = replace_method(source, "public static void main(", main, steps)
        finish(topic, source, steps, checks, f"exercise{topic}=OK\n")

    standard(107, [], '''
    String padded = String.format(Locale.ROOT, "%05d", 42);
    require(padded.equals("00042"), "left padding");
    ''', ["42 renders as exactly 00042, not right padding"])

    steps = []
    source = replace_method(original[112]["code"], "public static void main(", REGEX_MAIN, steps)
    anchor = '        System.out.println("host=" + values.get("host"));'
    source = replace_exact(source, anchor,
        '        require("localhost".equals(values.get("host")), "named host");\n'
        '        require(port == 8080 && values.size() == 3, "numeric port/string collector");\n' + anchor, steps)
    finish(112, source, steps, ["named host equals localhost", "port parses to 8080", "all three fields retained"],
           "host=localhost\nport=8080\ncount=3\n", solution=REGEX_MAIN)

    standard(115, [("static int distance(", DISTANCE, "    ")], '''
    require(distance("", "abc") == 6, "initial row");
    require(distance("abc", "") == 6, "initial column");
    require(distance("a", "b") == 1, "replacement cost");
    require(distance("abc", "abc") == 0, "equal cost");
    require(distance("a", "bc") == 3, "replacement and insertion");
    require(distance("kitten", "sitting") == 4, "two replacements and insertion");
    ''', ["empty boundaries cost 2 per character", "replacement costs 1", "mixed operations"])

    standard(130, [("static String check(", BRACKETS, "    ")], '''
    require(check("{}").equals("ok"), "curly pair");
    require(check("{[()]}").equals("ok"), "nested three bracket types");
    require(check("{]").equals("mismatch at 1"), "curly mismatch");
    require(check("(}").equals("mismatch at 1"), "closing curly mismatch");
    require(check("}").equals("unexpected at 0"), "unexpected curly");
    require(check("{").equals("unclosed 1"), "unclosed curly");
    require(check("(a[b]c)").equals("ok"), "old round/square behavior");
    ''', ["curly opening/closing/mismatch branches", "old round and square behavior"])

    source = original[152]["code"]
    steps = []
    source = replace_exact(source, "    static Optional<Integer> intSetting(String key) {",
                           textwrap.indent(CONFIG, "    ") + "\n\n    static Optional<Integer> intSetting(String key) {", steps)
    main = code('''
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
    ''')
    source = replace_method(source, "public static void main(", main, steps)
    finish(152, source, steps, ["missing/empty/alphabetic/overflow map to zero", "explicit whitespace/sign/ASCII policy", "valid and int max"], "exercise152=OK\n", solution=CONFIG)

    steps = []
    exercise161 = corrections[161]["answer"]
    instrumented = unique_replace(exercise161, 'Files.writeString(child, "练习", StandardCharsets.UTF_8);',
        'Files.writeString(child, "练习", StandardCharsets.UTF_8); '
        'require(Files.readString(child, StandardCharsets.UTF_8).equals("练习"), "written child");')
    instrumented = unique_replace(instrumented, "Files.delete(child);", "Files.delete(child); require(!Files.exists(child), \"child deleted first\");")
    # Construct with explicit indentation, rather than a context-free append.
    main = ("public static void main(String[] args) throws IOException {\n"
            "    Path dir = Files.createTempDirectory(\"qfli-exercise161-\");\n"
            "    try {\n" + textwrap.indent(instrumented, "        ") + "\n"
            "        require(!Files.exists(sub), \"sub deleted\");\n"
            "    } finally {\n        cleanup(dir);\n    }\n"
            "    require(!Files.exists(dir), \"root cleaned\");\n"
            "    System.out.println(\"exercise161=OK\");\n}")
    source = replace_method(original[161]["code"], "public static void main(", main, steps)
    finish(161, source, steps, ["child written/read before deletion", "file deleted before subdirectory", "owned root cleanup"], "exercise161=OK\n")

    steps = []
    source = original[187]["code"]
    anchor = '        System.out.println("plain=" + new String(decryptor.doFinal(sealed), StandardCharsets.UTF_8));'
    source = replace_exact(source, anchor,
        '        byte[] restored = decryptor.doFinal(sealed);\n'
        '        require(java.util.Arrays.equals(restored, plain), "same IV success");\n'
        '        System.out.println("plain=" + new String(restored, StandardCharsets.UTF_8));', steps)
    source = replace_exact(source, '        byte[] tampered = sealed.clone();',
        textwrap.indent(WRONG_IV, "        ") + '\n'
        '        require(iv[11] == 7 && wrongIv[11] == 8, "IV clone isolation");\n'
        '        byte[] tampered = sealed.clone();', steps)
    source = replace_exact(source, '            System.out.println("tampered=accepted");',
                           '            throw new AssertionError("tampered accepted");', steps)
    source = replace_exact(source, '        } catch (GeneralSecurityException error) {',
                           '        } catch (javax.crypto.AEADBadTagException error) {', steps)
    expected = original[187]["output"].replace("\ntampered=rejected", "\nwrongIv=rejected\ntampered=rejected") + "\n"
    finish(187, source, steps, ["same-IV exact plaintext", "unchanged ciphertext rejects different IV", "original IV unchanged", "independent ciphertext tamper rejects"], expected, solution=WRONG_IV)

    main207 = ("public static void main(String[] args) {\n" + textwrap.indent(LITERAL_REPLACEMENT, "    ") + '\n'
        '    require(result.equals("2"), "literal numeric replacement");\n'
        '    require(literalDollar.equals("$2"), "quoted replacement");\n'
        '    boolean rejected = false;\n    try {\n'
        '        "1+1".replaceAll(Pattern.quote("1+1"), "$2");\n'
        '    } catch (IndexOutOfBoundsException error) {\n        rejected = true;\n    }\n'
        '    require(rejected, "unquoted nonexistent group 2");\n}')
    steps = []
    source = replace_method(original[207]["code"], "public static void main(", main207, steps)
    finish(207, source, steps, ["literal replacement gives 2", "quoted dollar gives $2", "unquoted group 2 rejects"], "2\n$2\n", solution=LITERAL_REPLACEMENT)

    replacements220 = [("static byte[] encode(", store_methods["encode"], "    "),
                       ("static Map<String, String> decode(", store_methods["decode"], "    "),
                       ("static boolean corrupted(", store_methods["corrupted"], "    ")]
    source = original[220]["code"]
    steps = []
    for signature, replacement, indent in replacements220:
        source = replace_method(source, signature, replacement, steps, indent)
    extra = code('''
    static void expectIo(byte[] bytes, String message) throws IOException {
        try {
            decode(bytes);
            throw new AssertionError("accepted malformed payload: " + message);
        } catch (IOException error) {
            if (message != null) {
                require(message.equals(error.getMessage()), "wrong failure: " + error);
            } else {
                require(error instanceof java.io.EOFException, "truncated header must be EOF");
            }
        }
    }
    ''')
    source = replace_exact(source, "    static byte[] encode(", textwrap.indent(extra, "    ") + "\n\n    static byte[] encode(", steps)
    main220 = code('''
    public static void main(String[] args) throws IOException {
        Map<String, String> data = new LinkedHashMap<>();
        data.put("a", "xyz");
        data.put("theme", "dark");
        byte[] encoded = encode(data);
        require(decode(encoded).equals(data), "valid roundtrip");
        try (DataInputStream in = new DataInputStream(new ByteArrayInputStream(encoded))) {
            require(in.readInt() == 0x51464C49 && in.readUnsignedByte() == 1, "header bytes");
        }
        byte[] badMagic = encoded.clone();
        badMagic[0] ^= 1;
        expectIo(badMagic, "bad magic");
        byte[] badVersion = encoded.clone();
        badVersion[4] = 2;
        expectIo(badVersion, "unsupported version");
        for (int length = 0; length < 5; length++) {
            expectIo(java.util.Arrays.copyOf(encoded, length), null);
        }
        byte[] badCrc = encoded.clone();
        int firstValueOffset = 5 + 1 + 1 + 2;
        badCrc[firstValueOffset] ^= 1;
        expectIo(badCrc, "checksum mismatch");
        require(corrupted(encoded), "corruption helper still hits value");
        require(decode(encode(Map.of())).isEmpty(), "empty storage roundtrip");
        System.out.println("exercise220=OK");
    }
    ''')
    source = replace_method(source, "public static void main(", main220, steps)
    finish(220, source, steps, ["both header values validated", "all header truncations reject", "value CRC still rejects tampering", "valid and empty roundtrip"], "exercise220=OK\n")

    # A complete class is the exercise's structural replacement; assertions are
    # added through exact substitutions and recorded in the same replay log.
    steps = []
    source = replace_exact(original[252]["code"], original[252]["code"], TRIANGLE, steps)
    source = replace_exact(source, '        System.out.println("sealed=" + Shape.class.isSealed());',
        '        require(describe(new Triangle(6, 7)).equals("triangle 6.0x7.0"), "triangle dispatch");\n'
        '        require(Shape.class.getPermittedSubclasses().length == 4, "permits count");\n'
        '        require(describe(new Circle(2)).equals("circle r=2.0"), "old dispatch");\n'
        '        System.out.println("sealed=" + Shape.class.isSealed());', steps)
    finish(252, source, steps, ["four permitted types", "new triangle branch and old dispatch compile/run"],
        "circle r=2.0\nsquare side=3.0\nrect 4.0x5.0\ntriangle 6.0x7.0\nsealed=true\npermitted=4\n", solution=TRIANGLE)
    negative_steps = []
    negative = replace_exact(original[252]["code"], original[252]["code"], TRIANGLE, negative_steps)
    negative = replace_exact(negative, '        throw new IllegalStateException("unreachable");\n', "", negative_steps)
    finish(252, negative, negative_steps, ["Java 17 rejects missing return after instanceof chain"], None,
           suffix="-missing-return", kind="expected-compile-rejection", solution=TRIANGLE)

    source = original[273]["code"]
    steps = []
    source = replace_method(source, "static List<Integer> topK(", TOP_K, steps)
    reference = code('''
    static List<Integer> reference(int[] values, int k) {
        int[] sorted = values.clone();
        java.util.Arrays.sort(sorted);
        List<Integer> result = new ArrayList<>();
        for (int i = sorted.length - Math.min(Math.max(k, 0), sorted.length); i < sorted.length; i++) {
            result.add(sorted[i]);
        }
        return result;
    }
    ''')
    source = replace_exact(source, "    static List<Integer> topK(", textwrap.indent(reference, "    ") + "\n\n    static List<Integer> topK(", steps)
    main273 = code('''
    public static void main(String[] args) {
        require(topK(new int[] {}, 3).isEmpty(), "empty");
        require(topK(new int[] {1, 2}, 0).isEmpty(), "k zero");
        require(topK(new int[] {1, 2}, -1).isEmpty(), "k negative");
        require(topK(new int[] {7, 3, 9, 1, 9, 5, 8}, 3).equals(List.of(8, 9, 9)), "duplicates");
        require(topK(new int[] {2, 1}, 1).equals(List.of(2)), "k one");
        require(topK(new int[] {2, 1}, 5).equals(List.of(1, 2)), "k above length");
        for (int length = 0; length <= 20; length++) {
            int[] values = new int[length];
            for (int i = 0; i < length; i++) {
                values[i] = (i * 7 + length) % 11 - 5;
            }
            for (int k = -1; k <= length + 2; k++) {
                require(topK(values, k).equals(reference(values, k)), "sorted reference n=" + length + " k=" + k);
            }
        }
        System.out.println("exercise273=OK");
    }
    ''')
    source = replace_method(source, "public static void main(", main273, steps)
    finish(273, source, steps, ["empty/k<=0 initialization", "k1/k>n/duplicates", "bounded deterministic sorted-reference comparison"], "exercise273=OK\n", solution=TOP_K)

    steps = []
    source = replace_exact(original[276]["code"], "new LruCache<>(2)", "new LruCache<>(3)", steps)
    source = replace_exact(source, '        System.out.println("containsA=" + cache.containsKey("a"));',
        '        require(cache.keySet().toString().equals("[b, a, c]"), "pre-eviction order");\n'
        '        require(cache.containsKey("b"), "b exists at original print");\n'
        '        System.out.println("containsA=" + cache.containsKey("a"));', steps)
    source = replace_exact(source, '        cache.put("d", 4);',
        '        require(cache.keySet().toString().equals("[b, c, a]"), "second get a order");\n'
        '        cache.put("d", 4);\n'
        '        require(!cache.containsKey("b"), "b evicted only after d");\n'
        '        require(cache.keySet().toString().equals("[c, a, d]"), "post-eviction order");', steps)
    finish(276, source, steps, ["containsB true at original print", "second get affects order", "b evicted on d"],
           "containsA=true\ncontainsB=true\norder=[b, a, c]\naccessA=1\nafterEvict=[c, a, d]\n")

    source = original[277]["code"]
    steps = []
    source = replace_method(source, "int find(", FIND_WITHOUT_COMPRESSION, steps, "        ")
    hops = code('''
    static int hops(UnionFind sets, int value) {
        int count = 0;
        while (sets.parent[value] != value) {
            value = sets.parent[value];
            count++;
        }
        return count;
    }
    ''')
    source = replace_exact(source, "    public static void main(", textwrap.indent(hops, "    ") + "\n\n    public static void main(", steps)
    main277 = code('''
    public static void main(String[] args) {
        UnionFind sets = new UnionFind(6);
        for (int i = 0; i < 5; i++) {
            sets.union(i, i + 1);
        }
        require(java.util.Arrays.equals(sets.parent, new int[] {0, 0, 0, 0, 0, 0}), "union by size creates star");
        require(hops(sets, 5) == 1 && sets.find(5) == 0, "one parent jump");
        UnionFind balanced = new UnionFind(8);
        balanced.union(0, 1);
        balanced.union(2, 3);
        balanced.union(4, 5);
        balanced.union(6, 7);
        balanced.union(0, 2);
        balanced.union(4, 6);
        balanced.union(0, 4);
        require(hops(balanced, 7) == 3, "different balanced merge schedule");
        require(balanced.find(7) == 0 && hops(balanced, 7) == 3, "compression actually removed");
        System.out.println("exercise277=OK");
    }
    ''')
    source = replace_method(source, "public static void main(", main277, steps)
    finish(277, source, steps, ["sequential union-by-size gives exact star parent array", "find5 one jump", "separate balanced merge depth remains three without compression"], "exercise277=OK\n", solution=FIND_WITHOUT_COMPRESSION)
    return cases


def verify_unified_patch(before, after, lines):
    """Apply generated hunks only in memory; reject malformed review artifacts."""
    old = before.splitlines(True)
    result = []
    cursor = 0
    i = 2
    while i < len(lines):
        match = re.fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n", lines[i])
        require(match is not None, "Malformed patch hunk")
        begin = int(match[1]) - 1
        require(begin >= cursor, "Overlapping patch hunk")
        result.extend(old[cursor:begin])
        cursor = begin
        old_count = new_count = 0
        i += 1
        while i < len(lines) and not lines[i].startswith("@@"):
            line = lines[i]
            require(line[0] in " +-", "Unexpected patch line")
            if line[0] in " -":
                require(cursor < len(old) and old[cursor] == line[1:], "Patch context mismatch")
                cursor += 1
                old_count += 1
            if line[0] in " +":
                result.append(line[1:])
                new_count += 1
            i += 1
        require(old_count == int(match[2] or 1) and new_count == int(match[4] or 1), "Patch hunk count mismatch")
    result.extend(old[cursor:])
    require("".join(result) == after, "Patch replay differs from scalar candidate")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=CORE, text=True).strip()
    require(head == BASE, "Core HEAD drifted; review/rebase must be explicit")
    index_path = subprocess.check_output(["git", "rev-parse", "--git-path", "index"], cwd=CORE, text=True).strip()
    index = CORE / index_path
    index_before = sha(index.read_bytes())
    worktree_before = {name: sha((CORE / name).read_bytes()) for name in INPUT_SHA256}
    inputs = {name: subprocess.check_output(["git", "show", f"{BASE}:{name}"], cwd=CORE) for name in INPUT_SHA256}
    for name, expected in INPUT_SHA256.items():
        require(sha(inputs[name]) == expected, "Pinned input hash mismatch: " + name)
    legacy = json.loads(inputs["assets/tutorials/java.json"])
    original = lessons(legacy, True)
    aggregate = lessons(json.loads(inputs["assets/content/tutorials.json"]), False)
    require(all(original[n]["tasks"] == aggregate[n]["tasks"] and original[n]["code"] == aggregate[n]["code"]
                and original[n]["output"] == aggregate[n]["output"] and original[n]["inputFixtures"] == aggregate[n]["inputFixtures"]
                for n in range(1, 281)), "Original 280 Java mirrors differ")
    corrections, store_methods = solutions(original)
    require(sorted(corrections) == IDS, "Correction inventory drift")
    correction_records = []
    for topic, fields in corrections.items():
        task = original[topic]["tasks"][0]
        updated = {**task, **fields}
        require(all(isinstance(v, str) and v.strip() for v in updated.values()), "Empty corrected scalar")
        correction_records.append({
            "topicId": f"java-tutorial-{topic:03}", "taskIndex": 0,
            "preservedPriorCorrection": topic in [107, 161],
            "authorFile": author_file(topic), "originalPrimarySourceSha256": sha(original[topic]["code"]),
            "originalOutputSha256": sha(original[topic]["output"]),
            "originalFixturesSha256": sha(canonical(original[topic]["inputFixtures"])),
            "originalTaskSha256": sha(canonical(task)), "correctedTaskSha256": sha(canonical(updated)),
            "originalTask": task, "correctedTask": updated,
            "changedFields": {field: {"old": task[field], "new": new,
                "oldSha256": sha(task[field]), "newSha256": sha(new)} for field, new in fields.items()},
            "answerClassification": "predicted-output-and-explanation" if topic == 276 else
                "contextual-code-and-explanation" if topic == 277 else
                "complete-program-replacement" if topic == 252 else "contextual-code",
        })
    planned = {}
    evidence = {}
    patches = []
    for name, raw in inputs.items():
        before = raw.decode("utf-8")
        if name == "assets/content/examples.json":
            continue
        if name.endswith(".json"):
            after, proof = patch_json(before, name == "assets/tutorials/java.json", corrections)
        else:
            after, proof = patch_dart(before, name, original, corrections)
        planned[name] = after.encode("utf-8")
        proof.update({"beforeSha256": sha(raw), "candidateSha256": sha(planned[name]),
                      "beforeBytes": len(raw), "candidateBytes": len(planned[name])})
        evidence[name] = proof
        lines = list(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                     fromfile="a/" + name, tofile="b/" + name))
        verify_unified_patch(before, after, lines)
        patches.extend(lines)
    candidate_legacy = lessons(json.loads(planned["assets/tutorials/java.json"]), True)
    candidate_aggregate = lessons(json.loads(planned["assets/content/tutorials.json"]), False)
    require(all(candidate_legacy[n]["tasks"] == candidate_aggregate[n]["tasks"] for n in range(1, 281)), "Candidate task mirror mismatch")
    for name in [n for n in planned if n.endswith(".dart")]:
        source = planned[name].decode("utf-8")
        for topic in IDS:
            if author_file(topic) == name:
                for field in ["prompt", "hint", "answer"]:
                    require(dart_field(source, topic, field)[2] == candidate_legacy[topic]["tasks"][0][field], "Candidate author/mirror mismatch")
    cases = fixtures(original, corrections, store_methods)
    require(len(cases) == 14 and {c["topic"] for c in cases} == set(IDS), "Fixture inventory incomplete")
    fixture_root = RESEARCH / "java-exercise-semantic-cases"
    fixture_manifest = {"schemaVersion": 1, "baseHead": BASE, "executionStatus": "UNRUN",
        "hostGatePassed": False, "ohosGatePassed": False,
        "expectedPositiveCases": 13, "expectedCompileNegativeCases": 1,
        "requiredExecution": {"javaMajor": 17, "javacMajor": 17,
            "compileFlags": ["--release", "17", "-encoding", "UTF-8", "-proc:none"],
            "runtimeAssertions": "Explicit require throws; Java -ea is not required",
            "stdoutComparison": "Exact UTF-8 after CRLF-to-LF normalization only",
            "hostDoesNotEstablishOhos": True, "boundedProcessesAndConfirmedCleanupRequired": True}, "cases": []}
    for case in cases:
        topic = case["topic"]
        row = next(row for row in correction_records if row["topicId"] == f"java-tutorial-{topic:03}")
        folder = fixture_root / case["caseId"]
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / "Main.java"
        target.write_bytes(case["source"].encode("utf-8"))
        require(target.read_bytes() == case["source"].encode("utf-8"), "Fixture write mismatch")
        fragment = case["solutionFragment"]
        if fragment is not None:
            require(row["correctedTask"]["answer"].count(fragment) == 1, "Fixture solution is not bound to answer")
        fixture_manifest["cases"].append({
            "caseId": case["caseId"], "topicId": row["topicId"], "taskIndex": 0,
            "kind": case["kind"], "executionStatus": "UNRUN", "actualCompileExit": None,
            "actualRuntimeExit": None, "actualStdout": None, "actualStderr": None,
            "source": str(target.relative_to(RESEARCH)).replace("\\", "/"),
            "sourceSha256": sha(case["source"]), "originalPrimarySourceSha256": row["originalPrimarySourceSha256"],
            "originalTaskSha256": row["originalTaskSha256"], "correctedTaskSha256": row["correctedTaskSha256"],
            "correctedFieldSha256": {key: sha(value) for key, value in row["correctedTask"].items()},
            "solutionFragmentSha256": sha(fragment) if fragment is not None else None,
            "assembly": case["steps"], "assertions": case["checks"],
            "expectedCompileExit": "nonzero" if case["kind"] == "expected-compile-rejection" else 0,
            "expectedCompilerCode": "compiler.err.missing.ret.stmt" if case["kind"] == "expected-compile-rejection" else None,
            "compilerDiagnosticMode": "javac -XDrawDiagnostics for stable diagnostic code" if case["kind"] == "expected-compile-rejection" else None,
            "expectedRuntimeExit": None if case["kind"] == "expected-compile-rejection" else 0,
            "expectedStdout": case["expectedStdout"],
            "runtimeExecutionAllowed": case["kind"] != "expected-compile-rejection",
        })
    patch_bytes = "".join(patches).encode("utf-8")
    patch_name = "java-exercise-semantic-candidate.patch"
    (RESEARCH / patch_name).write_bytes(patch_bytes)
    fixture_data = json.dumps(fixture_manifest, ensure_ascii=False, indent=2) + "\n"
    (fixture_root / "manifest.json").write_text(fixture_data, encoding="utf-8", newline="\n")
    corrections_data = {"schemaVersion": 1, "baseHead": BASE,
        "scope": "13 Java exercise tasks: 11 semantic corrections plus preserved 107/161; author and two tutorial mirrors only",
        "status": "REVIEW_ONLY_UNRUN", "newCorrectionIds": NEW_IDS, "preservedCorrectionIds": [107, 161],
        "originalInputsSha256": INPUT_SHA256, "corrections": correction_records}
    corrections_name = "java-exercise-semantic-corrections-20261024.json"
    (RESEARCH / corrections_name).write_text(json.dumps(corrections_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=CORE, text=True).strip() == BASE, "Core HEAD changed during preparation")
    require(sha(index.read_bytes()) == index_before, "Core index changed concurrently; rerun in stable review window")
    require(all(sha((CORE / name).read_bytes()) == digest for name, digest in worktree_before.items()), "Observed core inputs changed concurrently")
    # Negative data controls: absent/repeated anchors must fail, never guess.
    for sample in ["", "anchor anchor"]:
        try:
            unique_replace(sample, "anchor", "replacement")
        except ValueError:
            pass
        else:
            raise AssertionError("Missing/repeated anchor was accepted")
    manifest = {"schemaVersion": 1, "baseHead": BASE, "reviewOnly": True,
        "patch": patch_name, "patchSha256": sha(patch_bytes), "patchBytes": len(patch_bytes),
        "corrections": corrections_name, "correctionsSha256": sha((RESEARCH / corrections_name).read_bytes()),
        "fixtureManifest": "java-exercise-semantic-cases/manifest.json", "fixtureManifestSha256": sha(fixture_data),
        "files": evidence, "coreIndexSha256": index_before, "coreIndexUntouched": True,
        "coreObservedInputWorktreeUntouched": True, "coreWorktreeInputSha256": worktree_before,
        "primaryProgramsOutputsInputFixturesAndAllOtherDocumentDataPreserved": True,
        "exampleAssetUnchangedSha256": INPUT_SHA256["assets/content/examples.json"],
        "all280ExerciseMirrorsEqual": True, "candidateAuthorFieldsMatchBothMirrors": True,
        "patchReplayedInMemory": True, "missingAndRepeatedAnchorControlsPassed": True,
        "fixtureAssemblyReplayedInMemory": True, "positiveFixtures": 13, "compileNegativeFixtures": 1,
        "javaCompilation": "UNRUN", "javaExecution": "UNRUN", "dartAnalysis": "UNRUN",
        "ohosExecution": "UNRUN", "scopeLimit": "No host/OHOS pass or all-280-exercise semantic proof is claimed"}
    (RESEARCH / "java-exercise-semantic-candidate.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({key: manifest[key] for key in ["baseHead", "patchSha256", "patchBytes", "positiveFixtures", "compileNegativeFixtures", "javaCompilation", "javaExecution", "ohosExecution"]}, indent=2))


if __name__ == "__main__":
    main()
