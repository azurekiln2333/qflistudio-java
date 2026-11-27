"""Batch H case specifications (IDs 186-190, 193-194, 198-201).

Each spec is a set of `unique-exact-replacement` operations applied to the exact
primary source recorded in the frozen inventory. Nothing here compiles or runs
Java.

`stdoutModel` states how the expected stdout lines arise. A loop that prints once
per element contributes several lines from one `println` call, so the validator
checks `println count <= expected line count` rather than equality.

`stdoutFacts` records deterministic values separately from the expected stdout
text, so a wrong expected value is rejected mechanically and not only by
comparing labels. Probabilistic values are deliberately left out of the facts.

Batch H has no cross-batch freeze guards: it depends only on the inventory and
the live core source hashes.
"""

ASSIGNED = ["186", "188", "189", "190", "193", "194", "198", "199", "200", "201"]

HELPER_ANCHOR = "public class Main {\n"

SPECS = {}

SPECS["186"] = {
    "stdoutModel": "six legacy println lines plus one added line, unchanged order",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                '        System.out.println("verify=" + Arrays.equals(tag, hmac("Jefe", "what do ya want for nothing?")));\n'
            ),
            "new": (
                '        System.out.println("verify=" + Arrays.equals(tag, hmac("Jefe", "what do ya want for nothing?")));\n'
                "        boolean emptyKeyRejected = false;\n"
                '        String emptyKeyMessage = "";\n'
                "        try {\n"
                '            new SecretKeySpec(new byte[0], "HmacSHA256");\n'
                "        } catch (IllegalArgumentException error) {\n"
                "            emptyKeyRejected = true;\n"
                "            emptyKeyMessage = error.getMessage();\n"
                "        }\n"
                '        require(emptyKeyRejected, "exercise186 an empty key is refused by the key spec");\n'
                '        require(emptyKeyMessage != null && !emptyKeyMessage.isEmpty(), "exercise186 the refusal carries a message");\n'
                '        require(tag.length == 32, "exercise186 HMAC-SHA256 yields 32 bytes");\n'
                '        require(toHex(tag).equals("5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"), "exercise186 the tag matches the RFC 4231 test case 2 vector");\n'
                '        require(Arrays.equals(tag, hmac("Jefe", "what do ya want for nothing?")), "exercise186 the non-empty key path still produces a tag");\n'
                '        System.out.println("emptyKeyRejected=" + emptyKeyRejected);\n'
            ),
        },
    ],
    "assertions": [
        "An empty key is refused by the SecretKeySpec constructor with IllegalArgumentException.",
        "The refusal carries a non-empty message, so the caller can tell an empty key from a wrong tag.",
        "The non-empty key still produces a 32-byte tag, so the rejection is limited to the empty key.",
        "The tag equals the RFC 4231 test case 2 vector for key Jefe and the recorded message.",
        "No tag is produced on the empty-key path, so there is no false successful authentication.",
    ],
    "expectedStdout": (
        "tag=5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843\n"
        "bytes=32\n"
        "deterministic=true\n"
        "keyMatters=true\n"
        "dataMatters=true\n"
        "verify=true\n"
        "emptyKeyRejected=true\n"
    ),
    "stdoutFacts": [
        {
            "label": "tag=",
            "value": "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843",
        },
        {"label": "bytes=", "value": "32"},
        {"label": "deterministic=", "value": "true"},
        {"label": "keyMatters=", "value": "true"},
        {"label": "dataMatters=", "value": "true"},
        {"label": "verify=", "value": "true"},
        {"label": "emptyKeyRejected=", "value": "true"},
    ],
    "decisions": [
        "The answer names new SecretKeySpec(new byte[0], \"HmacSHA256\"). The authored case uses the imported SecretKeySpec name and places the construction in a try/catch inside main.",
        "The constructor is the refused call, not Mac.init, because the exception type in the answer is IllegalArgumentException, which is unchecked and thrown while the spec is built.",
        "The legacy tag line is a deterministic value, not a random value, so the RFC 4231 test case 2 vector is asserted as well as printed.",
        "The vector was cross-checked against an independent HMAC-SHA256 implementation before authoring. A Java run must still confirm it, so the case stays UNRUN.",
        "Assigning the checked-in exception message to a variable lets the case assert a non-empty message without pinning the exact JDK wording, which is not specified.",
    ],
    "taskWordingClarification": [
        "The prompt asks to observe whether the result stays stable and to explain security. The authored case asserts stability on the non-empty path and asserts that the empty path produces no tag.",
    ],
}

SPECS["188"] = {
    "stdoutModel": "six legacy println lines plus one added line, unchanged order",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "        byte[] salt = new byte[16];\n",
            "new": "        byte[] salt = new byte[32];\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "    static boolean allZero(byte[] data) {\n"
                "        for (byte b : data) {\n"
                "            if (b != 0) {\n"
                "                return false;\n"
                "            }\n"
                "        }\n"
                "        return true;\n"
                "    }\n"
            ),
            "new": (
                "    static boolean allZero(byte[] data) {\n"
                "        for (byte b : data) {\n"
                "            if (b != 0) {\n"
                "                return false;\n"
                "            }\n"
                "        }\n"
                "        return true;\n"
                "    }\n"
                "\n"
                "    static String toHex(byte[] data) {\n"
                "        StringBuilder builder = new StringBuilder(data.length * 2);\n"
                "        for (byte b : data) {\n"
                "            builder.append(Character.forDigit((b >> 4) & 0xF, 16));\n"
                "            builder.append(Character.forDigit(b & 0xF, 16));\n"
                "        }\n"
                "        return builder.toString();\n"
                "    }\n"
                "\n"
                "    static byte[] hexToBytes(String hex) {\n"
                "        byte[] data = new byte[hex.length() / 2];\n"
                "        for (int i = 0; i < data.length; i++) {\n"
                "            data[i] = (byte) Integer.parseInt(hex.substring(i * 2, i * 2 + 2), 16);\n"
                "        }\n"
                "        return data;\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("fiveDraws=" + random.ints(5, 0, 10).count());\n',
            "new": (
                '        System.out.println("fiveDraws=" + random.ints(5, 0, 10).count());\n'
                "        String saltHex = toHex(salt);\n"
                '        require(salt.length == 32, "exercise188 the salt is 32 bytes");\n'
                '        require(saltHex.length() == 64, "exercise188 32 bytes render as 64 hex characters");\n'
                '        require(saltHex.matches("[0-9a-f]{64}"), "exercise188 the rendering uses lowercase hex digits");\n'
                '        require(Arrays.equals(hexToBytes(saltHex), salt), "exercise188 the hex text decodes back to the same bytes");\n'
                '        require(!Arrays.equals(salt, other), "exercise188 the two draws differ in length so freshSalt stays deterministic");\n'
                '        System.out.println("hexLength=" + saltHex.length());\n'
            ),
        },
    ],
    "assertions": [
        "The salt is 32 bytes after the change, so the legacy saltBytes line moves from 16 to 32.",
        "32 bytes render as 64 hex characters.",
        "Every rendered character is a lowercase hex digit.",
        "The hex text decodes back to the same 32 bytes, so the rendering loses nothing.",
        "The second draw stays 16 bytes, so the legacy freshSalt line is true by length alone and does not depend on a random collision.",
    ],
    "expectedStdout": (
        "saltBytes=32\n"
        "notAllZero=true\n"
        "freshSalt=true\n"
        "inRange=true,true\n"
        "longInRange=true\n"
        "fiveDraws=5\n"
        "hexLength=64\n"
    ),
    "stdoutFacts": [
        {"label": "saltBytes=", "value": "32"},
        {"label": "freshSalt=", "value": "true"},
        {"label": "inRange=", "value": "true,true"},
        {"label": "longInRange=", "value": "true"},
        {"label": "fiveDraws=", "value": "5"},
        {"label": "hexLength=", "value": "64"},
    ],
    "decisions": [
        "The answer changes only the salt length and asks for hex output. The authored case changes the salt length and adds two helpers, because the primary source has no hex renderer and the gap text says so.",
        "The hex text is printed by length only. Printing the salt itself would make expected stdout non-deterministic.",
        "The notAllZero line is a legacy print and stays in expected stdout, but it is not recorded in stdoutFacts and no require depends on it, because the gap text says not to assert random uniqueness as certainty.",
        "The second draw keeps its 16-byte length. The legacy freshSalt comparison therefore becomes true by length, which the case asserts explicitly instead of relying on a random collision.",
        "The hexToBytes helper exists only to prove the rendering round-trips. It is not part of the answer.",
    ],
    "taskWordingClarification": [
        "The prompt asks to explain why a longer salt is not always better. The authored case records that explanation in the report and does not encode it as an assertion.",
    ],
}

SPECS["189"] = {
    "stdoutModel": "six legacy println lines plus one added line, unchanged order",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, iterations, 256);\n",
            "new": "        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, iterations, 128);\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                '        System.out.println("saltMatters=" + !Arrays.equals(first, deriveWithSalt("password", 1000,\n'
                "                new byte[] {9, 9, 9, 9, 9, 9, 9, 9})));\n"
            ),
            "new": (
                '        System.out.println("saltMatters=" + !Arrays.equals(first, deriveWithSalt("password", 1000,\n'
                "                new byte[] {9, 9, 9, 9, 9, 9, 9, 9})));\n"
                '        require(first.length == 16, "exercise189 a 128 bit key is 16 bytes");\n'
                '        require(first.length * 8 == 128, "exercise189 the derived key keeps the requested bit length");\n'
                '        require(Arrays.equals(first, derive("password", 1000)), "exercise189 the same inputs derive the same key");\n'
                '        require(!Arrays.equals(first, derive("Password", 1000)), "exercise189 the password stays case sensitive");\n'
                '        require(!Arrays.equals(first, derive("password", 2000)), "exercise189 the iteration count still matters");\n'
                '        require(toHex(first).equals("5ce847a8c3daa60b98da70c6b0603129"), "exercise189 the derived key matches an independent PBKDF2-HMAC-SHA256 computation");\n'
                '        System.out.println("keyBits=" + (first.length * 8));\n'
            ),
        },
    ],
    "assertions": [
        "A 128-bit key length yields 16 bytes, so the legacy bytes line moves from 32 to 16.",
        "The encoded key keeps the requested bit length instead of a hard-coded size.",
        "The same password, salt and iteration count derive the same key.",
        "The password stays case sensitive and the iteration count still changes the output.",
        "The derived key equals an independently computed PBKDF2-HMAC-SHA256 value for the recorded inputs.",
    ],
    "expectedStdout": (
        "bytes=16\n"
        "stable=true\n"
        "caseSensitive=true\n"
        "hex=5ce847a8c3daa60b98da70c6b0603129\n"
        "iterationsMatter=true\n"
        "saltMatters=true\n"
        "keyBits=128\n"
    ),
    "stdoutFacts": [
        {"label": "bytes=", "value": "16"},
        {"label": "stable=", "value": "true"},
        {"label": "caseSensitive=", "value": "true"},
        {"label": "hex=", "value": "5ce847a8c3daa60b98da70c6b0603129"},
        {"label": "iterationsMatter=", "value": "true"},
        {"label": "saltMatters=", "value": "true"},
        {"label": "keyBits=", "value": "128"},
    ],
    "decisions": [
        "Only the key length changes from 256 to 128, exactly as the answer states. The algorithm, the iteration count, the salt and the clearPassword call in the finally block are untouched.",
        "The answer expression alone omits the finally cleanup, so the authored case keeps the existing helper body and changes one literal instead of pasting the answer expression.",
        "The legacy hex line prints the derived key, so the expected value is computed with an independent PBKDF2-HMAC-SHA256 implementation and asserted. A Java run must confirm it, so the case stays UNRUN.",
        "The independent computation is self-consistent: a 4-byte request returns the first 4 bytes of the 16-byte result.",
        "The comment field of the record and the aggregate lines are not touched, so no shape drift is claimed.",
    ],
    "taskWordingClarification": [
        "The prompt asks only about the output length. The authored case also asserts that the password and iteration differences survive, because the inventory requires that behavior to stay intact.",
    ],
}

SPECS["193"] = {
    "stdoutModel": "one legacy println plus two printed entry lines from one println in a loop, then one added line",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "import java.nio.charset.StandardCharsets;\n",
            "new": "import java.nio.charset.StandardCharsets;\nimport java.util.Arrays;\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "    static void put(ZipOutputStream zip, String name, String content) throws IOException {\n"
                "        zip.putNextEntry(new ZipEntry(name));\n"
                "        zip.write(content.getBytes(StandardCharsets.UTF_8));\n"
                "        zip.closeEntry();\n"
                "    }\n"
            ),
            "new": (
                "    static void put(ZipOutputStream zip, String name, String content) throws IOException {\n"
                "        ZipEntry entry = new ZipEntry(name);\n"
                "        entry.setTime(0L);\n"
                "        zip.putNextEntry(entry);\n"
                "        zip.write(content.getBytes(StandardCharsets.UTF_8));\n"
                "        zip.closeEntry();\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                '                System.out.println(entry.getName() + " " + content.length + " "\n'
                "                        + new String(content, StandardCharsets.UTF_8));\n"
                "                zip.closeEntry();\n"
                "            }\n"
                "        }\n"
                "    }\n"
            ),
            "new": (
                '                System.out.println(entry.getName() + " " + content.length + " "\n'
                "                        + new String(content, StandardCharsets.UTF_8));\n"
                "                zip.closeEntry();\n"
                "            }\n"
                "        }\n"
                "        ByteArrayOutputStream second = new ByteArrayOutputStream();\n"
                "        try (ZipOutputStream zip = new ZipOutputStream(second)) {\n"
                '            put(zip, "a.txt", "alpha");\n'
                '            put(zip, "dir/b.txt", "beta");\n'
                '            put(zip, "dir/c.txt", "");\n'
                "        }\n"
                "        byte[] repeat = second.toByteArray();\n"
                '        require(Arrays.equals(archive, repeat), "exercise193 two archives of the same entries are byte equal");\n'
                '        require(repeat.length == archive.length, "exercise193 the repeated archive keeps the same length");\n'
                '        require(hasEntry(repeat, "dir/c.txt"), "exercise193 the repeated archive keeps the empty entry");\n'
                '        System.out.println("repeatable=" + Arrays.equals(archive, repeat));\n'
                "    }\n"
            ),
        },
    ],
    "assertions": [
        "Each entry carries the fixed time 0 before it is written, so the archive no longer records the current instant.",
        "Two archives of the same three entries are byte equal in the same run.",
        "The repeated archive keeps the same length as the first archive.",
        "The empty entry dir/c.txt survives in the repeated archive, so pinning the time changes no content.",
        "The entry names, contents and sizes stay as the legacy reader printed them.",
    ],
    "expectedStdout": (
        "emptyAllowed=true\n"
        "a.txt 5 alpha\n"
        "dir/b.txt 4 beta\n"
        "dir/c.txt 0 \n"
        "repeatable=true\n"
    ),
    "stdoutFacts": [
        {"label": "emptyAllowed=", "value": "true"},
        {"label": "a.txt ", "value": "5 alpha"},
        {"label": "dir/b.txt ", "value": "4 beta"},
        {"label": "dir/c.txt ", "value": "0 "},
        {"label": "repeatable=", "value": "true"},
    ],
    "decisions": [
        "The answer names entry.setTime(0L) and entry.setTimeLocal(LocalDateTime). The authored case uses setTime(0L), which needs no new import.",
        "The entry object named in the answer cannot be the reader variable, because that one belongs to the reading loop. A local ZipEntry is created inside put, as the plan states.",
        "The DOS timestamp field has no timezone. The JDK converts the fixed instant with the default timezone, so equality is asserted only between two archives built in the same run, which is what the inventory allows.",
        "The archive length and the archive bytes are not printed, because both depend on JDK version details and on extra timestamp fields. Only the equality result is printed.",
        "java.util.Arrays is not imported in the primary source, so the import is added.",
    ],
    "taskWordingClarification": [
        "The prompt asks whether a fixed time is more necessary. The authored case asserts the byte equality that a fixed time buys. It does not claim a portable timezone-independent archive.",
    ],
}

SPECS["194"] = {
    "stdoutModel": "six legacy println lines plus two added lines, unchanged order",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "    static byte[] inflate(byte[] packed) throws DataFormatException, IOException {\n"
                "        Inflater inflater = new Inflater();\n"
                "        try {\n"
                "            inflater.setInput(packed);\n"
                "            ByteArrayOutputStream buffer = new ByteArrayOutputStream();\n"
                "            byte[] chunk = new byte[256];\n"
                "            while (!inflater.finished()) {\n"
                "                int produced = inflater.inflate(chunk);\n"
                "                if (produced == 0 && (inflater.needsInput() || inflater.needsDictionary())) {\n"
                "                    break;\n"
                "                }\n"
                "                buffer.write(chunk, 0, produced);\n"
                "            }\n"
                "            return buffer.toByteArray();\n"
                "        } finally {\n"
                "            inflater.end();\n"
                "        }\n"
                "    }\n"
            ),
            "new": (
                "    static byte[] inflate(byte[] packed) throws DataFormatException, IOException {\n"
                "        Inflater inflater = new Inflater();\n"
                "        try {\n"
                "            inflater.setInput(packed);\n"
                "            ByteArrayOutputStream buffer = new ByteArrayOutputStream();\n"
                "            byte[] chunk = new byte[256];\n"
                "            while (!inflater.finished()) {\n"
                "                int produced = inflater.inflate(chunk);\n"
                "                if (produced == 0 && (inflater.needsInput() || inflater.needsDictionary())) {\n"
                "                    break;\n"
                "                }\n"
                "                buffer.write(chunk, 0, produced);\n"
                "            }\n"
                "            return buffer.toByteArray();\n"
                "        } finally {\n"
                "            inflater.end();\n"
                "        }\n"
                "    }\n"
                "\n"
                "    static byte[] deflateRaw(byte[] raw, int level) {\n"
                "        Deflater deflater = new Deflater(level, true);\n"
                "        try {\n"
                "            deflater.setInput(raw);\n"
                "            deflater.finish();\n"
                "            ByteArrayOutputStream buffer = new ByteArrayOutputStream();\n"
                "            byte[] chunk = new byte[256];\n"
                "            while (!deflater.finished()) {\n"
                "                int produced = deflater.deflate(chunk);\n"
                "                buffer.write(chunk, 0, produced);\n"
                "            }\n"
                "            return buffer.toByteArray();\n"
                "        } finally {\n"
                "            deflater.end();\n"
                "        }\n"
                "    }\n"
                "\n"
                "    static byte[] inflateRaw(byte[] packed) throws DataFormatException {\n"
                "        Inflater inflater = new Inflater(true);\n"
                "        try {\n"
                "            inflater.setInput(packed);\n"
                "            ByteArrayOutputStream buffer = new ByteArrayOutputStream();\n"
                "            byte[] chunk = new byte[256];\n"
                "            while (!inflater.finished()) {\n"
                "                int produced = inflater.inflate(chunk);\n"
                "                if (produced == 0 && (inflater.needsInput() || inflater.needsDictionary())) {\n"
                "                    break;\n"
                "                }\n"
                "                buffer.write(chunk, 0, produced);\n"
                "            }\n"
                "            return buffer.toByteArray();\n"
                "        } finally {\n"
                "            inflater.end();\n"
                "        }\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                '        System.out.println("emptyRoundTrip=" + inflate(deflate(new byte[0],\n'
                "                Deflater.DEFAULT_COMPRESSION)).length);\n"
            ),
            "new": (
                '        System.out.println("emptyRoundTrip=" + inflate(deflate(new byte[0],\n'
                "                Deflater.DEFAULT_COMPRESSION)).length);\n"
                "        byte[] rawPacked = deflateRaw(raw, Deflater.DEFAULT_COMPRESSION);\n"
                "        byte[] rawRestored = inflateRaw(rawPacked);\n"
                "        boolean mismatchRejected = false;\n"
                "        try {\n"
                "            mismatchRejected = !Arrays.equals(inflateRaw(packed), raw);\n"
                "        } catch (DataFormatException error) {\n"
                "            mismatchRejected = true;\n"
                "        }\n"
                '        require(Arrays.equals(raw, rawRestored), "exercise194 the raw round trip restores the input");\n'
                '        require(rawPacked.length < raw.length, "exercise194 the raw stream is smaller than the input");\n'
                '        require(mismatchRejected, "exercise194 a zlib wrapped stream is not accepted as raw deflate");\n'
                '        System.out.println("rawRoundTrip=" + Arrays.equals(raw, rawRestored));\n'
                '        System.out.println("rawMismatchRejected=" + mismatchRejected);\n'
            ),
        },
    ],
    "assertions": [
        "The raw deflate stream and the raw inflater agree, so the paired round trip restores the 500-byte input.",
        "The raw stream is smaller than the input, so the raw pair really compresses.",
        "Feeding the zlib wrapped stream to the raw inflater is labelled a failure, either by an exception or by different output.",
        "The legacy wrapped round trip still restores the input, so the wrapped path is untouched.",
        "The empty input still round-trips to zero bytes.",
    ],
    "expectedStdout": (
        "rawBytes=500\n"
        "smaller=true\n"
        "fastUnderRaw=true\n"
        "restoredBytes=500\n"
        "identical=true\n"
        "emptyRoundTrip=0\n"
        "rawRoundTrip=true\n"
        "rawMismatchRejected=true\n"
    ),
    "stdoutFacts": [
        {"label": "rawBytes=", "value": "500"},
        {"label": "smaller=", "value": "true"},
        {"label": "fastUnderRaw=", "value": "true"},
        {"label": "restoredBytes=", "value": "500"},
        {"label": "identical=", "value": "true"},
        {"label": "emptyRoundTrip=", "value": "0"},
        {"label": "rawRoundTrip=", "value": "true"},
        {"label": "rawMismatchRejected=", "value": "true"},
    ],
    "decisions": [
        "The answer names only new Inflater(true). The gap text states that the primary deflater emits a zlib wrapper, so toggling the inflater alone would mismatch. The authored case therefore adds a paired raw deflater with nowrap=true.",
        "The wrapped and raw writers are kept apart, so the legacy wrapped round trip keeps working and the mismatch is a labelled failure rather than a crash.",
        "The mismatch check accepts either an exception or different output, because the exception message for a wrapped stream read as raw is not specified.",
        "No gzip header is handled. The gap text marks gzip payload extraction as optional, so the case uses only the raw deflate pair.",
        "The case does not print the compressed size, because deflate output size depends on the zlib implementation while the inequality does not.",
    ],
    "taskWordingClarification": [
        "The prompt asks to explain the nowrap parameter by inflating gzip payloads. The authored case shows the raw pair directly and records that a real gzip container needs its header handled separately.",
    ],
}

SPECS["198"] = {
    "stdoutModel": "four legacy println lines where three pairs are mutually exclusive, plus three added lines",
    "exclusivePrints": 3,
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "    static class Forbidden implements Serializable {\n"
                "        private static final long serialVersionUID = 1L;\n"
                '        private final String label = "forbidden";\n'
                "    }\n"
            ),
            "new": (
                "    static class Forbidden implements Serializable {\n"
                "        private static final long serialVersionUID = 1L;\n"
                '        private final String label = "forbidden";\n'
                "    }\n"
                "\n"
                "    static class Bulk implements Serializable {\n"
                "        private static final long serialVersionUID = 1L;\n"
                "        private final byte[] payload = new byte[4096];\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                '            System.out.println("maxbytesLimited=rejected");\n'
                "        }\n"
                "    }\n"
            ),
            "new": (
                '            System.out.println("maxbytesLimited=rejected");\n'
                "        }\n"
                '        ObjectInputFilter roomy = ObjectInputFilter.Config.createFilter("Main$*;maxbytes=1000000");\n'
                '        ObjectInputFilter capped = ObjectInputFilter.Config.createFilter("Main$*;maxbytes=64");\n'
                "        byte[] bulk = write(new Bulk());\n"
                '        boolean roomySmall = read(write(new Safe()), roomy) instanceof Safe;\n'
                '        boolean roomyOversize = read(bulk, roomy) instanceof Bulk;\n'
                '        require(roomySmall, "exercise198 the known small object passes the roomy cap");\n'
                '        require(roomyOversize, "exercise198 the oversize object passes the roomy cap");\n'
                "        boolean oversizeRejected = false;\n"
                "        try {\n"
                "            read(bulk, capped);\n"
                "        } catch (InvalidClassException error) {\n"
                "            oversizeRejected = true;\n"
                "        }\n"
                '        require(oversizeRejected, "exercise198 the 64 byte cap rejects the oversize object");\n'
                '        System.out.println("roomySmall=" + roomySmall);\n'
                '        System.out.println("roomyOversize=" + roomyOversize);\n'
                '        System.out.println("cappedRejected=" + oversizeRejected);\n'
                "    }\n"
            ),
        },
    ],
    "assertions": [
        "The known small object passes the roomy cap, so the class policy still admits it.",
        "The oversize object passes the same roomy cap, so the class pattern alone does not reject it.",
        "The same oversize bytes are rejected under the 64-byte cap, so the rejection is attributable to maxbytes and not to the class pattern.",
        "The legacy class policy, the unfiltered read and the 8-byte cap keep their legacy results.",
        "The rejection surfaces as InvalidClassException, as the answer states.",
    ],
    "expectedStdout": (
        "safeAccepted=true\n"
        "forbidden=rejected\n"
        "withoutFilter=accepted\n"
        "maxbytesLimited=rejected\n"
        "roomySmall=true\n"
        "roomyOversize=true\n"
        "cappedRejected=true\n"
    ),
    "stdoutFacts": [
        {"label": "safeAccepted=", "value": "true"},
        {"label": "forbidden=", "value": "rejected"},
        {"label": "withoutFilter=", "value": "accepted"},
        {"label": "maxbytesLimited=", "value": "rejected"},
        {"label": "roomySmall=", "value": "true"},
        {"label": "roomyOversize=", "value": "true"},
        {"label": "cappedRejected=", "value": "true"},
    ],
    "decisions": [
        "The answer names the filter string Main$*;maxbytes=64. The authored case adds that filter next to a roomy cap so the rejection has an isolated cause.",
        "A Bulk fixture with a 4096-byte array is added because the existing Safe object may already exceed 64 bytes, which would make the allowed case ambiguous.",
        "The roomy cap uses maxbytes=1000000 rather than no cap, so both reads go through the same maxbytes machinery and only the limit differs.",
        "The gap text says maxbytes is enforced at filter checkpoints and that the total archive length alone does not prove a strict whole-stream cap. The case therefore asserts only the observed rejection and the isolated cause.",
        "The class pattern Main$* keeps its intent: every serialized class in the case is a nested class of Main.",
    ],
    "taskWordingClarification": [
        "The prompt asks to observe whether a large object is rejected. The authored case pins both directions: the same bytes pass a bigger cap and fail the 64-byte cap.",
    ],
}

SPECS["199"] = {
    "stdoutModel": "six legacy println lines where one pair is mutually exclusive, plus one added line",
    "exclusivePrints": 1,
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "    record User(String name, int level) implements Serializable {\n",
            "new": "    record User(String name, int level, String email) implements Serializable {\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        User user = new User("lichengyu", 7);\n',
            "new": '        User user = new User("lichengyu", 7, "lichengyu@example.com");\n',
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                '            System.out.println("rangeCheck=IllegalArgumentException");\n'
                "        }\n"
                "    }\n"
            ),
            "new": (
                '            System.out.println("rangeCheck=IllegalArgumentException");\n'
                "        }\n"
                '        require(restored.getClass().getRecordComponents().length == 3, "exercise199 the record has three components");\n'
                '        require("lichengyu@example.com".equals(restored.email()), "exercise199 the email component round trips through serialization");\n'
                '        require(restored.name().equals("lichengyu"), "exercise199 the name component is retained");\n'
                '        require(restored.level() == 7, "exercise199 the level component is retained");\n'
                '        System.out.println("emailRoundTrip=" + "lichengyu@example.com".equals(restored.email()));\n'
                "    }\n"
            ),
        },
    ],
    "assertions": [
        "The record reports three components after the email component is added, so the legacy components line moves from 2 to 3.",
        "The email value survives the write and read pair.",
        "The existing name and level components keep their values, so only the new value is new.",
        "The record still implements Serializable, so the serialization path succeeds without a marker change.",
        "The canonical constructor keeps its range check, so the legacy range check line still reports IllegalArgumentException.",
    ],
    "expectedStdout": (
        "restored=User[name=lichengyu, level=7, email=lichengyu@example.com]\n"
        "equals=true\n"
        "isRecord=true\n"
        "components=3\n"
        "scoreRoundTrip=Score[value=50]\n"
        "rangeCheck=IllegalArgumentException\n"
        "emailRoundTrip=true\n"
    ),
    "stdoutFacts": [
        {"label": "restored=", "value": "User[name=lichengyu, level=7, email=lichengyu@example.com]"},
        {"label": "equals=", "value": "true"},
        {"label": "isRecord=", "value": "true"},
        {"label": "components=", "value": "3"},
        {"label": "scoreRoundTrip=", "value": "Score[value=50]"},
        {"label": "rangeCheck=", "value": "IllegalArgumentException"},
        {"label": "emailRoundTrip=", "value": "true"},
    ],
    "decisions": [
        "The answer skeleton shows only the record header and omits implements Serializable and the body. The authored case keeps the marker and the empty body, as the gap text requires.",
        "Every construction of User is updated, so the readback cast and the accessor calls stay coherent.",
        "The restored line prints the record toString, which the JDK derives from the components. Its exact text is asserted, so a component rename would be caught.",
        "The Score record and its range check are untouched, so the serialization round trip of a validating record stays visible.",
        "The email value is a literal in the fixture, not a user detail read from the environment.",
    ],
    "taskWordingClarification": [
        "The prompt says to observe how components and output change. The authored case pins both: three components and the extended toString.",
    ],
}

SPECS["200"] = {
    "stdoutModel": "seven legacy println lines plus one added line, unchanged order",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "    static class WithoutUid implements Serializable {\n"
                "        private int count;\n"
                "        private String[] tags;\n"
                "    }\n"
            ),
            "new": (
                "    static class WithoutUid implements Serializable {\n"
                "        private int count;\n"
                "        private String[] tags;\n"
                "        private long stamp;\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("simpleName=" + computed.getName().endsWith("WithoutUid"));\n',
            "new": (
                '        System.out.println("simpleName=" + computed.getName().endsWith("WithoutUid"));\n'
                '        require(declared.getSerialVersionUID() == 42L, "exercise200 the explicit serial version uid stays 42");\n'
                '        require(hasField(computed, "stamp"), "exercise200 the added field appears in the descriptor");\n'
                '        require(computed.getFields().length == 3, "exercise200 the changed class serializes three fields");\n'
                '        require(computed.getSerialVersionUID() != 0L, "exercise200 the default uid is computed");\n'
                '        require(computed.getSerialVersionUID() == ObjectStreamClass.lookup(WithoutUid.class).getSerialVersionUID(), "exercise200 the computed uid is stable across lookups");\n'
                '        require(!hasField(declared, "cache"), "exercise200 the transient field stays out of the descriptor");\n'
                '        System.out.println("stampPresent=" + hasField(computed, "stamp"));\n'
            ),
        },
    ],
    "assertions": [
        "The added field appears in the serialization descriptor, so the change reached the stream shape.",
        "The changed class serializes three fields, so the legacy computedFields line moves from 2 to 3.",
        "The class with an explicit serialVersionUID keeps 42, so the explicit contract is unaffected.",
        "The default uid is still computed and is stable across two lookups.",
        "The transient field is still excluded from the descriptor.",
    ],
    "expectedStdout": (
        "declaredUid=42\n"
        "declaredFields=2\n"
        "declaredTransientSkipped=true\n"
        "computedNonZero=true\n"
        "computedStable=true\n"
        "computedFields=3\n"
        "simpleName=true\n"
        "stampPresent=true\n"
    ),
    "stdoutFacts": [
        {"label": "declaredUid=", "value": "42"},
        {"label": "declaredFields=", "value": "2"},
        {"label": "declaredTransientSkipped=", "value": "true"},
        {"label": "computedNonZero=", "value": "true"},
        {"label": "computedStable=", "value": "true"},
        {"label": "computedFields=", "value": "3"},
        {"label": "simpleName=", "value": "true"},
        {"label": "stampPresent=", "value": "true"},
    ],
    "decisions": [
        "The answer adds private long stamp to WithoutUid. The authored case adds exactly that field and nothing else.",
        "HONEST GAP: the required assertion that the default uid changes cannot be proved by a single-file case. The computed value depends on the class shape, and the gap text itself requires isolated compilations or loaders, which one Main class cannot provide. The case therefore asserts the causes it can observe: the field is in the descriptor, the field count grows to 3, and the uid stays non-zero and stable. The report records this as an unmet acceptance point instead of claiming it.",
        "Comparing two nested classes would not prove the point, because the class name is part of the computed uid, so any two differently named classes differ regardless of fields.",
        "The class with an explicit serialVersionUID is the control: it keeps 42 while the default uid is computed for the other class.",
        "The transient exclusion is asserted again, so the descriptor view is checked from both directions.",
    ],
    "taskWordingClarification": [
        "The prompt says adding a field necessarily changes the computed uid. The authored case records that claim as expected behaviour but cannot verify it in one JVM, and says so.",
    ],
}

SPECS["201"] = {
    "stdoutModel": "eight legacy println lines, four of which sit behind one match guard, plus three added lines",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": r'        Pattern date = Pattern.compile("(\\d{4})-(\\d{2})-(\\d{2})");' + "\n",
            "new": r'        Pattern date = Pattern.compile("(?<year>\\d{4})-(?<month>\\d{2})-(?<day>\\d{2})");' + "\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("findCount=" + count(pair, "a=1 b=2 c=3"));\n',
            "new": (
                '        System.out.println("findCount=" + count(pair, "a=1 b=2 c=3"));\n'
                '        require(matcher.group("year").equals("2024"), "exercise201 the named year group reads 2024");\n'
                '        require(matcher.group("month").equals("10"), "exercise201 the named month group reads 10");\n'
                '        require(matcher.group("day").equals("22"), "exercise201 the named day group reads 22");\n'
                '        require(matcher.groupCount() == 3, "exercise201 three capture groups remain after the rename");\n'
                '        Matcher shortInput = date.matcher("2024-10");\n'
                "        boolean noMatch = !shortInput.matches();\n"
                '        require(noMatch, "exercise201 a short input does not match the date pattern");\n'
                "        boolean namedGroupRefused = false;\n"
                "        try {\n"
                '            shortInput.group("year");\n'
                "        } catch (IllegalStateException error) {\n"
                "            namedGroupRefused = true;\n"
                "        }\n"
                '        require(namedGroupRefused, "exercise201 a named group is unavailable before a successful match");\n'
                '        System.out.println("namedYear=" + matcher.group("year"));\n'
                '        System.out.println("noMatch=" + noMatch);\n'
                '        System.out.println("staleGroupRefused=" + namedGroupRefused);\n'
            ),
        },
    ],
    "assertions": [
        "The named year, month and day groups read 2024, 10 and 22 from the recorded fixture.",
        "The capture group count stays 3, so the names replace the numbering without adding groups.",
        "A short input does not match the pattern, so the no-match branch is explicit.",
        "Reading a named group before a successful match throws IllegalStateException, which the case catches and asserts.",
        "The legacy numbered reads still work, so the renamed pattern keeps the numbering.",
    ],
    "expectedStdout": (
        "groupCount=3\n"
        "year=2024\n"
        "month=10\n"
        "day=22\n"
        "whole=2024-10-22\n"
        "kv=port:8080@0\n"
        "kv=timeout:30@10\n"
        "findCount=3\n"
        "namedYear=2024\n"
        "noMatch=true\n"
        "staleGroupRefused=true\n"
    ),
    "stdoutFacts": [
        {"label": "groupCount=", "value": "3"},
        {"label": "year=", "value": "2024"},
        {"label": "month=", "value": "10"},
        {"label": "day=", "value": "22"},
        {"label": "whole=", "value": "2024-10-22"},
        {"label": "findCount=", "value": "3"},
        {"label": "namedYear=", "value": "2024"},
        {"label": "noMatch=", "value": "true"},
        {"label": "staleGroupRefused=", "value": "true"},
    ],
    "decisions": [
        "The answer wraps the date pattern in named groups. The authored case renames the three groups and keeps the numbered reads, so the legacy lines still print 2024, 10 and 22.",
        "The regex escapes in the inventory are already decoded for Java source, so the pattern literal is copied as recorded and not unescaped again.",
        "The kv lines use the existing pair pattern, which already has named groups. Their start offsets are 0 and 10 because the semicolon sits at index 9.",
        "The no-match branch asserts that a named group is unavailable before a successful match, which is the documented Matcher state rule rather than a timing or platform fact.",
        "The fixture 2024-10-22 is the recorded one, so no new input is invented.",
    ],
    "taskWordingClarification": [
        "The prompt asks only for the named year read. The authored case also asserts the month and day names and the unchanged group count, because the rename touches all three groups.",
    ],
}

SPECS["190"] = {
    "stdoutModel": "seven legacy println lines plus two added lines, unchanged order",
    "ops": [
        {
            "operation": "unique-exact-replacement",
            "old": HELPER_ANCHOR,
            "new": HELPER_ANCHOR + "__HELPER__",
        },
        {
            "operation": "unique-exact-replacement",
            "old": "import java.security.MessageDigest;\n",
            "new": "import java.security.MessageDigest;\nimport java.security.NoSuchAlgorithmException;\n",
        },
        {
            "operation": "unique-exact-replacement",
            "old": (
                "    static boolean constantTimeEquals(byte[] left, byte[] right) {\n"
                "        if (left.length != right.length) {\n"
                "            return false;\n"
                "        }\n"
                "        int diff = 0;\n"
                "        for (int i = 0; i < left.length; i++) {\n"
                "            diff |= left[i] ^ right[i];\n"
                "        }\n"
                "        return diff == 0;\n"
                "    }\n"
            ),
            "new": (
                "    static boolean constantTimeEquals(byte[] left, byte[] right) {\n"
                "        if (left.length != right.length) {\n"
                "            return false;\n"
                "        }\n"
                "        int diff = 0;\n"
                "        for (int i = 0; i < left.length; i++) {\n"
                "            diff |= left[i] ^ right[i];\n"
                "        }\n"
                "        return diff == 0;\n"
                "    }\n"
                "\n"
                "    static byte[] sha256(byte[] data) {\n"
                "        try {\n"
                '            return MessageDigest.getInstance("SHA-256").digest(data);\n'
                "        } catch (NoSuchAlgorithmException error) {\n"
                "            throw new IllegalStateException(error);\n"
                "        }\n"
                "    }\n"
            ),
        },
        {
            "operation": "unique-exact-replacement",
            "old": '        System.out.println("manualShorter=" + constantTimeEquals(expected, shorter));\n',
            "new": (
                '        System.out.println("manualShorter=" + constantTimeEquals(expected, shorter));\n'
                "        byte[] expectedDigest = sha256(expected);\n"
                '        require(expectedDigest.length == 32, "exercise190 each digest is 32 bytes");\n'
                '        require(sha256(shorter).length == 32, "exercise190 a shorter input still yields 32 bytes");\n'
                '        require(MessageDigest.isEqual(expectedDigest, sha256(same)), "exercise190 equal inputs compare equal after hashing");\n'
                '        require(!MessageDigest.isEqual(expectedDigest, sha256(firstDiffers)), "exercise190 a first position difference is still detected");\n'
                '        require(!MessageDigest.isEqual(expectedDigest, sha256(shorter)), "exercise190 hashing a shorter input does not hide the difference");\n'
                '        System.out.println("digestSame=" + MessageDigest.isEqual(expectedDigest, sha256(expected)));\n'
                '        System.out.println("digestShorter=" + MessageDigest.isEqual(expectedDigest, sha256(shorter)));\n'
            ),
        },
    ],
    "assertions": [
        "Every digest is 32 bytes, including the digest of the shorter input, so the compared arrays always share a length.",
        "Hashing first still separates equal inputs from different inputs, so the semantics of the comparison survive.",
        "A difference at the first position and a difference at the last position are both still detected.",
        "A shorter input no longer produces a length mismatch, because its digest has the fixed size.",
        "The legacy manual helper and its length guard remain in the file, so the two approaches can be compared.",
    ],
    "expectedStdout": (
        "same=true\n"
        "firstDiffers=false\n"
        "lastDiffers=false\n"
        "shorter=false\n"
        "manualSame=true\n"
        "manualDiffers=false\n"
        "manualShorter=false\n"
        "digestSame=true\n"
        "digestShorter=false\n"
    ),
    "stdoutFacts": [
        {"label": "same=", "value": "true"},
        {"label": "firstDiffers=", "value": "false"},
        {"label": "lastDiffers=", "value": "false"},
        {"label": "shorter=", "value": "false"},
        {"label": "manualSame=", "value": "true"},
        {"label": "manualDiffers=", "value": "false"},
        {"label": "manualShorter=", "value": "false"},
        {"label": "digestSame=", "value": "true"},
        {"label": "digestShorter=", "value": "false"},
    ],
    "decisions": [
        "The primary source has no sha256 helper, so one is added. The gap text requires it.",
        "NoSuchAlgorithmException is checked and SHA-256 is mandatory on Java 17, so the helper wraps it in IllegalStateException rather than changing the main signature.",
        "The answer expression names sha256(left) and sha256(right) with byte array parameters. The authored case hashes the existing fixtures, so no new fixture is invented.",
        "The case does not claim that hashing first makes the whole operation constant time. The mapping cost still depends on input length, which the gap text states and the report records.",
        "The legacy manual helper is kept, so the length guard stays visible next to the digest approach.",
    ],
    "taskWordingClarification": [
        "The prompt asks to explain the benefit. The authored case shows the benefit that a run can check: fixed digest length removes the length mismatch. It does not encode a timing-security claim, which no check here can establish.",
    ],
}
