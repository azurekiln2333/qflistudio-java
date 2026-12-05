import com.android.tools.apk.analyzer.BinaryXmlParser;
import com.google.devrel.gmscore.tools.apk.arsc.BinaryResourceFile;
import com.google.devrel.gmscore.tools.apk.arsc.BinaryResourceValue;
import com.google.devrel.gmscore.tools.apk.arsc.Chunk;
import com.google.devrel.gmscore.tools.apk.arsc.StringPoolChunk;
import com.google.devrel.gmscore.tools.apk.arsc.XmlAttribute;
import com.google.devrel.gmscore.tools.apk.arsc.XmlCdataChunk;
import com.google.devrel.gmscore.tools.apk.arsc.XmlChunk;
import com.google.devrel.gmscore.tools.apk.arsc.XmlEndElementChunk;
import com.google.devrel.gmscore.tools.apk.arsc.XmlNamespaceChunk;
import com.google.devrel.gmscore.tools.apk.arsc.XmlNamespaceEndChunk;
import com.google.devrel.gmscore.tools.apk.arsc.XmlNamespaceStartChunk;
import com.google.devrel.gmscore.tools.apk.arsc.XmlResourceMapChunk;
import com.google.devrel.gmscore.tools.apk.arsc.XmlStartElementChunk;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

import javax.xml.XMLConstants;
import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.transform.OutputKeys;
import javax.xml.transform.Transformer;
import javax.xml.transform.TransformerFactory;
import javax.xml.transform.dom.DOMSource;
import javax.xml.transform.stream.StreamResult;

import org.w3c.dom.Document;
import org.w3c.dom.Element;

/** Decode AndroidManifest.xml with the SDK structured binary-resource parser. */
public final class QfliApkManifestDecoder {
  private static final int MAX_MANIFEST_BYTES = 1024 * 1024;
  private static final int MAX_DIAGNOSTIC_BYTES = 2048;
  private static final String XMLNS = XMLConstants.XMLNS_ATTRIBUTE_NS_URI;

  private static final class BoundedManifestOutputStream extends OutputStream {
    private final ByteArrayOutputStream buffer = new ByteArrayOutputStream(8192);

    @Override
    public void write(int value) throws IOException {
      requireCapacity(1);
      buffer.write(value);
    }

    @Override
    public void write(byte[] bytes, int offset, int length) throws IOException {
      if (offset < 0 || length < 0 || offset > bytes.length - length) {
        throw new IndexOutOfBoundsException();
      }
      requireCapacity(length);
      buffer.write(bytes, offset, length);
    }

    private void requireCapacity(int count) throws IOException {
      if (count > MAX_MANIFEST_BYTES - buffer.size()) {
        throw new IOException("decoded Android manifest exceeds its byte limit");
      }
    }

    int size() {
      return buffer.size();
    }

    void writeTo(OutputStream target) throws IOException {
      buffer.writeTo(target);
    }
  }

  private static final class Namespace {
    final String prefix;
    final String uri;

    Namespace(String prefix, String uri) {
      this.prefix = prefix;
      this.uri = uri;
    }
  }

  private static final class Decoder {
    final Document document;
    final Deque<Element> elements = new ArrayDeque<>();
    final Deque<Namespace> namespaces = new ArrayDeque<>();
    final Map<String, String> prefixByUri = new LinkedHashMap<>();
    final Map<String, String> uriByPrefix = new HashMap<>();
    final List<Namespace> pendingNamespaces = new ArrayList<>();
    StringPoolChunk stringPool;
    Element root;

    Decoder(Document document) {
      this.document = document;
    }

    void decode(XmlChunk xml) {
      for (Chunk chunk : xml.getChunks().values()) {
        decodeChunk(chunk);
      }
      if (!elements.isEmpty() || root == null) {
        fail("unbalanced or empty Android XML document");
      }
      if (!namespaces.isEmpty() || !pendingNamespaces.isEmpty()) {
        fail("unbalanced XML namespace scope");
      }
    }

    void decodeChunk(Chunk chunk) {
      if (chunk instanceof StringPoolChunk) {
        if (stringPool != null) {
          fail("Android XML contains multiple string pools");
        }
        stringPool = (StringPoolChunk) chunk;
        return;
      }
      if (chunk instanceof XmlResourceMapChunk) {
        return;
      }
      if (chunk instanceof XmlNamespaceStartChunk) {
        XmlNamespaceChunk namespace = (XmlNamespaceChunk) chunk;
        String prefix = namespace.getPrefix();
        String uri = namespace.getUri();
        if (uri.isEmpty() || uriByPrefix.containsKey(prefix)) {
          fail("invalid or duplicate XML namespace declaration");
        }
        Namespace value = new Namespace(prefix, uri);
        namespaces.push(value);
        prefixByUri.put(uri, prefix);
        uriByPrefix.put(prefix, uri);
        pendingNamespaces.add(value);
        return;
      }
      if (chunk instanceof XmlNamespaceEndChunk) {
        XmlNamespaceChunk namespace = (XmlNamespaceChunk) chunk;
        String prefix = namespace.getPrefix();
        String uri = namespace.getUri();
        if (namespaces.isEmpty() || !namespaces.peek().prefix.equals(prefix)
            || !namespaces.peek().uri.equals(uri)) {
          fail("unbalanced XML namespace scope");
        }
        namespaces.pop();
        uriByPrefix.remove(prefix);
        prefixByUri.remove(uri);
        return;
      }
      if (chunk instanceof XmlStartElementChunk) {
        start((XmlStartElementChunk) chunk);
        return;
      }
      if (chunk instanceof XmlEndElementChunk) {
        end((XmlEndElementChunk) chunk);
        return;
      }
      if (chunk instanceof XmlCdataChunk) {
        XmlCdataChunk cdata = (XmlCdataChunk) chunk;
        if (cdata.getResourceValue().type() != BinaryResourceValue.Type.STRING) {
          fail("Android XML contains indirect character data");
        }
        if (elements.isEmpty()) {
          fail("Android XML character data is outside an element");
        }
        elements.peek().appendChild(document.createTextNode(cdata.getRawValue()));
        return;
      }
      fail("unsupported Android XML chunk: " + chunk.getClass().getSimpleName());
    }

    void start(XmlStartElementChunk start) {
      String uri = start.getNamespace();
      String name = requireName(start.getName(), "element");
      String prefix = prefixFor(uri);
      String qualified = prefix.isEmpty() ? name : prefix + ":" + name;
      Element element = uri.isEmpty() ? document.createElement(qualified)
          : document.createElementNS(uri, qualified);
      Map<String, String> seen = new HashMap<>();
      for (Namespace namespace : pendingNamespaces) {
        String declaration = namespace.prefix.isEmpty() ? "xmlns" : "xmlns:" + namespace.prefix;
        element.setAttributeNS(XMLNS, declaration, namespace.uri);
      }
      pendingNamespaces.clear();
      for (XmlAttribute attribute : start.getAttributes()) {
        String attributeName = requireName(attribute.name(), "attribute");
        String attributeUri = attribute.namespace();
        String key = attributeUri + "\u0000" + attributeName;
        if (seen.put(key, key) != null) {
          fail("duplicate expanded XML attribute: " + key);
        }
        String value = attributeValue(attribute, attributeName);
        String attributePrefix = prefixFor(attributeUri);
        String qualifiedAttribute = attributePrefix.isEmpty() ? attributeName
            : attributePrefix + ":" + attributeName;
        if (attributeUri.isEmpty()) {
          element.setAttribute(qualifiedAttribute, value);
        } else {
          element.setAttributeNS(attributeUri, qualifiedAttribute, value);
        }
      }
      if (elements.isEmpty()) {
        if (root != null) {
          fail("multiple Android XML roots");
        }
        root = element;
        document.appendChild(element);
      } else {
        elements.peek().appendChild(element);
      }
      elements.push(element);
    }

    String attributeValue(XmlAttribute attribute, String name) {
      switch (attribute.typedValue().type()) {
        case STRING:
        case FLOAT:
        case DIMENSION:
        case FRACTION:
        case INT_DEC:
        case INT_HEX:
        case INT_BOOLEAN:
        case INT_COLOR_ARGB8:
        case INT_COLOR_RGB8:
        case INT_COLOR_ARGB4:
        case INT_COLOR_RGB4:
          break;
        case REFERENCE:
        case ATTRIBUTE:
        case DYNAMIC_REFERENCE:
        case DYNAMIC_ATTRIBUTE:
          fail("Android XML attribute uses an indirect/resource value: " + name);
          break;
        default:
          fail("Android XML attribute uses an unsupported value type: " + name);
      }
      if (attribute.rawValueIndex() >= 0) {
        return attribute.rawValue();
      }
      if (attribute.typedValue().type() == BinaryResourceValue.Type.STRING) {
        int index = attribute.typedValue().data();
        if (stringPool == null || index < 0 || index >= stringPool.getStringCount()) {
          fail("Android XML attribute has an invalid string value: " + name);
        }
        return stringPool.getString(index);
      }
      // SDK scalar formatting, not ResourceValue.toString() diagnostic text.
      return BinaryXmlParser.formatValue(attribute.typedValue(), stringPool);
    }

    void end(XmlEndElementChunk end) {
      if (elements.isEmpty()) {
        fail("unexpected Android XML end element");
      }
      Element open = elements.pop();
      String name = open.getLocalName() == null ? open.getNodeName() : open.getLocalName();
      String uri = open.getNamespaceURI() == null ? "" : open.getNamespaceURI();
      if (!name.equals(end.getName()) || !uri.equals(end.getNamespace())) {
        fail("mismatched Android XML end element");
      }
    }

    String prefixFor(String uri) {
      if (uri.isEmpty()) {
        return "";
      }
      String prefix = prefixByUri.get(uri);
      if (prefix == null) {
        fail("Android XML uses an undeclared namespace: " + uri);
      }
      return prefix;
    }

    static String requireName(String value, String label) {
      if (value == null || value.isEmpty() || value.indexOf(':') >= 0) {
        fail("invalid XML " + label + " name");
      }
      return value;
    }
  }

  public static void main(String[] args) {
    try {
      if (!"true".equals(System.getenv("GITHUB_ACTIONS"))) {
        fail("manifest decoder runs on GitHub Actions only");
      }
      if (args.length != 1) {
        fail("usage: QfliApkManifestDecoder.java <apk>");
      }
      Path apk = Path.of(args[0]);
      if (Files.isSymbolicLink(apk) || !Files.isRegularFile(apk, LinkOption.NOFOLLOW_LINKS)) {
        fail("APK path is not a regular file");
      }
      byte[] manifest = readManifest(apk);
      DocumentBuilderFactory factory = DocumentBuilderFactory.newInstance();
      factory.setNamespaceAware(true);
      factory.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
      Document document = factory.newDocumentBuilder().newDocument();
      XmlChunk xml = findXmlChunk(new BinaryResourceFile(manifest));
      new Decoder(document).decode(xml);
      TransformerFactory transformerFactory = TransformerFactory.newInstance();
      transformerFactory.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
      Transformer transformer = transformerFactory.newTransformer();
      transformer.setOutputProperty(OutputKeys.OMIT_XML_DECLARATION, "no");
      transformer.setOutputProperty(OutputKeys.ENCODING, "UTF-8");
      transformer.setOutputProperty(OutputKeys.INDENT, "no");
      BoundedManifestOutputStream output = new BoundedManifestOutputStream();
      transformer.transform(new DOMSource(document), new StreamResult(output));
      if (output.size() == 0) {
        fail("decoded Android manifest is empty");
      }
      // Publish nothing until decoding and bounded UTF-8 serialization succeed.
      output.writeTo(System.out);
    } catch (Exception error) {
      writeDiagnostic(error);
      System.exit(1);
    }
  }

  static XmlChunk findXmlChunk(BinaryResourceFile file) {
    XmlChunk result = null;
    for (Chunk chunk : file.getChunks()) {
      if (!(chunk instanceof XmlChunk) || result != null) {
        fail("Android manifest contains unsupported top-level resource chunks");
      }
      result = (XmlChunk) chunk;
    }
    if (result == null) {
      fail("Android manifest has no XML chunk");
    }
    return result;
  }

  static byte[] readManifest(Path apk) throws IOException {
    try (ZipFile zip = new ZipFile(apk.toFile())) {
      ZipEntry found = null;
      for (var entries = zip.entries(); entries.hasMoreElements();) {
        ZipEntry entry = entries.nextElement();
        if (entry.getName().equals("AndroidManifest.xml")) {
          if (found != null || entry.isDirectory()) {
            fail("APK has duplicate or invalid AndroidManifest.xml entries");
          }
          found = entry;
        }
      }
      if (found == null || found.getSize() < 0 || found.getSize() > MAX_MANIFEST_BYTES) {
        fail("APK AndroidManifest.xml is missing or exceeds its byte limit");
      }
      try (InputStream input = zip.getInputStream(found)) {
        ByteArrayOutputStream output = new ByteArrayOutputStream((int) found.getSize());
        byte[] buffer = new byte[8192];
        int count;
        while ((count = input.read(buffer)) != -1) {
          if (output.size() + count > MAX_MANIFEST_BYTES) {
            fail("APK AndroidManifest.xml exceeds its byte limit");
          }
          output.write(buffer, 0, count);
        }
        return output.toByteArray();
      }
    }
  }

  private static void writeDiagnostic(Exception error) {
    String message = error.getMessage() == null ? error.getClass().getSimpleName() : error.getMessage();
    ByteArrayOutputStream diagnostic = new ByteArrayOutputStream(MAX_DIAGNOSTIC_BYTES);
    for (int offset = 0; offset < message.length();) {
      int codePoint = message.codePointAt(offset);
      byte[] encoded = new String(Character.toChars(codePoint)).getBytes(StandardCharsets.UTF_8);
      if (encoded.length > MAX_DIAGNOSTIC_BYTES - 1 - diagnostic.size()) {
        break;
      }
      diagnostic.write(encoded, 0, encoded.length);
      offset += Character.charCount(codePoint);
    }
    diagnostic.write('\n');
    byte[] bytes = diagnostic.toByteArray();
    System.err.write(bytes, 0, bytes.length);
  }

  static void fail(String message) {
    throw new IllegalArgumentException(message);
  }
}
