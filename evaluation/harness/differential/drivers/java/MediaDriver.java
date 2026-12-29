// WAVE reader of the JDK, behind the driver line protocol of harness/differential/core.py
// (value shape of drivers/media.h):
//
//     java -cp build/differential/java MediaDriver wave <file>...
//
// javax.sound.sampled reads the file (AudioSystem picks the JDK's WAVE, WAVE float and
// WAVE_FORMAT_EXTENSIBLE readers) and the samples are converted here following the
// AudioFormat it reports (signed or unsigned, byte order, sample size); A-law and mu-law are
// converted to 16-bit PCM by the JDK. A RuntimeException is reported as a crash; IOException
// and UnsupportedAudioFileException as rejections.
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Paths;
import javax.sound.sampled.AudioFileFormat;
import javax.sound.sampled.AudioFormat;
import javax.sound.sampled.AudioInputStream;
import javax.sound.sampled.AudioSystem;
import javax.sound.sampled.UnsupportedAudioFileException;

public class MediaDriver {
    private static final char[] DIGITS = "0123456789abcdef".toCharArray();

    public static void main(String[] args) throws Exception {
        for (int i = 1; i < args.length; i++) {
            int index = i - 1;
            String line;
            try {
                byte[] data = Files.readAllBytes(Paths.get(args[i]));
                line = index + "\tok\t" + wave(data);
            } catch (IOException | UnsupportedAudioFileException e) {
                line = index + "\treject\t" + clean(e.toString());
            } catch (RuntimeException | StackOverflowError | OutOfMemoryError e) {
                line = index + "\tcrash\tjava " + clean(e.toString());
            }
            System.out.println(line);
            System.out.flush();
        }
    }

    static String clean(String text) {
        text = text.replace('\t', ' ').replace('\n', ' ').replace('"', '\'').replace('\\', '/');
        return text.length() > 300 ? text.substring(0, 300) : text;
    }

    static void put(StringBuilder hex, int value) {
        hex.append(DIGITS[(value >> 4) & 15]).append(DIGITS[value & 15]);
    }

    // WAVE -------------------------------------------------------------------------------------

    static String wave(byte[] data) throws IOException, UnsupportedAudioFileException {
        AudioFileFormat file = AudioSystem.getAudioFileFormat(new ByteArrayInputStream(data));
        if (file.getType() != AudioFileFormat.Type.WAVE)
            throw new UnsupportedAudioFileException("not WAVE: " + file.getType());
        AudioInputStream stream = AudioSystem.getAudioInputStream(new ByteArrayInputStream(data));
        AudioFormat format = stream.getFormat();
        AudioFormat.Encoding encoding = format.getEncoding();
        String name;
        int bits = format.getSampleSizeInBits();
        if (encoding == AudioFormat.Encoding.ULAW || encoding == AudioFormat.Encoding.ALAW) {
            name = encoding == AudioFormat.Encoding.ULAW ? "mulaw" : "alaw";
            AudioFormat pcm = new AudioFormat(AudioFormat.Encoding.PCM_SIGNED,
                format.getSampleRate(), 16, format.getChannels(), format.getChannels() * 2,
                format.getFrameRate(), false);
            stream = AudioSystem.getAudioInputStream(pcm, stream);
            format = stream.getFormat();
            encoding = format.getEncoding();
        } else if (encoding == AudioFormat.Encoding.PCM_FLOAT) {
            name = "float";
        } else if (encoding == AudioFormat.Encoding.PCM_SIGNED
                   || encoding == AudioFormat.Encoding.PCM_UNSIGNED) {
            name = "pcm";
        } else {
            throw new UnsupportedAudioFileException("encoding " + encoding);
        }
        int channels = format.getChannels();
        int frameSize = format.getFrameSize();
        if (channels < 1 || frameSize < 1 || frameSize % channels != 0)
            throw new IOException("frame size " + frameSize + " for " + channels + " channels");
        int bytes = frameSize / channels;
        byte[] samples = stream.readAllBytes();
        if (samples.length > (1 << 28)) throw new IOException("too many samples");
        int frames = samples.length / frameSize;
        float rate = format.getSampleRate();
        String rateText = rate == Math.rint(rate) ? Long.toString((long) rate) : Float.toString(rate);
        StringBuilder out = new StringBuilder();
        out.append("{\"channels\":").append(channels).append(",\"rate\":").append(rateText)
           .append(",\"bits\":").append(bits).append(",\"format\":\"").append(name)
           .append("\",\"frames\":").append(frames);
        boolean big = format.isBigEndian();
        int count = frames * channels;
        if (encoding == AudioFormat.Encoding.PCM_FLOAT) {
            if (bytes != 4 && bytes != 8) throw new IOException("float samples of " + bytes + " bytes");
            out.append(",\"f64\":\"");
            for (int i = 0; i < count; i++) {
                long raw = 0;
                for (int b = 0; b < bytes; b++) {
                    int value = samples[i * bytes + (big ? b : bytes - 1 - b)] & 0xff;
                    raw = (raw << 8) | value;
                }
                double value = bytes == 4 ? Float.intBitsToFloat((int) raw) : Double.longBitsToDouble(raw);
                long bitsOut = Double.doubleToRawLongBits(value);
                for (int b = 0; b < 8; b++) put(out, (int) (bitsOut >>> (8 * b)) & 0xff);
            }
        } else {
            if (bytes > 8) throw new IOException("integer samples of " + bytes + " bytes");
            boolean unsigned = encoding == AudioFormat.Encoding.PCM_UNSIGNED;
            int target = bytes <= 4 ? 32 : 64;
            out.append(target == 32 ? ",\"s32\":\"" : ",\"s64\":\"");
            for (int i = 0; i < count; i++) {
                long raw = 0;
                for (int b = 0; b < bytes; b++) {
                    int value = samples[i * bytes + (big ? b : bytes - 1 - b)] & 0xff;
                    raw = (raw << 8) | value;
                }
                int width = 8 * bytes;
                long signed;
                if (width == 64) signed = unsigned ? raw ^ Long.MIN_VALUE : raw;
                else signed = unsigned ? raw - (1L << (width - 1))
                                       : (raw ^ (1L << (width - 1))) - (1L << (width - 1));
                long left = signed << (target - width);
                for (int b = 0; b < target / 8; b++) put(out, (int) (left >>> (8 * b)) & 0xff);
            }
        }
        out.append("\"}");
        return out.toString();
    }
}
