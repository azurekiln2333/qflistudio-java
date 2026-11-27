#!/usr/bin/env python3
"""Author batch G (IDs 167,168,169,170,172,173,177,178,179,182).

Pure Python, standard library only. No JDK, no build, no device.
Reads the authoritative remaining-contexts snapshot, applies declared exact
assembly operations to each recorded primary source, writes complete Java 17
programs plus a manifest. It does NOT compile or run anything.

Run:
    python build_batch_g.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TASK_RESEARCH = os.path.dirname(HERE)
INVENTORY = os.path.join(TASK_RESEARCH, "java-exercise-remaining-contexts-20261024.json")
CORE = "D:/MyNewProjects/qfli_studio_core"

ASSIGNED = ["167", "168", "169", "170", "172", "173", "177", "178", "179", "182"]

CORE_FILES = {
    "legacy": CORE + "/assets/tutorials/java.json",
    "aggregate": CORE + "/assets/content/tutorials.json",
    "java_topics.dart": CORE + "/tool/java_content/java_topics.dart",
    "java_topics_collections.dart": CORE + "/tool/java_content/java_topics_collections.dart",
    "java_topics_io_time.dart": CORE + "/tool/java_content/java_topics_io_time.dart",
    "java_topics_language.dart": CORE + "/tool/java_content/java_topics_language.dart",
}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


HELPER = (
    "    static void require(boolean condition, String message) {\n"
    "        if (!condition) {\n"
    "            throw new AssertionError(message);\n"
    "        }\n"
    "    }\n\n"
)

CLASS_ANCHOR = "public class Main {\n"


def rep(old, new):
    return {"operation": "unique-exact-replacement", "old": old, "new": new}


CASE_167 = {
    "answerForm": "statement",
    "ops": [
        rep(
            "import java.io.IOException;\n",
            "import java.io.IOException;\nimport java.util.Map;\nimport java.util.TreeMap;\n",
        ),
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            '            System.out.println("blankKept=" + Files.readAllLines(blank).size());\n',
            '            System.out.println("blankKept=" + Files.readAllLines(blank).size());\n'
            '            Map<String, Long> counts = new TreeMap<>(); for (String line : lines) { '
            'counts.merge(line.split(" ")[0], 1L, Long::sum); } '
            'counts.forEach((k, v) -> System.out.println(k + "=" + v));\n'
            '            require(counts.get("ERROR") == 1L && counts.get("INFO") == 1L '
            '&& counts.get("WARN") == 1L, "exercise167 each level appears once");\n'
            '            require(counts.keySet().toString().equals("[ERROR, INFO, WARN]"), '
            '"exercise167 the TreeMap keys print in level order");\n'
            '            List<String> withBlank = List.of("INFO a", "", "INFO b");\n'
            "            Map<String, Long> blankCounts = new TreeMap<>();\n"
            '            for (String line : withBlank) { blankCounts.merge(line.split(" ")[0], 1L, Long::sum); }\n'
            '            require(blankCounts.get("") == 1L && blankCounts.get("INFO") == 2L, '
            '"exercise167 a blank line yields the empty first token");\n'
            '            require(blankCounts.keySet().toString().equals("[, INFO]"), '
            '"exercise167 the empty key sorts before INFO");\n',
        ),
    ],
    "assertions": [
        "Each of ERROR, INFO and WARN appears exactly once in the read log.",
        "The TreeMap keys come out as ERROR, INFO, WARN, so the output is level-ordered.",
        "A blank line yields the empty first token and counts once.",
        "The empty key sorts before INFO, so blank lines do not crash the split.",
    ],
    "expectedStdout": (
        "lines=3\n"
        "1: INFO start\n"
        "2: WARN slow\n"
        "3: ERROR disk full\n"
        "errors=1\n"
        "blankKept=3\n"
        "ERROR=1\n"
        "INFO=1\n"
        "WARN=1\n"
    ),
    "decisions": [
        "The case adds the Map and TreeMap imports the recorded answer needs.",
        "A separate blank-line fixture defines the first-token behavior instead of editing the read log.",
        "Editing the read log would move the legacy lines lines=3 and errors=1, so it is avoided.",
    ],
    "wordingRepairs": [],
}

CASE_168 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            "            long copied = 0;\n",
            "            long copied = 0;\n            int reads = 0;\n",
        ),
        rep(
            "                byte[] buffer = new byte[8192];\n",
            "                byte[] buffer = new byte[4];\n",
        ),
        rep(
            "                    copied += read;\n",
            "                    copied += read;\n                    reads++;\n",
        ),
        rep(
            '            System.out.println("bufferUnused=" + (copied < 8192));\n',
            '            System.out.println("bufferUnused=" + (copied < 8192));\n'
            '            require(copied == 32, "exercise168 the copied byte count stays at 32");\n'
            '            require(reads == 8, '
            '"exercise168 a 4-byte buffer needs exactly 8 full reads for 32 bytes");\n'
            '            require(Files.readString(target, StandardCharsets.UTF_8)'
            '.equals("分块复制 8KB 缓冲区示例"), "exercise168 the target content is unchanged");\n',
        ),
    ],
    "assertions": [
        "The source text is 32 UTF-8 bytes, so copied stays at 32 after the buffer shrinks to 4 bytes.",
        "A 4-byte buffer reads exactly 8 full chunks for this 32-byte fixture, so the loop count rises from 1 to 8.",
        "No byte is lost because each read length is written, not the whole buffer.",
        "The read count of 8 holds for this declared regular-file fixture only, not for any InputStream.",
    ],
    "expectedStdout": (
        "copied=32\n"
        "content=分块复制 8KB 缓冲区示例\n"
        "sizeMatch=true\n"
        "bufferUnused=true\n"
    ),
    "decisions": [
        "The raw answer mixes prose with one statement, so the corrected answer keeps only the statement.",
        "The read counter is declared before the inner try so the assertion can see it.",
        "The legacy bufferUnused line is unchanged because 32 is still below 8192.",
    ],
    "candidateTaskRepairs": {
        "answer": "byte[] buffer = new byte[4];",
        "changedFields": ["answer"],
        "reason": "The raw answer appends an explanation to the statement, so it is not a compilable fragment.",
    },
    "wordingRepairs": [
        "原答案把说明句混进代码。原答案不能直接编译。候选答案只保留赋值语句。缓冲区改为 4 字节。补充读取次数断言。断言只针对本批 32 字节文件。",
    ],
}

CASE_169 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            "                writer.writeLong(1_700_000_000_000L);\n",
            "                writer.writeLong(1_700_000_000_000L);\n"
            '                writer.seek(0); '
            'writer.write("HEADER:0002".getBytes(StandardCharsets.US_ASCII));\n',
        ),
        rep(
            '                System.out.println("sequence="\n'
            "                        + new String(sequence, StandardCharsets.US_ASCII));\n"
            "            }\n",
            '                System.out.println("sequence="\n'
            "                        + new String(sequence, StandardCharsets.US_ASCII));\n"
            "            }\n"
            '            try (RandomAccessFile verify = new RandomAccessFile(file.toFile(), "r")) {\n'
            "                byte[] head = new byte[11];\n"
            "                verify.readFully(head);\n"
            "                require(new String(head, StandardCharsets.US_ASCII)"
            '.equals("HEADER:0002"), "exercise169 the rewritten header reads back");\n'
            '                require(verify.readInt() == 42, '
            '"exercise169 the original int is unchanged");\n'
            '                require(verify.readLong() == 1_700_000_000_000L, '
            '"exercise169 the original long is unchanged");\n'
            '                require(verify.length() == 23, '
            '"exercise169 the file length stays at 23 bytes");\n'
            "            }\n",
        ),
    ],
    "assertions": [
        "The header reads back as HEADER:0002 after the in-place rewrite.",
        "The new header has the same 11 ASCII bytes, so the int and long keep their offsets.",
        "The int is still 42 and the long is still 1700000000000.",
        "The file length stays 23 bytes because no byte is added or removed.",
    ],
    "expectedStdout": (
        "header=HEADER:0002\n"
        "number=42\n"
        "stamp=1700000000000\n"
        "length=23\n"
        "sequence=0002\n"
    ),
    "decisions": [
        "The rewrite runs inside the writer try so the seek and write hit the open rw handle.",
        "The verify block reopens the file read-only, so the assertions do not disturb the reader cursor.",
        "The legacy sequence line now shows 0002 because it reads header offsets 7 to 10.",
    ],
    "wordingRepairs": [],
}

CASE_170 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            '        System.out.println("hasRemaining=" + buffer.hasRemaining());\n',
            '        System.out.println("hasRemaining=" + buffer.hasRemaining());\n'
            "        ByteBuffer observed = ByteBuffer.allocate(3);\n"
            "        observed.put((byte) 'A').put((byte) 'B').put((byte) 'C');\n"
            "        observed.flip();\n"
            '        System.out.println((char) observed.get() + " remaining=" + observed.remaining()); '
            'System.out.println((char) observed.get() + " remaining=" + observed.remaining()); '
            'System.out.println((char) observed.get() + " remaining=" + observed.remaining());\n'
            '        require(observed.remaining() == 0, '
            '"exercise170 remaining reaches 0 after the third get");\n'
            '        require(!observed.hasRemaining(), '
            '"exercise170 hasRemaining is false when the buffer is empty");\n'
            "        try {\n"
            "            observed.get();\n"
            '            throw new AssertionError("exercise170 an extra get after empty must throw");\n'
            "        } catch (java.nio.BufferUnderflowException expected) {\n"
            '            System.out.println("underflow=true");\n'
            "        }\n",
        ),
    ],
    "assertions": [
        "The three gets return A, B and C in order.",
        "remaining is 2 after the first get, 1 after the second and 0 after the third.",
        "A fourth get on the empty buffer throws BufferUnderflowException.",
        "The underflow is exercised in a labelled negative case, not in the positive path.",
    ],
    "expectedStdout": (
        "capacity=16\n"
        "afterPut=3/16\n"
        "afterFlip=0/3\n"
        "first=A\n"
        "remaining=2\n"
        "afterCompact=2/16\n"
        "afterClear=0/16\n"
        "hasRemaining=true\n"
        "A remaining=2\n"
        "B remaining=1\n"
        "C remaining=0\n"
        "underflow=true\n"
    ),
    "decisions": [
        "The primary buffer has only two bytes left after the legacy first get, so the raw answer would underflow early.",
        "The corrected answer observes remaining per read on a fresh three-byte buffer instead of reusing the consumed one.",
        "The legacy four-step trace is untouched, so every legacy line keeps its predicted value.",
        "The underflow is asserted in a separate labelled block so the positive path stays clean.",
    ],
    "candidateTaskRepairs": {
        "answer": 'System.out.println((char) observed.get() + " remaining=" + observed.remaining()); '
        'System.out.println((char) observed.get() + " remaining=" + observed.remaining()); '
        'System.out.println((char) observed.get() + " remaining=" + observed.remaining());',
        "changedFields": ["answer"],
        "reason": "The raw answer prints remaining once at the end and would underflow on the consumed primary buffer.",
    },
    "wordingRepairs": [
        "原答案只在末尾打印一次 remaining。原答案在已读过的缓冲上会越界。候选答案每次读取后打印剩余量。候选答案改用新的三字节缓冲。越界单独放在带标签的负例。原有四步输出保持不变。",
    ],
}

CASE_172 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            "            ByteBuffer payload = ByteBuffer.allocate(24).order(ByteOrder.BIG_ENDIAN);\n"
            "            payload.putInt(1).putInt(10);\n"
            "            payload.putInt(2).putInt(20);\n"
            "            payload.putInt(3).putInt(30);\n",
            "            ByteBuffer payload = ByteBuffer.allocate(36).order(ByteOrder.BIG_ENDIAN);\n"
            "            payload.putInt(1).putInt(10).putInt(1 ^ 10);\n"
            "            payload.putInt(2).putInt(20).putInt(2 ^ 20);\n"
            "            payload.putInt(3).putInt(30).putInt(3 ^ 30);\n",
        ),
        rep(
            "            int sum = 0;\n"
            "            while (mapped.remaining() >= 8) {\n"
            "                int id = mapped.getInt();\n"
            "                int value = mapped.getInt();\n"
            "                sum += value;\n"
            '                System.out.println("id=" + id + " value=" + value);\n'
            "            }\n",
            "            int sum = 0;\n"
            "            while (mapped.remaining() >= 12) {\n"
            "                int id = mapped.getInt(); int value = mapped.getInt(); "
            "int checksum = mapped.getInt();\n"
            '                require(checksum == (id ^ value), '
            '"exercise172 the checksum equals id ^ value");\n'
            "                sum += value;\n"
            '                System.out.println("id=" + id + " value=" + value);\n'
            "            }\n"
            '            require(mapped.remaining() == 0, '
            '"exercise172 the three record bytes are fully consumed");\n'
            '            require(sum == 60, "exercise172 the three values sum to 60");\n',
        ),
        rep(
            '            System.out.println("readOnly=" + mapped.isReadOnly());\n',
            '            System.out.println("readOnly=" + mapped.isReadOnly());\n'
            "            ByteBuffer truncated = ByteBuffer.allocate(8).order(ByteOrder.BIG_ENDIAN);\n"
            "            truncated.putInt(9).putInt(90);\n"
            "            truncated.flip();\n"
            "            int records = 0;\n"
            "            while (truncated.remaining() >= 12) { truncated.getInt(); "
            "truncated.getInt(); truncated.getInt(); records++; }\n"
            '            require(records == 0, '
            '"exercise172 the 12-byte guard rejects a truncated 8-byte record");\n',
        ),
    ],
    "assertions": [
        "Each record is 12 bytes: id, value and the checksum id ^ value.",
        "The reader consumes all three int per record, so the payload ends exactly at 0 remaining.",
        "The three values are still 10, 20 and 30, and the sum is 60.",
        "A truncated 8-byte tail is rejected because the guard requires 12 remaining bytes.",
    ],
    "expectedStdout": (
        "id=1 value=10\n"
        "id=2 value=20\n"
        "id=3 value=30\n"
        "sum=60\n"
        "capacity=36\n"
        "readOnly=true\n"
    ),
    "decisions": [
        "The raw answer is prose, so the corrected answer keeps only the three reader statements.",
        "The checksum write is part of the payload assembly, and the checksum read is part of the answer.",
        "The guard widens from 8 to 12 so a partial record cannot be half-read.",
        "capacity rises from 24 to 36 because each of the three records gains one int.",
    ],
    "candidateTaskRepairs": {
        "answer": "int id = mapped.getInt(); int value = mapped.getInt(); int checksum = mapped.getInt();",
        "changedFields": ["answer"],
        "reason": "The raw answer is a prose description of both the writer and the reader, so it has no compilable fragment.",
    },
    "wordingRepairs": [
        "原答案用说明句描述写入与读取。原答案没有可直接编译的片段。候选答案只保留三条读取语句。写入端补上校验位。读取端略过第三个 int。守卫从 8 字节改为 12 字节。",
    ],
}

CASE_173 = {
    "answerForm": "statement",
    "ops": [
        rep(
            "import java.io.DataOutputStream;\n",
            "import java.io.DataOutputStream;\nimport java.nio.charset.StandardCharsets;\n",
        ),
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            '            out.writeUTF("日志");\n',
            '            byte[] nameBytes = "日志".getBytes(StandardCharsets.UTF_8);\n'
            "            out.writeInt(nameBytes.length);\n"
            "            out.write(nameBytes);\n",
        ),
        rep(
            '            System.out.println("label=" + in.readUTF());\n',
            "            int length = in.readInt(); byte[] raw = new byte[length]; "
            "in.readFully(raw); String name = new String(raw, StandardCharsets.UTF_8);\n"
            '            System.out.println("label=" + name);\n',
        ),
        rep(
            '            System.out.println("left=" + in.available());\n'
            "        }\n"
            "    }\n",
            '            System.out.println("left=" + in.available());\n'
            "        }\n"
            '        String big = "a".repeat(70_000);\n'
            "        ByteArrayOutputStream bigBytes = new ByteArrayOutputStream();\n"
            "        try (DataOutputStream bigOut = new DataOutputStream(bigBytes)) {\n"
            "            byte[] bigRaw = big.getBytes(StandardCharsets.UTF_8);\n"
            "            bigOut.writeInt(bigRaw.length);\n"
            "            bigOut.write(bigRaw);\n"
            "        }\n"
            "        try (DataInputStream bigIn = new DataInputStream("
            "new ByteArrayInputStream(bigBytes.toByteArray()))) {\n"
            "            int bigLength = bigIn.readInt();\n"
            "            byte[] bigBack = new byte[bigLength];\n"
            "            bigIn.readFully(bigBack);\n"
            '            require(bigLength == 70_000, '
            '"exercise173 the length prefix carries more than 65535");\n'
            "            require(new String(bigBack, StandardCharsets.UTF_8).equals(big), "
            '"exercise173 the large payload round-trips");\n'
            "        }\n"
            "        try {\n"
            "            int negativeLength = -1;\n"
            "            byte[] none = new byte[negativeLength];\n"
            '            require(none.length == 0, '
            '"exercise173 a negative length must not allocate");\n'
            "        } catch (NegativeArraySizeException expected) {\n"
            '            System.out.println("negativeRejected=true");\n'
            "        }\n"
            "        try {\n"
            "            byte[] shortPayload = {0, 0, 0, 5, 'a'};\n"
            "            DataInputStream shortIn = new DataInputStream("
            "new ByteArrayInputStream(shortPayload));\n"
            "            int shortLength = shortIn.readInt();\n"
            "            byte[] shortRaw = new byte[shortLength];\n"
            "            shortIn.readFully(shortRaw);\n"
            '            require(false, "exercise173 a truncated payload must fail");\n'
            "        } catch (java.io.EOFException expected) {\n"
            '            System.out.println("truncatedRejected=true");\n'
            "        }\n"
            "    }\n",
        ),
    ],
    "assertions": [
        "The length prefix is a full int, so it is not capped at 65535 like writeUTF.",
        "A 70000-byte payload round-trips through the int length plus raw UTF-8 bytes.",
        "A negative length is rejected by the array allocation itself.",
        "A truncated payload fails at readFully with an EOFException.",
    ],
    "expectedStdout": (
        "size=26\n"
        "flag=1\n"
        "code=300\n"
        "count=70000\n"
        "stamp=9000000000\n"
        "label=日志\n"
        "ok=true\n"
        "left=0\n"
        "negativeRejected=true\n"
        "truncatedRejected=true\n"
    ),
    "decisions": [
        "The writer changes too, because a reader-only change would break the existing payload.",
        "The label payload grows from 8 to 10 bytes, so size moves from 24 to 26.",
        "The negative length uses a non-constant int so the compiler accepts the array creation.",
        "The large payload probe is separate so the legacy size line stays predictable.",
    ],
    "wordingRepairs": [],
}

CASE_177 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            '        System.out.println("plainHasBom=" + hasBom(text));\n',
            '        System.out.println("plainHasBom=" + hasBom(text));\n'
            "        String clean = new String(stripBom(withBom), StandardCharsets.UTF_8);\n"
            '        System.out.println("clean=" + clean);\n'
            '        require(clean.equals("标题"), '
            '"exercise177 the stripped text equals the original text");\n'
            '        require(!hasBom(stripBom(withBom)), '
            '"exercise177 the stripped bytes carry no BOM");\n'
            '        require(stripBom(new byte[0]).length == 0, '
            '"exercise177 a zero-byte input is safe");\n'
            '        require(stripBom(new byte[] {(byte) 0xEF}).length == 1, '
            '"exercise177 a one-byte input is not treated as BOM");\n'
            '        require(stripBom(new byte[] {(byte) 0xEF, (byte) 0xBB}).length == 2, '
            '"exercise177 a two-byte input is not treated as BOM");\n'
            "        byte[] inner = {'a', (byte) 0xEF, (byte) 0xBB, (byte) 0xBF, 'b'};\n"
            '        require(stripBom(inner).length == inner.length, '
            '"exercise177 an inner BOM is not stripped");\n',
        ),
    ],
    "assertions": [
        "The BOM-stripped bytes decode to the original text 标题.",
        "The stripped bytes no longer start with the BOM prefix.",
        "Zero, one and two byte inputs are returned untouched, so short arrays are safe.",
        "Only a leading BOM is removed, an inner BOM stays in place.",
    ],
    "expectedStdout": (
        "withBomBytes=9\n"
        "prefix=239,187,191\n"
        "firstCode=65279\n"
        "lengthWithBom=3\n"
        "strippedLength=2\n"
        "sameAsOriginal=true\n"
        "plainHasBom=false\n"
        "clean=标题\n"
    ),
    "decisions": [
        "The answer is inserted in main because withBom is already in scope there.",
        "A new String-returning wrapper is not added, so the existing stripBom stays the only implementation.",
        "The inner BOM fixture is written as byte literals so no escape sequence is needed.",
    ],
    "wordingRepairs": [],
}

CASE_178 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            '        String text = "成绩 A+";\n',
            '        String text = "grade A+";\n',
        ),
        rep(
            '        System.out.println("lossy=" + new String(lossy, StandardCharsets.US_ASCII));\n',
            '        System.out.println("lossy=" + new String(lossy, StandardCharsets.US_ASCII));\n'
            '        require(utf8.length == 8, '
            '"exercise178 the UTF-8 length of ASCII text is 8");\n'
            '        require(lossy.length == 8, '
            '"exercise178 the ASCII byte length is 8 and equals the UTF-8 length");\n'
            '        require(wrong.length() == 8, '
            '"exercise178 the ISO-8859-1 round trip keeps 8 characters");\n'
            '        require(restored.equals(text), '
            '"exercise178 the ISO-8859-1 round trip restores the text");\n'
            "        require(java.util.Arrays.equals(utf8, lossy), "
            '"exercise178 ASCII bytes are identical under UTF-8 and US-ASCII");\n',
        ),
    ],
    "assertions": [
        "ASCII text is 8 UTF-8 bytes and also 8 US-ASCII bytes.",
        "The ISO-8859-1 round trip keeps all 8 characters and restores the text.",
        "The UTF-8 and US-ASCII byte arrays are identical for ASCII input.",
        "Garbling needed a non-ASCII character, so pure ASCII cannot garble.",
    ],
    "expectedStdout": (
        "utf8Bytes=8\n"
        "wrongLength=8\n"
        "firstCode=103\n"
        "restored=grade A+\n"
        "reversible=true\n"
        "asciiBytes=8\n"
        "lossy=grade A+\n"
        "validUtf8=true\n"
        "validBroken=false\n"
    ),
    "decisions": [
        "The raw answer mixes prose with the statement, so the corrected answer keeps only the statement.",
        "Replacing the literal changes every legacy line that depended on the non-ASCII text.",
        "The space and the plus of grade A+ are kept exactly, so the length stays 8.",
    ],
    "candidateTaskRepairs": {
        "answer": 'String text = "grade A+";',
        "changedFields": ["answer"],
        "reason": "The raw answer appends a prose claim, so it has no compilable fragment.",
    },
    "wordingRepairs": [
        "原答案把结论写进答案。原答案不是可编译片段。候选答案只保留赋值语句。文本换成 ASCII 内容。断言两个长度都为 8。断言两种编码字节相同。",
    ],
}

CASE_179 = {
    "answerForm": "statement",
    "ops": [
        rep(CLASS_ANCHOR, "public class Main {\n" + HELPER),
        rep(
            "            if (isUnreserved(value)) {\n",
            "            if (value == ' ') {\n"
            "                out.append('+');\n"
            "            } else if (isUnreserved(value)) {\n",
        ),
        rep(
            "            char current = text.charAt(index);\n",
            "            char current = text.charAt(index);\n"
            "            if (current == '+') { buffer[length++] = (byte) ' '; index++; continue; }\n",
        ),
        rep(
            '        System.out.println("emptyLen=" + encode("").length());\n',
            '        System.out.println("emptyLen=" + encode("").length());\n'
            '        require(decode("%").equals("%"), '
            '"exercise179 a lone percent is kept literally");\n'
            '        require(decode("%2").equals("%2"), '
            '"exercise179 a short escape is kept literally");\n'
            '        require(decode("%ZZ").equals("%ZZ"), '
            '"exercise179 a non-hex escape is kept literally");\n'
            '        require(encoded.contains("%2B"), '
            '"exercise179 a literal plus is still encoded as %2B");\n',
        ),
    ],
    "assertions": [
        "A plus in the encoded text decodes back to a space in form style.",
        "A literal plus is still encoded as %2B, so the two meanings stay separate.",
        "The round trip of a b+c/测试 is exact under the paired rules.",
        "Malformed percent escapes are kept literally instead of throwing.",
    ],
    "expectedStdout": (
        "encoded=a+b%2Bc%2F%E6%B5%8B%E8%AF%95\n"
        "decoded=a b+c/测试\n"
        "roundTrip=true\n"
        "query=k%3D1%26v%3D2\n"
        "reserved=-_.~\n"
        "emptyLen=0\n"
    ),
    "decisions": [
        "The raw answer is prose with one code branch, so the corrected answer keeps only that branch.",
        "The encoder must also write a space as a plus, otherwise the round trip would break.",
        "Encoding a literal plus as %2B is what keeps the form rule unambiguous.",
        "The malformed escape probe confirms the percent branch fallback still works.",
    ],
    "candidateTaskRepairs": {
        "answer": "if (current == '+') { buffer[length++] = (byte) ' '; index++; continue; }",
        "changedFields": ["answer"],
        "reason": "The raw answer appends a prose caveat, so it has no compilable fragment.",
    },
    "wordingRepairs": [
        "原答案把说明句附在代码后面。原答案不能直接编译。候选答案只保留加号分支。编码端补上空格转加号。字面加号仍编码为 %2B。补充畸形转义断言。",
    ],
}

CASE_182 = {
    "answerForm": "statement",
    "ops": [
        rep(
            CLASS_ANCHOR,
            "public class Main {\n"
            + HELPER
            + "    static String toUrlSafe(String standard) {\n"
            "        return standard.replace('+', '-').replace('/', '_');\n"
            "    }\n\n",
        ),
        rep(
            '            System.out.println("crossDecode=IllegalArgumentException");\n'
            "        }\n"
            "    }\n",
            '            System.out.println("crossDecode=IllegalArgumentException");\n'
            "        }\n"
            "        String standard = Base64.getEncoder().encodeToString(data);\n"
            '        require(toUrlSafe(standard).equals('
            "Base64.getUrlEncoder().encodeToString(data)), "
            '"exercise182 the helper matches the JDK URL encoder");\n'
            '        require(toUrlSafe(standard).endsWith("=="), '
            '"exercise182 padding is retained by the helper");\n'
            "        require(!toUrlSafe(standard).contains(\"+\") "
            "&& !toUrlSafe(standard).contains(\"/\"), "
            '"exercise182 no plus or slash survives the helper");\n'
            '        require(toUrlSafe("//").equals("__"), '
            '"exercise182 every slash becomes an underscore");\n'
            '        require(toUrlSafe("++").equals("--"), '
            '"exercise182 every plus becomes a dash");\n'
            "    }\n",
        ),
    ],
    "assertions": [
        "The helper output equals the JDK URL-safe encoder output for the same bytes.",
        "The two padding characters == are kept, so no padding is stripped.",
        "No plus or slash survives, so the text is URL-safe.",
        "Every slash becomes an underscore and every plus becomes a dash.",
    ],
    "expectedStdout": (
        "standard=+/9/AQ==\n"
        "url=-_9_AQ==\n"
        "urlNoPad=-_9_AQ\n"
        "standardNoPad=+/9/AQ\n"
        "urlDecoded=4\n"
        "textStandard=Pj8+\n"
        "textUrl=Pj8-\n"
        "crossDecode=IllegalArgumentException\n"
    ),
    "decisions": [
        "The raw answer is a return expression, so the case adds a class-level helper that holds it.",
        "The helper takes the standard string as a parameter, so the answer needs no rewritten text.",
        "The comparison against the JDK URL encoder is the strongest available check without a runtime.",
    ],
    "wordingRepairs": [],
}


CASES = {
    "167": CASE_167,
    "168": CASE_168,
    "169": CASE_169,
    "170": CASE_170,
    "172": CASE_172,
    "173": CASE_173,
    "177": CASE_177,
    "178": CASE_178,
    "179": CASE_179,
    "182": CASE_182,
}


def apply_ops(primary: str, ops) -> str:
    text = primary
    for op in ops:
        old = op["old"]
        new = op["new"]
        count = text.count(old)
        if count != 1:
            raise SystemExit(f"anchor count {count} != 1 for {old!r}")
        text = text.replace(old, new)
    return text


def answer_core(answer: str) -> str:
    return answer.rstrip().rstrip(";")


def main() -> int:
    with open(INVENTORY, "r", encoding="utf-8") as handle:
        inventory = json.load(handle)
    records = {r["id"].split("-")[-1]: r for r in inventory["remaining95"]}

    cases_out = []
    for cid in ASSIGNED:
        rec = records[cid]
        primary = rec["primary_source"]
        if sha256_text(primary) != rec["primary_source_sha256"]:
            raise SystemExit(f"primary hash mismatch for {cid}")
        spec = CASES[cid]
        transformed = apply_ops(primary, spec["ops"])

        answer = rec["task"]["answer"]
        candidate = dict(spec.get("candidateTaskRepairs") or {})
        corrected = candidate.get("answer", "")
        effective = corrected if corrected else answer
        needle = effective if spec["answerForm"] == "statement" else answer_core(effective)
        if needle not in transformed:
            raise SystemExit(f"answer not bound verbatim for {cid}")
        if candidate:
            candidate["originalAnswer"] = answer
            candidate["originalAnswerSha256"] = sha256_text(answer)
            candidate["candidateAnswerSha256"] = sha256_text(corrected)
            candidate.setdefault("changedFields", ["answer"])
            candidate["appliedToCore"] = False

        rel = f"cases/java-exercise-{cid}/Main.java"
        out_path = os.path.join(HERE, rel)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(transformed)
        cases_out.append(
            {
                "caseId": f"java-exercise-{cid}",
                "topicId": rec["id"],
                "topicIndex": rec["topic"],
                "taskIndex": 0,
                "kind": "positive-runtime",
                "executionStatus": "UNRUN",
                "actualCompileExit": None,
                "actualRuntimeExit": None,
                "actualStdout": None,
                "actualStderr": None,
                "source": rel,
                "sourceSha256": sha256_text(transformed),
                "originalPrimarySource": primary,
                "originalPrimarySourceSha256": rec["primary_source_sha256"],
                "originalTaskSha256": rec["task_sha256"],
                "originalFieldSha256": rec["field_sha256"],
                "originalAnswerFragment": answer,
                "originalAnswerFragmentSha256": sha256_text(answer),
                "correctedAnswerFragment": corrected,
                "correctedAnswerFragmentSha256": sha256_text(corrected) if corrected else "",
                "candidateTaskRepairs": candidate,
                "answerForm": spec["answerForm"],
                "answerBound": needle,
                "answerProvenance": "corrected" if corrected else "raw",
                "anchorKey": rec["anchor_key"],
                "anchorLine": rec["existing_source_context_anchor"]["exact_line"],
                "anchorPrimarySourceLine": rec["existing_source_context_anchor"]["primary_source_line"],
                "contextInsertionPlan": rec["context_insertion_plan"],
                "prerequisitesCompletenessGaps": rec["prerequisites_completeness_gaps"],
                "inventoryRequiredAssertions": rec["required_assertions"],
                "authoring": rec["authoring"],
                "legacy": rec["legacy"],
                "aggregate": rec["aggregate"],
                "assembly": spec["ops"],
                "assertions": spec["assertions"],
                "expectedStdout": spec["expectedStdout"],
                "decisions": spec["decisions"],
                "taskWordingRepairs": spec["wordingRepairs"],
                "expectedCompileExit": 0,
                "expectedRuntimeExit": 0,
                "runtimeExecutionAllowed": True,
                "javaValidityProved": False,
            }
        )

    manifest = {
        "schemaVersion": 1,
        "batch": "java-exercise-batch-g",
        "scope": "internal/source-only",
        "note": "Authored transformed Java 17 programs and expected stdout. Nothing compiled or executed.",
        "baseInventory": "java-exercise-remaining-contexts-20261024.json",
        "baseInventorySha256": sha256_file(INVENTORY),
        "assignedIds": ASSIGNED,
        "caseCount": len(cases_out),
        "executionStatus": "UNRUN",
        "hostGatePassed": False,
        "ohosGatePassed": False,
        "javaValidityProved": False,
        "sourceOnlyDisclaimer": (
            "Assembly integrity and hash binding only. This manifest does not prove the Java compiles, "
            "runs, or produces the listed stdout. All compile/runtime/OHOS fields are UNRUN."
        ),
        "requiredExecution": {
            "javaMajor": 17,
            "javacMajor": 17,
            "compileFlags": ["--release", "17", "-encoding", "UTF-8", "-proc:none"],
            "runtimeAssertions": "Explicit require throws; Java -ea is not required",
            "stdoutComparison": "Exact UTF-8 after CRLF-to-LF normalization only",
            "hostDoesNotEstablishOhos": True,
            "boundedProcessesAndConfirmedCleanupRequired": True,
        },
        "coreSourceFiles": [
            {"name": name, "path": path, "sha256": sha256_file(path)}
            for name, path in CORE_FILES.items()
        ],
        "cases": cases_out,
    }
    manifest_path = os.path.join(HERE, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=1)
        handle.write("\n")

    print(f"wrote {len(cases_out)} cases")
    print(f"manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
