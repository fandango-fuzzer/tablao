# Fixups of the Peach pits (IronPython 2.7, run by Peach 3's ScriptFixup).
#
# A fixup computes a field that the specification derives from other fields: a rate, a frame
# count, the bytes that complete the last frame, the image data of a PNG. It never sets a field
# that the specification leaves free, so the classes stay Peach's choice. A fixup that raises
# stops Peach, so every one falls back to an empty or zero value when a field it reads was
# removed or mutated out of range; the oracle then rejects the input.

import System
from System import Array


def _find(root, name):
	try:
		return root.find(name)
	except Exception:
		return None


def _int(root, name, default=0):
	element = _find(root, name)
	if element is None:
		return default
	try:
		return int(element.InternalValue)
	except Exception:
		return default


def _bytes(element):
	"""The bytes an element currently holds (mutated or not)."""
	if element is None:
		return bytearray()
	try:
		stream = element.Value
		keep = stream.PositionBits
		stream.Seek(0, System.IO.SeekOrigin.Begin)
		buffer = Array.CreateInstance(System.Byte, stream.Length)
		read = stream.Read(buffer, 0, stream.Length)
		stream.SeekBits(keep, System.IO.SeekOrigin.Begin)
		return bytearray(buffer)[:read]
	except Exception:
		return bytearray()


def _array(data):
	return Array[System.Byte](bytearray(data))


def _number(value, bits):
	"""A field's value as ScriptFixup takes it: a 32-bit int (it rejects longs). A value past
	2**31 - 1 comes only from a field mutated out of its range, so the input is invalid anyway."""
	return System.Int32(min(value & ((1 << bits) - 1), 0x7FFFFFFF))


# --- WAVE --------------------------------------------------------------------------------------

def _block_align(root):
	return _int(root, "channels") * _int(root, "bits") // 8


class WaveByteRate:
	"""byte_rate = sample_rate * block_align."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _number(_int(root, "sample_rate") * _block_align(root), 32)


class WaveBlockAlign:
	"""block_align = channels * bits / 8."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _number(_block_align(root), 16)


class WaveFrameFill:
	"""The bytes that complete the last frame of the samples (a whole frame when there are no
	samples), so that the data holds whole frames as the specification's <frame>s do."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		align = _block_align(root)
		if align <= 0 or align > 64:
			return _array(b"")
		length = len(_bytes(_find(root, "samples")))
		return _array(bytearray(align if length == 0 else (-length) % align))


class WaveFrames:
	"""The fact chunk's frame count: the data's length over block_align."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		align = _block_align(root)
		if align <= 0:
			return _number(0, 32)
		length = len(_bytes(_find(root, "samples")))
		total = align if length == 0 else length + (-length) % align
		return _number(total // align, 32)


class CopyNumber:
	"""The value of the referenced number (a cue point's position equals its sample offset)."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, element):
		try:
			return _number(int(element.InternalValue), 32)
		except Exception:
			return _number(0, 32)


# --- PNG ---------------------------------------------------------------------------------------

_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
# Adam7 passes: first column, column step, first row, row step.
_ADAM7 = ((0, 8, 0, 8), (4, 8, 0, 8), (0, 4, 4, 8), (2, 4, 0, 4), (0, 2, 2, 4), (1, 2, 0, 2),
          (0, 1, 1, 2))
_CRC = []
for _n in range(256):
	_c = _n
	for _k in range(8):
		_c = (0xEDB88320 ^ (_c >> 1)) if _c & 1 else (_c >> 1)
	_CRC.append(_c)


def _crc32(data):
	c = 0xFFFFFFFF
	for byte in data:
		c = _CRC[(c ^ byte) & 0xFF] ^ (c >> 8)
	return c ^ 0xFFFFFFFF


def _u32(value):
	return bytearray([(value >> 24) & 0xFF, (value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF])


def _stored_zlib(data):
	"""zlib.compress(data, 0): the data in stored deflate blocks (CPython's bytes exactly)."""
	out = bytearray([0x78, 0x01])
	if not data:
		out += bytearray([1, 0, 0, 0xFF, 0xFF])
	for start in range(0, len(data), 65535):
		part = data[start:start + 65535]
		final = 1 if start + 65535 >= len(data) else 0
		out += bytearray([final, len(part) & 0xFF, len(part) >> 8,
		                  (len(part) ^ 0xFFFF) & 0xFF, (len(part) ^ 0xFFFF) >> 8]) + part
	a, b = 1, 0
	for byte in data:
		a = (a + byte) % 65521
		b = (b + a) % 65521
	return out + _u32((b << 16) | a)


def _row_bytes(width, colour, depth):
	return (width * _CHANNELS[colour] * depth + 7) // 8


def _scanlines(width, height, colour, depth, interlace):
	"""The filtered scanlines (filter type 0, samples 0) of the image, progressive or Adam7."""
	if not interlace:
		return bytearray(height * (1 + _row_bytes(width, colour, depth)))
	size = 0
	for x0, dx, y0, dy in _ADAM7:
		columns = max(0, (width - x0 + dx - 1) // dx)
		rows = max(0, (height - y0 + dy - 1) // dy)
		if columns and rows:
			size += rows * (1 + _row_bytes(columns, colour, depth))
	return bytearray(size)


class PngPalette:
	"""The palette's entries: one per index value for indexed colour (11.2.2), one entry for a
	suggested palette otherwise."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		colour, depth = _int(root, "colour_type"), _int(root, "bit_depth")
		entries = 2 ** depth if colour == 3 and depth in (1, 2, 4, 8) else 1
		return _array(bytearray((index * 37) & 0xFF for index in range(3 * entries)))


class PngImageData:
	"""The IDAT chunks of the image the header describes: the zlib stream of its scanlines,
	split into chunks of 256 bytes, as the specification's idat_chunks computes them. Empty for
	a header outside the specification (a side above 16, an unknown colour type), which the
	oracle rejects anyway."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		width, height = _int(root, "width"), _int(root, "height")
		colour, depth = _int(root, "colour_type"), _int(root, "bit_depth")
		interlace = _int(root, "interlace")
		if not (1 <= width <= 16 and 1 <= height <= 16 and colour in _CHANNELS
		        and depth in (1, 2, 4, 8, 16)):
			return _array(b"")
		stream = _stored_zlib(_scanlines(width, height, colour, depth, interlace))
		chunks = bytearray()
		for start in range(0, len(stream), 256):
			part = stream[start:start + 256]
			body = bytearray(b"IDAT") + part
			chunks += _u32(len(part)) + body + _u32(_crc32(body))
		return _array(chunks)


# --- BMP ---------------------------------------------------------------------------------------

_LCS_SRGB = 0x73524742
# BITMAPV4HEADER's colour space after bV4CSType: the sRGB primaries as CIEXYZ endpoints (2.30
# fixed point) and a gamma of 2.2 per channel (16.16 fixed point), as specs/bmp_large.fan has them.
_CALIBRATED = bytearray(
	b"\xf8\xc2\x64\x1a\x08\x3d\x9b\x0d\x11\x36\x3c\x01\x1c\xeb\xe2\x16\x39\xd6\xc5\x2d"
	b"\x09\xf9\xa0\x07\xdf\x4f\x8d\x0b\xc0\xec\x9e\x04\xf4\xfd\xd4\x3c"
	b"\x33\x33\x02\x00\x33\x33\x02\x00\x33\x33\x02\x00")
# BITMAPV5HEADER after the 48 ignored bytes of LCS_sRGB: intent LCS_GM_IMAGES, no profile.
_V5_FIELDS = bytearray(b"\x04\x00\x00\x00" + b"\x00" * 12)


def _signed32(value):
	return value - (1 << 32) if value >= 1 << 31 else value


class BmpColourSpace:
	"""The header bytes after bV4CSType that the colour space decides: the calibrated endpoints
	and gamma of LCS_CALIBRATED_RGB (a version 4 header), or the 48 ignored bytes of LCS_sRGB and
	the version 5 fields (a version 5 header)."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		if _int(root, "cs_type") == _LCS_SRGB:
			return _array(bytearray(48) + _V5_FIELDS)
		return _array(_CALIBRATED)


class BmpColourTable:
	"""One RGBQUAD (reserved byte 0) per palette entry: two when biClrUsed is 2, else one per
	index value for 1, 4 and 8 bits, none above."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		bits, used = _int(root, "bit_count"), _int(root, "colours_used")
		entries = 2 if used == 2 else (2 ** bits if bits in (1, 4, 8) else 0)
		table = bytearray()
		for index in range(entries):
			table += bytearray([(index * 37) & 0xFF, (index * 91) & 0xFF, (index * 53) & 0xFF, 0])
		return _array(table)


class BmpPixels:
	"""The pixel array of the image the header describes: rows of index 0 padded to four bytes
	(uncompressed and bit-field images), or a run-length stream of one encoded run of index 0
	per line, end-of-line codes and the end-of-bitmap code (RLE8, RLE4). Empty for a header
	outside the specification's bounds, which the oracle rejects anyway."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		width, rows = _signed32(_int(root, "width")), abs(_signed32(_int(root, "height")))
		bits, compression = _int(root, "bit_count"), _int(root, "compression")
		if not (1 <= width <= 16 and 1 <= rows <= 16 and bits in (1, 4, 8, 16, 24, 32)):
			return _array(b"")
		if compression in (1, 2):
			stream = bytearray()
			for _row in range(rows):
				stream += bytearray([width, 0, 0, 0])
			return _array(stream + bytearray([0, 1]))
		return _array(bytearray(rows * ((width * bits + 31) // 32 * 4)))


# --- TGA ---------------------------------------------------------------------------------------

def _tga_mapped(root):
	return _int(root, "image_type") in (1, 9)


class TgaColourMapType:
	"""1 for a colour-mapped image (types 1 and 9), else 0."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _number(1 if _tga_mapped(root) else 0, 8)


class TgaColourMapLength:
	"""256 entries for a colour-mapped image, else 0."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _number(256 if _tga_mapped(root) else 0, 16)


class TgaColourMap:
	"""The 256 entries of a colour-mapped image's map at its entry size, else nothing."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		size = _int(root, "cmap_entry_size")
		if not _tga_mapped(root) or size not in (16, 24):
			return _array(b"")
		return _array(bytearray((index * 37) & 0xFF for index in range(256 * size // 8)))


class TgaPixels:
	"""The pixels of the image the header describes, all zero: width x height samples (raw
	types), or one repeated-run packet per scanline (run-length types). Empty for a header
	outside the specification's bounds, which the oracle rejects anyway."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		width, height = _int(root, "width"), _int(root, "height")
		image_type, depth = _int(root, "image_type"), _int(root, "pixel_depth")
		if not (1 <= width <= 16 and 1 <= height <= 16 and depth in (8, 16, 24, 32)):
			return _array(b"")
		sample = (depth + 7) // 8
		if image_type in (9, 10, 11):
			stream = bytearray()
			for _row in range(height):
				stream += bytearray([0x80 | (width - 1)]) + bytearray(sample)
			return _array(stream)
		return _array(bytearray(width * height * sample))


# --- TAR ---------------------------------------------------------------------------------------

_USTAR = 0x7573746172003030  # "ustar\0" "00"
_GNU = 0x7573746172202000    # "ustar " " \0"
# The member header's fields, in order, with the 8-byte checksum field between numbers and
# typeflag.
_TAR_FIELDS = ("name", "name_pad", "numbers", None, "typeflag", "linkname", "link_pad", "magic",
               "owner_devices", "prefix", "prefix_pad", "tail")


def _tar_form(root):
	magic = _int(root, "magic", -1)
	return "ustar" if magic == _USTAR else "gnu" if magic == _GNU else "v7" if magic == 0 else "?"


def _ascii(text):
	"""Text as bytes (IronPython's bytes literals have no % formatting)."""
	return bytearray(ord(c) for c in text)


def _pad_to(length, size):
	return bytearray((-length) % size)


def _checksum_field(header_bytes_without_checksum):
	value = sum(header_bytes_without_checksum) + 8 * 32
	return _ascii("%06o\x00 " % value)


def _gnu_long_name_header(size):
	"""A GNU 'L' header whose data (the long name and its NUL) has `size` bytes."""
	pre = (bytearray(b"././@LongLink") + bytearray(87) + bytearray(b"0000644\x000000000\x000000000\x00")
	       + _ascii("%011o\x00" % size) + bytearray(b"00000000000\x00"))
	post = bytearray(b"L") + bytearray(100) + bytearray(b"ustar  \x00") + bytearray(80 + 167)
	return pre + _checksum_field(pre + post) + post


def _pax_header(size):
	"""A pax 'x' header for records of `size` bytes (ustar layout, name "a")."""
	pre = (bytearray(b"a") + bytearray(99) + bytearray(b"0000644\x000000000\x000000000\x00")
	       + _ascii("%011o\x00" % size) + bytearray(b"00000000000\x00"))
	post = bytearray(b"x") + bytearray(100) + bytearray(b"ustar\x0000") + bytearray(80 + 155 + 12)
	return pre + _checksum_field(pre + post) + post


class TarNamePad:
	"""NULs that fill the name field to 100 bytes."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _array(bytearray(max(0, 100 - len(_bytes(_find(root, "name"))))))


class TarLinkPad:
	"""NULs that fill the link name field to 100 bytes."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _array(bytearray(max(0, 100 - len(_bytes(_find(root, "linkname"))))))


class TarPrefixPad:
	"""NULs that fill the prefix field to 155 bytes."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _array(bytearray(max(0, 155 - len(_bytes(_find(root, "prefix"))))))


class TarNumbers:
	"""Mode (0644), uid and gid (0), size (the data's length) and mtime (0) as octal text, with
	the terminators of the header's form: a space and a NUL after mode, uid and gid and a space
	after size and mtime in a v7 header, a NUL after each in the others."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		size = len(_bytes(_find(root, "data")))
		if _tar_form(root) == "v7":
			return _array(_ascii("000644 \x00000000 \x00000000 \x00%011o 00000000000 " % size))
		return _array(_ascii("0000644\x000000000\x000000000\x00%011o\x0000000000000\x00" % size))


class TarOwnerDevices:
	"""Owner and group names (empty) and device numbers: zero bytes, in a v7 header as its tail;
	octal zeros for a device (typeflag 3 or 4) in the other forms."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		device = bytearray(_bytes(_find(root, "typeflag"))) in (bytearray(b"3"), bytearray(b"4"))
		if _tar_form(root) != "v7" and device:
			return _array(bytearray(64) + bytearray(b"0000000\x000000000\x00"))
		return _array(bytearray(80))


class TarChecksum:
	"""The header checksum: the sum of the header's bytes with the checksum field as spaces,
	as six octal digits, a NUL and a space."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		header = bytearray()
		for name in _TAR_FIELDS:
			if name is not None:
				header += _bytes(_find(root, name))
		return _array(_checksum_field(header))


class TarDataPad:
	"""NULs that complete the data's last 512-byte block."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _array(_pad_to(len(_bytes(_find(root, "data"))), 512))


class TarLongNameHeader:
	"""The GNU 'L' header for the long name that follows it."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _array(_gnu_long_name_header(len(_bytes(_find(root, "long_name"))) + 1))


class TarLongNamePad:
	"""The long name's NUL and the NULs that complete its block."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		length = len(_bytes(_find(root, "long_name"))) + 1
		return _array(bytearray(1) + _pad_to(length, 512))


def _pax_record(root):
	body = bytearray(b" ") + _bytes(_find(root, "pax_keyword")) + bytearray(b"=") \
		+ _bytes(_find(root, "pax_value")) + bytearray(b"\n")
	digits = 1
	while len(str(len(body) + digits)) != digits:
		digits += 1
	return len(body) + digits


class TarRecordLength:
	"""The pax record's length, which counts its own digits, in decimal."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _array(_ascii(str(_pax_record(root))))


class TarPaxHeader:
	"""The pax 'x' header for the record that follows it."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _array(_pax_header(_pax_record(root)))


class TarPaxPad:
	"""NULs that complete the pax record's block."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _array(_pad_to(_pax_record(root), 512))


class TarEndBlocks:
	"""The two zero blocks that end the archive."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, root):
		return _array(bytearray(1024))


# --- CBOR --------------------------------------------------------------------------------------
# A head's additional information is a length or count of up to 23 here (the specification's
# definite strings hold at most 8 bytes and its containers 4 items); a longer one comes only
# from a mutated element, and its head is then wrong, as the oracle finds.

def _head(major, argument):
	return _number((major << 5) | min(argument, 23), 8)


def _count(element):
	try:
		return int(element.Count)
	except Exception:
		return 0


class CborBytesHead:
	"""The head of a definite byte string: major type 2 and its length."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, element):
		return _head(2, len(_bytes(element)))


class CborTextHead:
	"""The head of a definite text string: major type 3 and its length in bytes."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, element):
		return _head(3, len(_bytes(element)))


class CborArrayHead:
	"""The head of a definite array: major type 4 and its item count."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, element):
		return _head(4, _count(element))


class CborMapHead:
	"""The head of a definite map: major type 5 and its pair count."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, element):
		return _head(5, _count(element))


class CborFloatBits:
	"""The bits of a float as wide as its head says (half, single, double), all zero."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, element):
		try:
			head = int(element.InternalValue)
		except Exception:
			head = 0
		return _array(bytearray({0xF9: 2, 0xFA: 4, 0xFB: 8}.get(head, 0)))


# --- XML ---------------------------------------------------------------------------------------

class CopyBytes:
	"""The bytes of the referenced element (an end tag repeats its start tag's name, a DOCTYPE
	names the root element)."""
	def __init__(self, parent):
		self._parent = parent

	def fixup(self, element):
		return _array(_bytes(element))
