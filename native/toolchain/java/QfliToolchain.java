import com.sun.source.tree.ArrayTypeTree;
import com.sun.source.tree.ClassTree;
import com.sun.source.tree.CompilationUnitTree;
import com.sun.source.tree.IdentifierTree;
import com.sun.source.tree.MemberSelectTree;
import com.sun.source.tree.MethodTree;
import com.sun.source.tree.PrimitiveTypeTree;
import com.sun.source.tree.Tree;
import com.sun.source.tree.VariableTree;
import com.sun.source.util.JavacTask;
import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.FilterInputStream;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.StringWriter;
import java.nio.ByteBuffer;
import java.nio.channels.SeekableByteChannel;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CharsetEncoder;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.nio.file.FileVisitResult;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.OpenOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.SimpleFileVisitor;
import java.nio.file.attribute.BasicFileAttributes;
import java.nio.file.DirectoryStream;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.EnumSet;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.jar.Attributes;
import java.util.jar.JarFile;
import javax.lang.model.element.Modifier;
import javax.tools.Diagnostic;
import javax.tools.DiagnosticCollector;
import javax.tools.JavaCompiler;
import javax.tools.JavaFileObject;
import javax.tools.StandardJavaFileManager;
import javax.tools.ToolProvider;

/** Internal Java 17 toolchain helper; invoked only by the installed Java launcher. */
public final class QfliToolchain {
  private static final long MAX_SNAPSHOT_BYTES = 33_554_432L;
  private static final int MAX_SNAPSHOT_FILES = 4096;
  private static final int MAX_PATH_BYTES = 240;
  private static final int MAX_PATH_COMPONENTS = 64;
  private static final long MAX_CLASS_BYTES = 33_554_432L;
  private static final int JAVA_17_CLASS_MAJOR = 61;
  private static final String MAIN_DESCRIPTOR = "([Ljava/lang/String;)V";

  private QfliToolchain() {}

  public static void main(String[] args) {
    int code;
    try {
      code = run(args);
    } catch (CompilationFailed ignored) {
      code = 1;
    } catch (Exception failure) {
      error("QfliToolchain: " + safeMessage(failure));
      code = 1;
    }
    if (code != 0) {
      System.exit(code);
    }
  }

  private static int run(String[] args) throws Exception {
    if (args.length == 5 && ("compile".equals(args[0]) || "compile-only".equals(args[0]))) {
      compile(args[1], args[2], args[3], args[4], "compile".equals(args[0]));
      return 0;
    }
    if (args.length == 4 && "class-main".equals(args[0])) {
      inspectClass(args[1], args[2], args[3]);
      return 0;
    }
    error("QfliToolchain: invalid internal arguments");
    return 2;
  }

  private static void compile(
      String projectRootArg, String entryArg, String classesOutputArg, String resultArg,
      boolean requireMain) throws Exception {
    Path root = canonicalProjectRoot(projectRootArg);
    validateRelativePath(entryArg, ".java");
    Snapshot snapshot = inspectSnapshot(root);
    Path entry = resolveSnapshotFile(root, entryArg, snapshot.files);
    if (!entryArg.endsWith(".java")) {
      throw new IOException("entry must be a Java source file");
    }
    List<Path> sources = new ArrayList<>();
    List<Path> jars = new ArrayList<>();
    for (Path file : snapshot.files) {
      String relative = slashPath(root.relativize(file));
      if (relative.endsWith(".java")) {
        sources.add(file);
      }
      if (isProjectLibraryJar(relative)) {
        jars.add(file);
      }
    }
    sources.sort(Comparator.comparing(Path::toString));
    jars.sort(Comparator.comparing(Path::toString));
    if (sources.isEmpty() || !sources.contains(entry)) {
      throw new IOException("entry is not part of the source snapshot");
    }

    Path outputArg = Paths.get(classesOutputArg).toAbsolutePath();
    ensurePathHasNoSymlink(outputArg);
    Path output = outputArg.normalize();
    requireDisjoint(root, output);
    createDirectoriesSafely(output);
    requireEmptyDirectory(output);
    Path resultArgPath = Paths.get(resultArg).toAbsolutePath();
    ensurePathHasNoSymlink(resultArgPath);
    Path result = resultArgPath.normalize();
    requireWithin(output, result);
    if (requireMain) {
      ensurePathHasNoSymlink(result);
    }

    String mainClass = requireMain ? identifySourceMain(entry) : null;
    compileSources(sources, jars, output);
    if (requireMain) {
      String internalName = mainClass.replace('.', '/');
      readClassIdentity(output.resolve(internalName + ".class"), internalName);
      publishMainClass(result, output, mainClass);
    }
  }

  private static void inspectClass(String projectRootArg, String entryArg, String resultArg)
      throws Exception {
    Path root = canonicalProjectRoot(projectRootArg);
    validateRelativePath(entryArg, ".class");
    Snapshot snapshot = inspectSnapshot(root);
    Path classFile = resolveSnapshotFile(root, entryArg, snapshot.files);
    BasicFileAttributes attrs = Files.readAttributes(classFile, BasicFileAttributes.class,
        LinkOption.NOFOLLOW_LINKS);
    if (!attrs.isRegularFile() || attrs.size() <= 0 || attrs.size() > MAX_CLASS_BYTES) {
      throw new IOException("class file is not a bounded regular file");
    }
    String pathInternalName = entryArg.substring(0, entryArg.length() - ".class".length());
    ClassIdentity identity = readClassIdentity(classFile, pathInternalName);
    Path resultArgPath = Paths.get(resultArg).toAbsolutePath();
    ensurePathHasNoSymlink(resultArgPath);
    Path result = resultArgPath.normalize();
    requireMetadataOutside(root, result);
    Path output = result.getParent();
    if (output == null || !Files.isDirectory(output, LinkOption.NOFOLLOW_LINKS)) {
      throw new IOException("result output directory does not exist");
    }
    requireDisjoint(root, output);
    publishMainClass(result, output, identity.binaryName);
  }

  private static Path canonicalProjectRoot(String rootArg) throws IOException {
    Path supplied = Paths.get(rootArg).toAbsolutePath();
    ensurePathHasNoSymlink(supplied);
    Path root = supplied.normalize().toRealPath();
    if (!Files.isDirectory(root, LinkOption.NOFOLLOW_LINKS)) {
      throw new IOException("project root is not a directory");
    }
    return root;
  }

  private static Snapshot inspectSnapshot(Path root) throws IOException {
    List<Path> files = new ArrayList<>();
    long[] totalBytes = {0};
    int[] fileCount = {0};
    Files.walkFileTree(root, EnumSet.noneOf(java.nio.file.FileVisitOption.class),
        Integer.MAX_VALUE, new SimpleFileVisitor<>() {
          @Override
          public FileVisitResult preVisitDirectory(Path dir, BasicFileAttributes attrs)
              throws IOException {
            if (!attrs.isDirectory() || attrs.isSymbolicLink()) {
              throw new IOException("snapshot contains a symbolic link or non-directory path");
            }
            if (!dir.equals(root)) {
              validateRelativePath(slashPath(root.relativize(dir)), null);
            }
            return FileVisitResult.CONTINUE;
          }

          @Override
          public FileVisitResult visitFile(Path file, BasicFileAttributes attrs)
              throws IOException {
            String relative = slashPath(root.relativize(file));
            validateRelativePath(relative, null);
            if (attrs.isSymbolicLink() || !attrs.isRegularFile()) {
              throw new IOException("snapshot contains a symbolic link or non-regular file");
            }
            fileCount[0]++;
            if (fileCount[0] > MAX_SNAPSHOT_FILES) {
              throw new IOException("snapshot file limit exceeded");
            }
            long size = attrs.size();
            if (size < 0 || totalBytes[0] > MAX_SNAPSHOT_BYTES - size) {
              throw new IOException("snapshot byte limit exceeded");
            }
            totalBytes[0] += size;
            if (isProjectLibraryJar(relative)) {
              rejectManifestClassPath(file);
            }
            files.add(file);
            return FileVisitResult.CONTINUE;
          }

          @Override
          public FileVisitResult visitFileFailed(Path file, IOException failure)
              throws IOException {
            throw new IOException("snapshot cannot be read", failure);
          }
        });
    files.sort(Comparator.comparing(Path::toString));
    return new Snapshot(files, totalBytes[0]);
  }

  private static Path resolveSnapshotFile(Path root, String relative, List<Path> snapshotFiles)
      throws IOException {
    Path file = root.resolve(relative.replace('/', java.io.File.separatorChar)).normalize();
    if (!file.startsWith(root) || file.equals(root)) {
      throw new IOException("path escapes project root");
    }
    ensurePathHasNoSymlink(file);
    if (!Files.isRegularFile(file, LinkOption.NOFOLLOW_LINKS)) {
      throw new IOException("entry is not a regular file");
    }
    if (snapshotFiles != null && !snapshotFiles.contains(file)) {
      throw new IOException("entry is not part of the source snapshot");
    }
    return file;
  }

  private static void validateRelativePath(String value, String requiredSuffix)
      throws IOException {
    if (value == null || value.isEmpty() || value.startsWith("/")
        || value.indexOf('\\') >= 0 || value.indexOf(':') >= 0) {
      throw new IOException("path is not canonical and relative");
    }
    byte[] encoded;
    try {
      CharsetEncoder encoder = StandardCharsets.UTF_8.newEncoder()
          .onMalformedInput(CodingErrorAction.REPORT)
          .onUnmappableCharacter(CodingErrorAction.REPORT);
      ByteBuffer buffer = encoder.encode(java.nio.CharBuffer.wrap(value));
      encoded = new byte[buffer.remaining()];
      buffer.get(encoded);
    } catch (CharacterCodingException invalidUnicode) {
      throw new IOException("path is not valid Unicode", invalidUnicode);
    }
    if (encoded.length > MAX_PATH_BYTES) {
      throw new IOException("path byte limit exceeded");
    }
    String[] components = value.split("/", -1);
    if (components.length == 0 || components.length > MAX_PATH_COMPONENTS) {
      throw new IOException("path component limit exceeded");
    }
    for (String component : components) {
      if (component.isEmpty() || ".".equals(component) || "..".equals(component)) {
        throw new IOException("path contains a non-canonical component");
      }
      for (int i = 0; i < component.length(); i++) {
        char c = component.charAt(i);
        if (c <= 0x1f || c == 0x7f) {
          throw new IOException("path contains a control character");
        }
      }
    }
    if (requiredSuffix != null && !value.endsWith(requiredSuffix)) {
      throw new IOException("entry has the wrong file type");
    }
  }

  private static String slashPath(Path path) {
    return path.toString().replace(java.io.File.separatorChar, '/');
  }

  private static void validateBinaryName(String binaryName) throws IOException {
    if (binaryName.isEmpty() || binaryName.startsWith("-") || binaryName.startsWith("@")
        || binaryName.indexOf(13) >= 0 || binaryName.indexOf(10) >= 0
        || binaryName.indexOf(0) >= 0) {
      throw new IOException("class binary name is not a safe Java launcher name");
    }
    int segmentStart = 0;
    for (int offset = 0; offset < binaryName.length();) {
      int codePoint = binaryName.codePointAt(offset);
      if (codePoint == '.') {
        if (offset == segmentStart) {
          throw new IOException("class binary name has an empty identifier");
        }
        segmentStart = offset + 1;
      } else if (offset == segmentStart) {
        if (!Character.isJavaIdentifierStart(codePoint)) {
          throw new IOException("class binary name has an invalid identifier");
        }
      } else if (!Character.isJavaIdentifierPart(codePoint)) {
        throw new IOException("class binary name has an invalid identifier");
      }
      offset += Character.charCount(codePoint);
    }
    if (segmentStart == binaryName.length()) {
      throw new IOException("class binary name has an empty identifier");
    }
  }

  private static boolean isProjectLibraryJar(String relative) {
    return (relative.startsWith("lib/") || relative.startsWith("libs/"))
        && relative.endsWith(".jar");
  }

  private static void rejectManifestClassPath(Path jarPath) throws IOException {
    try (JarFile jar = new JarFile(jarPath.toFile(), false)) {
      java.util.jar.Manifest manifest = jar.getManifest();
      if (manifest != null) {
        String classPath = manifest.getMainAttributes().getValue(Attributes.Name.CLASS_PATH);
        if (classPath != null && !classPath.isEmpty()) {
          throw new IOException("project library JAR manifest Class-Path is not allowed");
        }
      }
    }
  }

  private static String identifySourceMain(Path entry) throws Exception {
    JavaCompiler compiler = requireCompiler();
    DiagnosticCollector<JavaFileObject> diagnostics = new DiagnosticCollector<>();
    StringWriter output = new StringWriter();
    try (StandardJavaFileManager manager =
        compiler.getStandardFileManager(diagnostics, Locale.ROOT, StandardCharsets.UTF_8)) {
      Iterable<? extends JavaFileObject> entryObjects =
          manager.getJavaFileObjectsFromPaths(List.of(entry));
      JavaCompiler.CompilationTask task = compiler.getTask(
          output, manager, diagnostics, List.of("--release", "17", "-proc:none",
              "-encoding", "UTF-8"), null, entryObjects);
      if (!(task instanceof JavacTask javacTask)) {
        throw new IOException("javac AST parser is unavailable");
      }
      List<CompilationUnitTree> units = new ArrayList<>();
      javacTask.parse().forEach(units::add);
      writeCompilerOutput(output, diagnostics);
      if (hasErrors(diagnostics)) {
        throw new CompilationFailed();
      }
      if (units.size() != 1) {
        throw new IOException("entry did not produce one compilation unit");
      }
      CompilationUnitTree unit = units.get(0);
      String packageName = unit.getPackageName() == null
          ? "" : expressionName(unit.getPackageName());
      Set<String> candidates = new HashSet<>();
      for (Tree declaration : unit.getTypeDecls()) {
        if (declaration instanceof ClassTree type && hasJava17Main(type)) {
          String simpleName = type.getSimpleName().toString();
          if (simpleName.isEmpty()) {
            continue;
          }
          candidates.add(packageName.isEmpty() ? simpleName : packageName + "." + simpleName);
        }
      }
      if (candidates.size() != 1) {
        throw new IOException("entry must declare exactly one public static main class");
      }
      return candidates.iterator().next();
    }
  }

  private static boolean hasJava17Main(ClassTree type) throws IOException {
    for (Tree member : type.getMembers()) {
      if (!(member instanceof MethodTree method) || !"main".contentEquals(method.getName())) {
        continue;
      }
      Set<Modifier> flags = method.getModifiers().getFlags();
      if (!flags.contains(Modifier.PUBLIC) || !flags.contains(Modifier.STATIC)
          || method.getParameters().size() != 1
          || !(method.getReturnType() instanceof PrimitiveTypeTree returnType)
          || returnType.getPrimitiveTypeKind() != javax.lang.model.type.TypeKind.VOID) {
        continue;
      }
      VariableTree parameter = method.getParameters().get(0);
      if (!(parameter.getType() instanceof ArrayTypeTree array)) {
        continue;
      }
      if (!(array.getType() instanceof IdentifierTree)
          && !(array.getType() instanceof MemberSelectTree)) {
        continue;
      }
      String component = expressionName(array.getType());
      if ("String".equals(component) || "java.lang.String".equals(component)) {
        return true;
      }
    }
    return false;
  }

  private static String expressionName(Tree expression) throws IOException {
    if (expression instanceof IdentifierTree identifier) {
      return identifier.getName().toString();
    }
    if (expression instanceof MemberSelectTree selected) {
      String prefix = expressionName(selected.getExpression());
      return prefix + "." + selected.getIdentifier();
    }
    throw new IOException("javac returned an unsupported name tree");
  }

  private static void compileSources(List<Path> sources, List<Path> jars, Path outputDir)
      throws Exception {
    JavaCompiler compiler = requireCompiler();
    DiagnosticCollector<JavaFileObject> diagnostics = new DiagnosticCollector<>();
    StringWriter output = new StringWriter();
    List<String> options = new ArrayList<>(List.of(
        "--release", "17", "-proc:none", "-encoding", "UTF-8", "-d", outputDir.toString()));
    List<String> classPath = new ArrayList<>();
    for (Path jar : jars) {
      classPath.add(jar.toString());
    }
    // A dedicated output directory prevents javac from inheriting the child cwd as a classpath.
    classPath.add(outputDir.toString());
    options.add("-classpath");
    options.add(String.join(java.io.File.pathSeparator, classPath));
    try (StandardJavaFileManager manager =
        compiler.getStandardFileManager(diagnostics, Locale.ROOT, StandardCharsets.UTF_8)) {
      Iterable<? extends JavaFileObject> units = manager.getJavaFileObjectsFromPaths(sources);
      boolean success = compiler.getTask(output, manager, diagnostics, options, null, units).call();
      writeCompilerOutput(output, diagnostics);
      if (!success) {
        throw new CompilationFailed();
      }
    }
  }

  private static JavaCompiler requireCompiler() throws IOException {
    JavaCompiler compiler = ToolProvider.getSystemJavaCompiler();
    if (compiler == null) {
      throw new IOException("the installed JDK compiler is unavailable");
    }
    return compiler;
  }

  private static boolean hasErrors(DiagnosticCollector<JavaFileObject> diagnostics) {
    return diagnostics.getDiagnostics().stream()
        .anyMatch(diagnostic -> diagnostic.getKind() == Diagnostic.Kind.ERROR);
  }

  private static void writeCompilerOutput(
      StringWriter output, DiagnosticCollector<JavaFileObject> diagnostics) {
    String rendered = output.toString();
    if (!rendered.isEmpty()) {
      System.err.print(rendered);
      if (!rendered.endsWith("\n")) {
        System.err.println();
      }
    }
    for (Diagnostic<? extends JavaFileObject> diagnostic : diagnostics.getDiagnostics()) {
      System.err.println(diagnostic.toString());
    }
    System.err.flush();
  }

  private static ClassIdentity readClassIdentity(Path classFile, String pathInternalName)
      throws IOException {
    try (DataInputStream input = new DataInputStream(new BufferedInputStream(
        new BoundedInputStream(Files.newInputStream(classFile, LinkOption.NOFOLLOW_LINKS),
            MAX_CLASS_BYTES)))) {
      if (input.readInt() != 0xCAFEBABE) {
        throw new IOException("class file has an invalid magic value");
      }
      int minor = input.readUnsignedShort();
      int major = input.readUnsignedShort();
      if (major < 45 || major > JAVA_17_CLASS_MAJOR
          || (major == JAVA_17_CLASS_MAJOR && minor == 0xffff)) {
        throw new IOException("class file requires an unsupported Java release");
      }
      int constantPoolCount = input.readUnsignedShort();
      if (constantPoolCount < 2) {
        throw new IOException("class file constant pool is invalid");
      }
      byte[] tags = new byte[constantPoolCount];
      String[] utf8 = new String[constantPoolCount];
      int[] classNames = new int[constantPoolCount];
      for (int i = 1; i < constantPoolCount; i++) {
        int tag = input.readUnsignedByte();
        tags[i] = (byte) tag;
        switch (tag) {
          case 1 -> utf8[i] = input.readUTF();
          case 3, 4 -> input.skipNBytes(4);
          case 5, 6 -> {
            input.skipNBytes(8);
            if (++i >= constantPoolCount) {
              throw new IOException("class file has an invalid wide constant-pool entry");
            }
            tags[i] = 0;
          }
          case 7 -> classNames[i] = input.readUnsignedShort();
          case 8, 16, 19, 20 -> input.skipNBytes(2);
          case 9, 10, 11, 12, 17, 18 -> input.skipNBytes(4);
          case 15 -> input.skipNBytes(3);
          default -> throw new IOException("class file contains an unknown constant-pool tag");
        }
      }
      input.readUnsignedShort(); // access_flags
      int thisClass = input.readUnsignedShort();
      input.readUnsignedShort(); // super_class
      String internalName = className(thisClass, tags, classNames, utf8);
      String binaryName = internalName.replace('/', '.');
      validateBinaryName(binaryName);
      String internalNameForPath = binaryName.replace('.', '/');
      if (!internalName.equals(internalNameForPath)) {
        throw new IOException("class file has an invalid internal binary name");
      }
      if (!pathInternalName.equals(internalNameForPath)
          && !pathInternalName.endsWith("/" + internalNameForPath)) {
        throw new IOException("class path does not match the class binary name");
      }
      int interfaces = input.readUnsignedShort();
      input.skipNBytes(2L * interfaces);
      skipMembers(input, utf8, tags, classNames, constantPoolCount, false);
      boolean hasMain = skipMembers(input, utf8, tags, classNames, constantPoolCount, true);
      int classAttributes = input.readUnsignedShort();
      skipAttributes(input, classAttributes);
      if (input.read() != -1) {
        throw new IOException("class file has trailing data");
      }
      if (!hasMain) {
        throw new IOException("class file lacks a public static main method");
      }
      return new ClassIdentity(binaryName);
    } catch (java.io.EOFException truncated) {
      throw new IOException("class file is truncated", truncated);
    }
  }

  private static boolean skipMembers(DataInputStream input, String[] utf8, byte[] tags,
      int[] classNames, int constantPoolCount, boolean inspectMethods) throws IOException {
    int count = input.readUnsignedShort();
    boolean hasMain = false;
    for (int i = 0; i < count; i++) {
      int access = input.readUnsignedShort();
      int nameIndex = input.readUnsignedShort();
      int descriptorIndex = input.readUnsignedShort();
      String name = utf8Constant(nameIndex, utf8, tags, constantPoolCount);
      String descriptor = utf8Constant(descriptorIndex, utf8, tags, constantPoolCount);
      int attributeCount = input.readUnsignedShort();
      if (inspectMethods && "main".equals(name) && MAIN_DESCRIPTOR.equals(descriptor)
          && (access & 0x0001) != 0 && (access & 0x0008) != 0) {
        hasMain = true;
      }
      skipAttributes(input, attributeCount);
    }
    return hasMain;
  }

  private static void skipAttributes(DataInputStream input, int count) throws IOException {
    for (int i = 0; i < count; i++) {
      input.readUnsignedShort(); // attribute_name_index
      long length = Integer.toUnsignedLong(input.readInt());
      input.skipNBytes(length);
    }
  }

  private static String className(int classIndex, byte[] tags, int[] classNames, String[] utf8)
      throws IOException {
    if (classIndex <= 0 || classIndex >= tags.length || tags[classIndex] != 7) {
      throw new IOException("class file has an invalid this_class index");
    }
    return utf8Constant(classNames[classIndex], utf8, tags, tags.length);
  }

  private static String utf8Constant(int index, String[] utf8, byte[] tags, int count)
      throws IOException {
    if (index <= 0 || index >= count || tags[index] != 1 || utf8[index] == null) {
      throw new IOException("class file has an invalid UTF-8 constant index");
    }
    return utf8[index];
  }

  private static void publishMainClass(Path result, Path outputDir, String mainClass)
      throws IOException {
    if (!result.startsWith(outputDir) || result.equals(outputDir)) {
      throw new IOException("main-class result must be under the output directory");
    }
    Path parent = result.getParent();
    if (parent == null) {
      throw new IOException("main-class result has no parent directory");
    }
    createDirectoriesSafely(parent);
    ensurePathHasNoSymlink(result);
    byte[] metadata = (mainClass + "\n").getBytes(StandardCharsets.UTF_8);
    Set<OpenOption> options = Set.of(
        java.nio.file.StandardOpenOption.CREATE_NEW,
        java.nio.file.StandardOpenOption.WRITE,
        LinkOption.NOFOLLOW_LINKS);
    boolean created = false;
    try (SeekableByteChannel channel = Files.newByteChannel(result, options)) {
      created = true;
      ByteBuffer buffer = ByteBuffer.wrap(metadata);
      while (buffer.hasRemaining()) {
        channel.write(buffer);
      }
      if (channel instanceof java.nio.channels.FileChannel fileChannel) {
        fileChannel.force(true);
      }
    } catch (IOException failure) {
      if (created) {
        try {
          Files.deleteIfExists(result);
        } catch (IOException cleanupFailure) {
          failure.addSuppressed(cleanupFailure);
        }
      }
      throw failure;
    }
  }

  private static void createDirectoriesSafely(Path directory) throws IOException {
    Path absolute = directory.toAbsolutePath().normalize();
    Path current = absolute.getRoot();
    if (current == null) {
      throw new IOException("output path is not absolute");
    }
    for (Path component : absolute) {
      current = current.resolve(component);
      if (Files.exists(current, LinkOption.NOFOLLOW_LINKS)) {
        BasicFileAttributes attrs = Files.readAttributes(
            current, BasicFileAttributes.class, LinkOption.NOFOLLOW_LINKS);
        if (attrs.isSymbolicLink() || !attrs.isDirectory()) {
          throw new IOException("output path contains a non-directory or symbolic link");
        }
      } else {
        Files.createDirectory(current);
      }
    }
  }

  private static void ensurePathHasNoSymlink(Path path) throws IOException {
    Path absolute = path.toAbsolutePath();
    Path current = absolute.getRoot();
    if (current == null) {
      throw new IOException("path is not absolute");
    }
    for (Path component : absolute) {
      current = current.resolve(component);
      if (Files.exists(current, LinkOption.NOFOLLOW_LINKS)) {
        BasicFileAttributes attrs = Files.readAttributes(
            current, BasicFileAttributes.class, LinkOption.NOFOLLOW_LINKS);
        if (attrs.isSymbolicLink()) {
          throw new IOException("path contains a symbolic link");
        }
      }
    }
  }

  private static void requireEmptyDirectory(Path directory) throws IOException {
    try (DirectoryStream<Path> contents = Files.newDirectoryStream(directory)) {
      if (contents.iterator().hasNext()) {
        throw new IOException("classes output directory must be empty");
      }
    }
  }

  private static void requireWithin(Path root, Path child) throws IOException {
    if (!child.startsWith(root) || child.equals(root)) {
      throw new IOException("result file must be under classes output");
    }
    String relative = slashPath(root.relativize(child));
    validateRelativePath(relative, null);
  }

  private static void requireMetadataOutside(Path projectRoot, Path result) throws IOException {
    ensurePathHasNoSymlink(result);
    Path parent = result.getParent();
    if (parent == null) {
      throw new IOException("main-class result has no parent directory");
    }
    if (result.startsWith(projectRoot)) {
      throw new IOException("main-class result must be outside the project snapshot");
    }
  }

  private static void requireDisjoint(Path projectRoot, Path output) throws IOException {
    ensurePathHasNoSymlink(output);
    if (output.startsWith(projectRoot) || projectRoot.startsWith(output)) {
      throw new IOException("output directory must be separate from the project snapshot");
    }
  }

  private static String safeMessage(Exception failure) {
    String message = failure.getMessage();
    return message == null || message.isBlank() ? "operation failed" : message;
  }

  private static void error(String message) {
    try {
      OutputStreamWriter writer = new OutputStreamWriter(System.err, StandardCharsets.UTF_8);
      writer.write(message);
      writer.write('\n');
      writer.flush();
    } catch (IOException ignored) {
      // There is no useful recovery when the parent closes stderr.
    }
  }

  private record Snapshot(List<Path> files, long bytes) {}

  private record ClassIdentity(String binaryName) {}

  private static final class BoundedInputStream extends FilterInputStream {
    private final long maximum;
    private long count;

    BoundedInputStream(java.io.InputStream input, long maximum) {
      super(input);
      this.maximum = maximum;
    }

    @Override
    public int read() throws IOException {
      int value = in.read();
      if (value >= 0 && ++count > maximum) {
        throw new IOException("class file exceeds the byte limit");
      }
      return value;
    }

    @Override
    public long skip(long amount) throws IOException {
      if (amount <= 0) {
        return 0;
      }
      byte[] buffer = new byte[(int) Math.min(amount, 8192L)];
      long skipped = 0;
      while (skipped < amount) {
        int next = read(buffer, 0, (int) Math.min(buffer.length, amount - skipped));
        if (next < 0) {
          break;
        }
        skipped += next;
      }
      return skipped;
    }

    @Override
    public int read(byte[] buffer, int offset, int length) throws IOException {
      if (length == 0) {
        return 0;
      }
      if (count >= maximum) {
        int extra = in.read();
        if (extra < 0) {
          return -1;
        }
        count++;
        throw new IOException("class file exceeds the byte limit");
      }
      int allowed = (int) Math.min(length, maximum - count);
      int read = in.read(buffer, offset, allowed);
      if (read > 0) {
        count += read;
      }
      return read;
    }
  }

  private static final class CompilationFailed extends Exception {
    private static final long serialVersionUID = 1L;
  }
}
