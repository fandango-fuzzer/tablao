# TAR, a bounded valid subset: one entry, a regular file or a directory, then the end blocks.
<start>  ::= <header> <data> <datapad> <end>
<header> ::= <h_pre> <chksum> <h_post>

<h_pre>  ::= <name> <mode> <uid> <gid> <size> <mtime>
<name>   ::= b'f' rb'\x00{99}'
<mode>   ::= b'0000644\x00'
<uid>    ::= b'0000000\x00'
<gid>    ::= b'0000000\x00'
<size>   ::= <byte>{12}
<mtime>  ::= b'00000000000\x00'

<chksum> ::= <byte>{8}

<h_post>   ::= <typeflag> <linkname> <magic> <version> <uname> <gname> <devmajor> <devminor> <prefix> <pad>
<typeflag> ::= b'0' | b'5'
<linkname> ::= rb'\x00{100}'
<magic>    ::= b'ustar\x00'
<version>  ::= b'00'
<uname>    ::= rb'\x00{32}'
<gname>    ::= rb'\x00{32}'
<devmajor> ::= rb'\x00{8}'
<devminor> ::= rb'\x00{8}'
<prefix>   ::= rb'\x00{155}'
<pad>      ::= rb'\x00{12}'

<data>    ::= <byte>{0,512}
<datapad> ::= <byte>*

<end> ::= rb'\x00{1024}'

where <size> == ("%011o\x00" % len(bytes(<data>))).encode('latin-1')

# A regular file ('0') holds data; a directory ('5') holds none.
where (len(bytes(<data>)) >= 1) if (bytes(<typeflag>) == b'0') else (len(bytes(<data>)) == 0)

where bytes(<datapad>) == (b'\x00' * ((-len(bytes(<data>))) % 512))

where <chksum> == ("%06o\x00 " % (sum(bytes(<h_pre>)) + 256 + sum(bytes(<h_post>)))).encode('latin-1')
