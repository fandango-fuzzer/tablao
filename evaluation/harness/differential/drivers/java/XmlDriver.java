// The JDK's SAX parser (its internal copy of Apache Xerces), behind the driver line protocol
// of harness/differential/core.py:
//
//     java -cp build/differential/java XmlDriver <file>...
//
// Namespace-aware and non-validating. External DTDs and external entities are never read
// (load-external-dtd, external-general-entities and external-parameter-entities off); the
// internal subset is read, so its entities are expanded and its default attributes reported,
// as the parser does by default. Comments come from the LexicalHandler; comments and
// processing instructions inside the DTD are not part of the value. Whitespace that a DTD
// declares ignorable is still character data. Output: the shape of drivers/xml.h. A
// SAXException or IOException is a rejection; any other exception a crash.
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import javax.xml.parsers.SAXParser;
import javax.xml.parsers.SAXParserFactory;
import org.xml.sax.Attributes;
import org.xml.sax.InputSource;
import org.xml.sax.SAXException;
import org.xml.sax.SAXParseException;
import org.xml.sax.ext.DefaultHandler2;

public class XmlDriver {
    private static final char[] DIGITS = "0123456789abcdef".toCharArray();

    public static void main(String[] args) throws Exception {
        SAXParserFactory factory = SAXParserFactory.newInstance();
        factory.setNamespaceAware(true);
        factory.setValidating(false);
        factory.setFeature("http://xml.org/sax/features/external-general-entities", false);
        factory.setFeature("http://xml.org/sax/features/external-parameter-entities", false);
        factory.setFeature("http://apache.org/xml/features/nonvalidating/load-external-dtd", false);
        for (int i = 0; i < args.length; i++) {
            String line;
            try {
                byte[] data = Files.readAllBytes(Paths.get(args[i]));
                line = i + "\tok\t" + parse(factory, data);
            } catch (SAXException | IOException e) {
                line = i + "\treject\t" + clean(e.toString());
            } catch (RuntimeException | StackOverflowError | OutOfMemoryError e) {
                line = i + "\tcrash\tjava " + clean(e.toString());
            }
            System.out.println(line);
            System.out.flush();
        }
    }

    static String clean(String text) {
        text = text.replace('\t', ' ').replace('\n', ' ');
        return text.length() > 300 ? text.substring(0, 300) : text;
    }

    static String hex(String text) {
        byte[] data = text.getBytes(StandardCharsets.UTF_8);
        StringBuilder out = new StringBuilder(data.length * 2 + 2).append('"');
        for (byte b : data) out.append(DIGITS[(b >> 4) & 15]).append(DIGITS[b & 15]);
        return out.append('"').toString();
    }

    static final class Builder extends DefaultHandler2 {
        final StringBuilder out = new StringBuilder("{\"doc\":[");
        final List<Boolean> separate = new ArrayList<>(List.of(false));
        boolean inDtd;

        void item() {
            int top = separate.size() - 1;
            if (separate.get(top)) out.append(',');
            separate.set(top, true);
        }

        @Override
        public void startElement(String uri, String local, String qname, Attributes attributes) {
            item();
            out.append("{\"e\":[").append(hex(uri)).append(',').append(hex(local)).append("],\"a\":[");
            for (int i = 0; i < attributes.getLength(); i++) {
                if (i > 0) out.append(',');
                out.append('[').append(hex(attributes.getURI(i))).append(',')
                   .append(hex(attributes.getLocalName(i))).append(',')
                   .append(hex(attributes.getValue(i))).append(']');
            }
            out.append("],\"c\":[");
            separate.add(false);
        }

        @Override
        public void endElement(String uri, String local, String qname) {
            out.append("]}");
            separate.remove(separate.size() - 1);
        }

        void text(char[] ch, int start, int length) {
            if (length == 0) return;
            item();
            out.append("{\"t\":").append(hex(new String(ch, start, length))).append('}');
        }

        @Override
        public void characters(char[] ch, int start, int length) { text(ch, start, length); }

        @Override
        public void ignorableWhitespace(char[] ch, int start, int length) { text(ch, start, length); }

        @Override
        public void processingInstruction(String target, String data) {
            if (inDtd) return;
            item();
            out.append("{\"p\":[").append(hex(target)).append(',')
               .append(hex(data == null ? "" : data)).append("]}");
        }

        @Override
        public void comment(char[] ch, int start, int length) {
            if (inDtd) return;
            item();
            out.append("{\"m\":").append(hex(new String(ch, start, length))).append('}');
        }

        @Override
        public void startDTD(String name, String publicId, String systemId) { inDtd = true; }

        @Override
        public void endDTD() { inDtd = false; }

        @Override
        public void fatalError(SAXParseException e) throws SAXException { throw e; }

        @Override
        public void error(SAXParseException e) {}  // validity errors: not a validating parser
    }

    static String parse(SAXParserFactory factory, byte[] data) throws Exception {
        SAXParser parser = factory.newSAXParser();
        Builder builder = new Builder();
        parser.setProperty("http://xml.org/sax/properties/lexical-handler", builder);
        InputSource source = new InputSource(new ByteArrayInputStream(data));
        parser.parse(source, builder);
        return builder.out.append("]}").toString();
    }
}
