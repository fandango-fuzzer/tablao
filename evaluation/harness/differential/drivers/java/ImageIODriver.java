// javax.imageio readers of the JDK (pure Java PNG and BMP decoders), behind the driver line
// protocol of harness/differential/core.py:
//
//     java -cp build/differential/java ImageIODriver <format> <file>...
//
// Samples are read from the raster, not through BufferedImage.getRGB: getRGB converts grey
// images from the linear CS_GRAY space to sRGB, which is a colour-management choice and not
// the decoded value. Indexed images go through their palette. A RuntimeException from a
// reader is reported as a crash; IOException as a rejection.
import java.awt.image.BufferedImage;
import java.awt.image.ColorModel;
import java.awt.image.IndexColorModel;
import java.awt.image.Raster;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.Iterator;
import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import javax.imageio.stream.ImageInputStream;

public class ImageIODriver {
    private static final char[] DIGITS = "0123456789abcdef".toCharArray();

    public static void main(String[] args) throws Exception {
        String format = args[0];
        for (int i = 1; i < args.length; i++) {
            int index = i - 1;
            String line;
            try {
                byte[] data = Files.readAllBytes(Paths.get(args[i]));
                line = index + "\tok\t" + decode(format, data);
            } catch (IOException e) {
                line = index + "\treject\t" + clean(e.toString());
            } catch (RuntimeException | StackOverflowError e) {
                line = index + "\tcrash\tjava " + clean(e.toString());
            }
            System.out.println(line);
            System.out.flush();
        }
    }

    static String clean(String text) {
        text = text.replace('\t', ' ').replace('\n', ' ');
        return text.length() > 300 ? text.substring(0, 300) : text;
    }

    static String decode(String format, byte[] data) throws IOException {
        Iterator<ImageReader> readers = ImageIO.getImageReadersByFormatName(format);
        if (!readers.hasNext()) throw new IOException("no reader for " + format);
        ImageReader reader = readers.next();
        try (ImageInputStream input = ImageIO.createImageInputStream(new ByteArrayInputStream(data))) {
            reader.setInput(input, true, true);
            BufferedImage image = reader.read(0);
            return pixels(image);
        } finally {
            reader.dispose();
        }
    }

    static String pixels(BufferedImage image) throws IOException {
        int width = image.getWidth(), height = image.getHeight();
        if ((long) width * height > (1L << 24)) throw new IOException("image too large");
        Raster raster = image.getRaster();
        ColorModel model = image.getColorModel();
        StringBuilder hex = new StringBuilder();
        int channels, bits;
        if (model instanceof IndexColorModel) {
            IndexColorModel palette = (IndexColorModel) model;
            channels = 4;
            bits = 8;
            for (int y = 0; y < height; y++)
                for (int x = 0; x < width; x++) {
                    int entry = raster.getSample(x, y, 0);
                    put(hex, palette.getRed(entry), 8);
                    put(hex, palette.getGreen(entry), 8);
                    put(hex, palette.getBlue(entry), 8);
                    put(hex, palette.getAlpha(entry), 8);
                }
        } else {
            // Each band has its own sample size: a 565 BMP has bands of 5, 6 and 5 bits. Every
            // band is widened by rounding to 8 bits, or to 16 when one band has more than 8.
            channels = raster.getNumBands();
            int[] depth = raster.getSampleModel().getSampleSize();
            int widest = 0;
            for (int c = 0; c < channels; c++) widest = Math.max(widest, depth[c]);
            bits = widest > 8 ? 16 : 8;
            int target = (1 << bits) - 1;
            for (int y = 0; y < height; y++)
                for (int x = 0; x < width; x++)
                    for (int c = 0; c < channels; c++) {
                        int value = raster.getSample(x, y, c);
                        int max = (1 << depth[c]) - 1;
                        if (depth[c] != bits) value = (int) (((long) value * target + max / 2) / max);
                        put(hex, value, bits);
                    }
            if (model.isAlphaPremultiplied()) throw new IOException("premultiplied alpha");
        }
        return "{\"w\":" + width + ",\"h\":" + height + ",\"c\":" + channels + ",\"bits\":" + bits
            + ",\"data\":\"" + hex + "\"}";
    }

    static void put(StringBuilder hex, int value, int bits) {
        if (bits == 16) {
            hex.append(DIGITS[(value >> 12) & 15]).append(DIGITS[(value >> 8) & 15]);
        }
        hex.append(DIGITS[(value >> 4) & 15]).append(DIGITS[value & 15]);
    }
}
