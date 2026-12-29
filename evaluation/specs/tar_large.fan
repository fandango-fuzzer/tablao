# TAR archives of one to four members in the old (v7), POSIX ustar, GNU and pax forms: regular
# files of 0 to 1100 bytes (up to three data blocks), hard and symbolic links, character and
# block devices, directories and FIFOs; ustar names split into prefix and name, GNU long name
# ('L') and long link ('K') headers, pax extended ('x') headers with path, linkpath, time,
# owner, comment, charset, device, file flag, extended attribute and access control list
# records, and a pax global ('g') header; two zero blocks end the archive.
# Layouts: POSIX.1-2008 pax (ustar and pax interchange formats), GNU tar manual "Basic Tar
# Format", and the v7 tar(5) header.
#
# One form per archive. A v7 archive has no magic and holds files, links and directories; a
# GNU archive has the magic "ustar  " and may put an 'L' header before any member and a 'K'
# header before a link; a pax archive has ustar headers, an 'x' header before every member and
# an optional 'g' header first. Member names have one to four components of one to eight
# characters; a hard link names a member archived before it, so it is never the first member.
# Numeric fields are octal text, zero-filled and ended by a NUL or by a space and a NUL; v7
# headers end them as Version 7 did (a space and a NUL after mode, uid and gid, a space after
# size and mtime) and may fill them with leading spaces. Only GNU headers hold uid, gid and mtime
# in base-256, GNU's encoding for the values the octal field cannot hold.
<start>         ::= <v7_archive> | <ustar_archive> | <gnu_archive> | <pax_archive>
<v7_archive>    ::= <v7_member>{1,4} <end_blocks>
<ustar_archive> ::= <ustar_member>{1,4} <end_blocks>
<gnu_archive>   ::= <gnu_member>{1,4} <end_blocks>
<pax_archive>   ::= <global_header>? <pax_member>{1,4} <end_blocks>
<end_blocks>    ::= rb'\x00{1024}'

# A member is one header, and for a regular file its data padded to a 512-byte block. The four
# kinds of header differ in the size field (data length or zero), the typeflag, the link name
# and the device numbers.
<v7_member>    ::= <v7_file> | <v7_link> | <v7_directory>
<ustar_member> ::= <ustar_file> | <ustar_link> | <ustar_device> | <ustar_node>
<gnu_member>   ::= <long_name>? <gnu_file> | <long_link>? <long_name>? <gnu_link> | <long_name>? <gnu_device> | <long_name>? <gnu_node>
<pax_member>   ::= <pax_extension> <ustar_member> | <link_extension> <ustar_link>

<v7_file>      ::= <v7_file_pre> <v7_file_chksum> <v7_file_post> <file_content>
<v7_link>      ::= <v7_entry_pre> <v7_link_chksum> <v7_link_post>
<v7_directory> ::= <v7_entry_pre> <v7_dir_chksum> <v7_dir_post>
<ustar_file>   ::= <ustar_file_pre> <ustar_file_chksum> <ustar_file_post> <file_content>
<ustar_link>   ::= <entry_pre> <ustar_link_chksum> <ustar_link_post>
<ustar_device> ::= <entry_pre> <ustar_device_chksum> <ustar_device_post>
<ustar_node>   ::= <entry_pre> <ustar_node_chksum> <ustar_node_post>
<gnu_file>     ::= <gnu_file_pre> <gnu_file_chksum> <gnu_file_post> <file_content>
<gnu_link>     ::= <gnu_entry_pre> <gnu_link_chksum> <gnu_link_post>
<gnu_device>   ::= <gnu_entry_pre> <gnu_device_chksum> <gnu_device_post>
<gnu_node>     ::= <gnu_entry_pre> <gnu_node_chksum> <gnu_node_post>

# Header bytes 0 to 147: name, mode, uid, gid, size and mtime. Bytes 148 to 155 hold the
# checksum, the rest (from the typeflag at 156) depends on the kind and the form.
<v7_file_pre>    ::= <name> <v7_mode> <v7_id> <v7_id> <v7_size> <v7_mtime>
<ustar_file_pre> ::= <name> <mode> <id> <id> <ustar_size> <mtime>
<gnu_file_pre>   ::= <name> <mode> <gnu_id> <gnu_id> <gnu_size> <gnu_mtime>
<v7_entry_pre>   ::= <name> <v7_mode> <v7_id> <v7_id> b'00000000000 ' <v7_mtime>
<entry_pre>      ::= <name> <mode> <id> <id> b'00000000000\x00' <mtime>
<gnu_entry_pre>  ::= <name> <mode> <gnu_id> <gnu_id> b'00000000000\x00' <gnu_mtime>
<v7_size>    ::= <odigit>{11} b' '
<ustar_size> ::= <octal12>
<gnu_size>   ::= <octal12>

<v7_file_post>      ::= <file_type> <no_link> <v7_tail>
<v7_link_post>      ::= <link_type> <link_name> <v7_tail>
<v7_dir_post>       ::= b'5' <no_link> <v7_tail>
<ustar_file_post>   ::= <file_type> <no_link> b'ustar\x00' b'00' <owner> <no_devices> <prefix> rb'\x00{12}'
<ustar_link_post>   ::= <link_type> <link_name> b'ustar\x00' b'00' <owner> <no_devices> <prefix> rb'\x00{12}'
<ustar_device_post> ::= <device_type> <no_link> b'ustar\x00' b'00' <owner> <devices> <prefix> rb'\x00{12}'
<ustar_node_post>   ::= <node_type> <no_link> b'ustar\x00' b'00' <owner> <no_devices> <prefix> rb'\x00{12}'
<gnu_file_post>     ::= <file_type> <no_link> b'ustar ' b' \x00' <owner> <no_devices> <gnu_tail>
<gnu_link_post>     ::= <link_type> <link_name> b'ustar ' b' \x00' <owner> <no_devices> <gnu_tail>
<gnu_device_post>   ::= <device_type> <no_link> b'ustar ' b' \x00' <owner> <devices> <gnu_tail>
<gnu_node_post>     ::= <node_type> <no_link> b'ustar ' b' \x00' <owner> <no_devices> <gnu_tail>

# Regular file ('0', the old NUL and contiguous '7'), hard link '1', symbolic link '2',
# character and block device '3' and '4', directory '5', FIFO '6'.
<file_type>   ::= b'0' | b'\x00' | b'7'
<link_type>   ::= b'1' | b'2'
<device_type> ::= b'3' | b'4'
<node_type>   ::= b'5' | b'6'

# v7 headers end after the link name; GNU headers keep atime, ctime, the multivolume offset
# and the old sparse map at zero.
<v7_tail>  ::= rb'\x00{255}'
<gnu_tail> ::= rb'\x00{167}'

# Text fields are NUL-padded to their width.
<name>       ::= <path> <name_pad>
<link_name>  ::= <path> <link_pad>
<no_link>    ::= rb'\x00{100}'
<owner>      ::= <owner_name> <owner_name>
<owner_name> ::= <user> <owner_pad>
<prefix>     ::= <prefix_text> <prefix_pad>
<prefix_text> ::= <path>?
<name_pad>   ::= <nul>*
<link_pad>   ::= <nul>*
<owner_pad>  ::= <nul>*
<prefix_pad> ::= <nul>*
<nul>        ::= b'\x00'

<path>      ::= <component> (b'/' <component>){0,3}
<component> ::= <path_char>{1,8}
<path_char> ::= rb'[a-zA-Z0-9._-]'
<user>      ::= <user_char>{0,8}
<user_char> ::= rb'[a-z0-9_]'

# Numeric fields: permission bits 0 to 07777, owner and group IDs, the modification time and
# device numbers. Octal text is zero-filled in ustar, GNU and pax headers (POSIX), and ends in
# a NUL or a space and a NUL; v7 headers (tar(5)) end mode, uid and gid in a space and a NUL and
# size and mtime in a space, and may fill with spaces.
<mode>     ::= b'000' <odigit>{4} b'\x00' | b'00' <odigit>{4} b' \x00'
<id>       ::= <odigit>{7} b'\x00' | <odigit>{6} b' \x00'
<mtime>    ::= <odigit>{11} b'\x00'
<v7_mode>  ::= b'00' <odigit>{4} b' \x00' | b'  ' <odigit>{4} b' \x00'
<v7_id>    ::= <odigit>{6} b' \x00' | b' ' <odigit>{5} b' \x00'
<v7_mtime> ::= <odigit>{11} b' '
# GNU headers may hold uid, gid and mtime in base-256, a first byte 0x80 (positive) or 0xff
# (negative, two's complement) and the value, for the values octal cannot hold (GNU tar
# manual): user and group IDs from 2^21 (POSIX IDs are not negative), times from 2^33 and
# negative times, within 64 bits.
<gnu_id>    ::= <id> | b'\x80\x00\x00\x00' <big_id>
<big_id>    ::= rb'[\x01-\xff]' <byte>{3} | b'\x00' rb'[\x20-\xff]' <byte>{2}
<gnu_mtime> ::= <mtime> | b'\x80\x00\x00\x00' <big_time> | b'\xff\xff\xff\xff' rb'[\x80-\xff]' <byte>{7}
<big_time>  ::= rb'[\x01-\x7f]' <byte>{7} | b'\x00' rb'[\x01-\xff]' <byte>{6} | b'\x00\x00' rb'[\x01-\xff]' <byte>{5} | b'\x00\x00\x00' rb'[\x02-\xff]' <byte>{4}
<devices>  ::= <odigit>{7} b'\x00' <odigit>{7} b'\x00'
<no_devices> ::= rb'\x00{16}' | b'0000000\x000000000\x00'
<odigit>   ::= rb'[0-7]'
<octal12>  ::= <odigit>{11} b'\x00'

# File data and the zeros that complete its last block.
<file_content> ::= <data> <data_pad>
<data>     ::= <byte>{0,1100}
<data_pad> ::= <nul>*

# GNU long name and long link: a header named ././@LongLink whose data is the NUL-terminated
# name; the following header's own name or link name field is then ignored.
<long_name>      ::= <long_name_pre> <long_name_chksum> <long_name_post> <long_name_body> <long_name_pad>
<long_name_pre>  ::= <longlink_name> b'0000644\x00' b'0000000\x00' b'0000000\x00' <long_name_size> b'00000000000\x00'
<long_name_post> ::= b'L' <no_link> b'ustar ' b' \x00' <owner> <no_devices> <gnu_tail>
<long_name_body> ::= <path> b'\x00'
<long_name_size> ::= <octal12>
<long_name_pad>  ::= <nul>*
<long_link>      ::= <long_link_pre> <long_link_chksum> <long_link_post> <long_link_body> <long_link_pad>
<long_link_pre>  ::= <longlink_name> b'0000644\x00' b'0000000\x00' b'0000000\x00' <long_link_size> b'00000000000\x00'
<long_link_post> ::= b'K' <no_link> b'ustar ' b' \x00' <owner> <no_devices> <gnu_tail>
<long_link_body> ::= <path> b'\x00'
<long_link_size> ::= <octal12>
<long_link_pad>  ::= <nul>*
<longlink_name>  ::= b'././@LongLink' rb'\x00{87}'

# pax extended header: records "<length> <keyword>=<value>\n" for the next member, where the
# length counts the whole record including its own digits. At most one record holds an access
# control list, as the last record: POSIX.1e (access or default) and NFSv4 lists cannot be
# mixed on one member. Before a link, the header may start with a linkpath record.
<pax_extension> ::= <pax_pre> <pax_chksum> <pax_post> <pax_records> <pax_pad>
<pax_pre>       ::= <name> <mode> <id> <id> <pax_size> <mtime>
<pax_post>      ::= b'x' <no_link> b'ustar\x00' b'00' <owner> <no_devices> <prefix> rb'\x00{12}'
<pax_size>      ::= <octal12>
<pax_records>   ::= <pax_record>{1,4} <acl_record>?
<pax_pad>       ::= <nul>*
<pax_record>    ::= <record_length> b' ' <keyword_value> b'\n'
<record_length> ::= <digit>{1,3}
<keyword_value> ::= b'path=' <path> \
                  | b'mtime=' <pax_time> | b'atime=' <pax_time> \
                  | b'uid=' <decimal> | b'gid=' <decimal> | b'uname=' <user> | b'gname=' <user> \
                  | b'comment=' <text> | b'hdrcharset=' <charset> \
                  | b'SCHILY.xattr.user.' <attribute> b'=' <text> \
                  | b'SCHILY.dev=' <decimal> | b'SCHILY.ino=' <decimal> | b'SCHILY.nlink=' <decimal> \
                  | b'SCHILY.devmajor=' <decimal> | b'SCHILY.devminor=' <decimal> \
                  | b'SCHILY.fflags=' <file_flags> | b'RHT.security.selinux=' <text> \
                  | b'LIBARCHIVE.creationtime=' b'-'? <pax_time> \
                  | b'LIBARCHIVE.symlinktype=' (b'file' | b'dir') \
                  | b'LIBARCHIVE.xattr.' <encoded_name> b'=' <base64>
# POSIX times are not negative (a negative time is not portable, POSIX rationale).
<pax_time>  ::= <digit>{1,18} (b'.' <digit>{1,12})?
<decimal>   ::= <digit>{1,18}
# File flags as BSD chflags names, the names libarchive reads ("no" clears a flag).
<file_flags> ::= <file_flag> (b',' <file_flag>){0,2}
<file_flag>  ::= b'uchg' | b'nouchg' | b'schg' | b'noschg' | b'uappnd' | b'sappnd' | b'nodump' \
               | b'dump' | b'opaque' | b'hidden' | b'arch' | b'uunlnk'
# An extended attribute name in URL encoding and its value in base64.
<encoded_name> ::= (<attr_char> | b'.' | b'%' <hex_digit> <hex_digit>){1,8}
<hex_digit>    ::= rb'[0-9A-F]'
<base64>       ::= <base64_quad>{0,3} (<base64_char>{2} b'==' | <base64_char>{3} b'=')?
<base64_quad>  ::= <base64_char>{4}
<base64_char>  ::= rb'[A-Za-z0-9+/]'

# Access control lists (SCHILY.acl.*), entries separated by commas. A POSIX.1e list is a valid
# ACL (POSIX.1e acl_valid): the owner (user::), owning group (group::) and other entries once
# each, and a mask entry, which a list that names a user or group must have; a named entry
# gives the user or group name or number and, optionally, a numeric ID after its permissions.
# Tags may be written as initials, other and mask also as "other:rwx", permissions are r, w and
# x in this order, each or a dash in its place. In a default list each entry may start with
# "default:" or "d:". An NFSv4 entry names owner@, group@, everyone@, or a user or group, then
# permissions, inheritance flags, the type and an optional numeric ID.
<acl_record>    ::= <acl_length> b' ' <acl_value> b'\n'
<acl_length>    ::= <digit>{1,3}
<acl_value>     ::= b'SCHILY.acl.access=' <posix_acl> | b'SCHILY.acl.default=' <default_acl> \
                  | b'SCHILY.acl.ace=' <nfs4_acl>
<posix_acl>     ::= <user_obj> b',' <group_obj> b',' <other_obj> \
                  | <user_obj> b',' <group_obj> b',' <mask_obj> b',' <other_obj> \
                  | <user_obj> b',' <named_obj> b',' <group_obj> b',' <mask_obj> b',' <other_obj>
<default_acl>   ::= <default_mark> <user_obj> b',' <default_mark> <group_obj> b',' <default_mark> <other_obj> \
                  | <default_mark> <user_obj> b',' <default_mark> <group_obj> b',' <default_mark> <mask_obj> b',' <default_mark> <other_obj> \
                  | <default_mark> <user_obj> b',' <default_mark> <named_obj> b',' <default_mark> <group_obj> b',' <default_mark> <mask_obj> b',' <default_mark> <other_obj>
<default_mark>  ::= b'' | b'default:' | b'd:'
<user_obj>      ::= (b'user' | b'u') b'::' <acl_mode>
<group_obj>     ::= (b'group' | b'g') b'::' <acl_mode>
<named_obj>     ::= <owner_tag> b':' <qualifier> b':' <acl_mode> (b':' <acl_id>)?
<mask_obj>      ::= (b'mask' | b'm') (b'::' | b':') <acl_mode>
<other_obj>     ::= (b'other' | b'o') (b'::' | b':') <acl_mode>
<owner_tag>     ::= b'user' | b'u' | b'group' | b'g'
<acl_mode>      ::= <read_perm> <write_perm>? <exec_perm>? | <write_perm> <exec_perm>? | <exec_perm>
<read_perm>     ::= b'r' | b'-'
<write_perm>    ::= b'w' | b'-'
<exec_perm>     ::= b'x' | b'-'
<nfs4_acl>      ::= <nfs4_entry> (b',' <nfs4_entry>){0,3}
<nfs4_entry>    ::= <nfs4_who> b':' <nfs4_perms> b':' <nfs4_flags> b':' <nfs4_type> (b':' <acl_id>)?
<nfs4_who>      ::= b'owner@' | b'group@' | b'everyone@' | b'user:' <qualifier> | b'group:' <qualifier>
<nfs4_perms>    ::= <perm_char>{1,14}
<perm_char>     ::= rb'[rwxpDdaARWcCos-]'
<nfs4_flags>    ::= <flag_char>{0,7}
<flag_char>     ::= rb'[fdinSFI-]'
<nfs4_type>     ::= b'allow' | b'deny' | b'audit' | b'alarm'
<qualifier>     ::= <name_start> <user_char>{0,7} | <digit>{1,6}
<name_start>    ::= rb'[a-z_]'
<acl_id>        ::= <digit>{1,6}

# A pax extended header before a link may start with a linkpath record, which replaces the
# link name field.
<link_extension> ::= <link_ext_pre> <link_ext_chksum> <pax_post> <link_records> <link_ext_pad>
<link_ext_pre>   ::= <name> <mode> <id> <id> <link_ext_size> <mtime>
<link_ext_size>  ::= <octal12>
<link_records>   ::= <linkpath_record> <pax_record>{0,3} <acl_record>?
<link_ext_pad>   ::= <nul>*
<linkpath_record> ::= <linkpath_length> b' linkpath=' <path> b'\n'
<linkpath_length> ::= <digit>{1,3}
<link_ext_chksum> ::= <byte>{8}
<charset>   ::= b'ISO-IR 10646 2000 UTF-8' | b'BINARY'
<attribute> ::= <attr_char>{1,8}
<attr_char> ::= rb'[a-z]'
<text>      ::= <text_char>{0,16}
<text_char> ::= rb'[\x20-\x7e]'
<digit>     ::= rb'[0-9]'

# pax global header: comment records for the whole archive.
<global_header>  ::= <global_pre> <global_chksum> <global_post> <global_records> <global_pad>
<global_pre>     ::= <name> <mode> <id> <id> <global_size> <mtime>
<global_post>    ::= b'g' <no_link> b'ustar\x00' b'00' <owner> <no_devices> <prefix> rb'\x00{12}'
<global_size>    ::= <octal12>
<global_records> ::= <global_record>{1,2}
<global_pad>     ::= <nul>*
<global_record>  ::= <global_length> b' comment=' <text> b'\n'
<global_length>  ::= <digit>{1,3}

# Checksum fields of the headers.
<v7_file_chksum> ::= <byte>{8}
<v7_link_chksum> ::= <byte>{8}
<v7_dir_chksum> ::= <byte>{8}
<ustar_file_chksum> ::= <byte>{8}
<ustar_link_chksum> ::= <byte>{8}
<ustar_device_chksum> ::= <byte>{8}
<ustar_node_chksum> ::= <byte>{8}
<gnu_file_chksum> ::= <byte>{8}
<gnu_link_chksum> ::= <byte>{8}
<gnu_device_chksum> ::= <byte>{8}
<gnu_node_chksum> ::= <byte>{8}
<long_name_chksum> ::= <byte>{8}
<long_link_chksum> ::= <byte>{8}
<pax_chksum> ::= <byte>{8}
<global_chksum> ::= <byte>{8}

# Fixed-width text fields: name and link name 100 bytes, user and group names 32, prefix 155.
where forall <f> in <name>: <f>.<name_pad> == bytes(100 - len(bytes(<f>.<path>)))
where forall <f> in <link_name>: <f>.<link_pad> == bytes(100 - len(bytes(<f>.<path>)))
where forall <f> in <owner_name>: <f>.<owner_pad> == bytes(32 - len(bytes(<f>.<user>)))
where forall <f> in <prefix>: <f>.<prefix_pad> == bytes(155 - len(bytes(<f>.<prefix_text>)))

# The size field of a regular file is its data length; the data ends on a block boundary.
where forall <m> in <v7_file>: <m>.<v7_file_pre>.<v7_size> == v7_octal_size(len(bytes(<m>.<file_content>.<data>)))
where forall <m> in <ustar_file>: <m>.<ustar_file_pre>.<ustar_size> == octal_size(len(bytes(<m>.<file_content>.<data>)))
where forall <m> in <gnu_file>: <m>.<gnu_file_pre>.<gnu_size> == octal_size(len(bytes(<m>.<file_content>.<data>)))
where forall <c> in <file_content>: <c>.<data_pad> == block_padding(len(bytes(<c>.<data>)))

# Extension headers: size of the body, block padding.
where forall <h> in <long_name>: <h>.<long_name_pre>.<long_name_size> == octal_size(len(bytes(<h>.<long_name_body>)))
where forall <h> in <long_name>: <h>.<long_name_pad> == block_padding(len(bytes(<h>.<long_name_body>)))
where forall <h> in <long_link>: <h>.<long_link_pre>.<long_link_size> == octal_size(len(bytes(<h>.<long_link_body>)))
where forall <h> in <long_link>: <h>.<long_link_pad> == block_padding(len(bytes(<h>.<long_link_body>)))
where forall <h> in <pax_extension>: <h>.<pax_pre>.<pax_size> == octal_size(len(bytes(<h>.<pax_records>)))
where forall <h> in <pax_extension>: <h>.<pax_pad> == block_padding(len(bytes(<h>.<pax_records>)))
where forall <r> in <pax_record>: <r>.<record_length> == pax_record_length(bytes(<r>.<keyword_value>))
where forall <r> in <acl_record>: <r>.<acl_length> == pax_record_length(bytes(<r>.<acl_value>))
where forall <h> in <link_extension>: <h>.<link_ext_pre>.<link_ext_size> == octal_size(len(bytes(<h>.<link_records>)))
where forall <h> in <link_extension>: <h>.<link_ext_pad> == block_padding(len(bytes(<h>.<link_records>)))
where forall <r> in <linkpath_record>: <r>.<linkpath_length> == pax_record_length(b'linkpath=' + bytes(<r>.<path>))
where <global_size> == octal_size(len(bytes(<global_records>)))
where <global_pad> == block_padding(len(bytes(<global_records>)))
where forall <r> in <global_record>: <r>.<global_length> == pax_record_length(b'comment=' + bytes(<r>.<text>))

# Header checksum: the octal sum of the header's bytes with the checksum field read as eight
# spaces, as six digits, a NUL and a space.
where forall <h> in <v7_file>: <h>.<v7_file_chksum> == header_checksum(bytes(<h>.<v7_file_pre>), bytes(<h>.<v7_file_post>))
where forall <h> in <v7_link>: <h>.<v7_link_chksum> == header_checksum(bytes(<h>.<v7_entry_pre>), bytes(<h>.<v7_link_post>))
where forall <h> in <v7_directory>: <h>.<v7_dir_chksum> == header_checksum(bytes(<h>.<v7_entry_pre>), bytes(<h>.<v7_dir_post>))
where forall <h> in <ustar_file>: <h>.<ustar_file_chksum> == header_checksum(bytes(<h>.<ustar_file_pre>), bytes(<h>.<ustar_file_post>))
where forall <h> in <ustar_link>: <h>.<ustar_link_chksum> == header_checksum(bytes(<h>.<entry_pre>), bytes(<h>.<ustar_link_post>))
where forall <h> in <ustar_device>: <h>.<ustar_device_chksum> == header_checksum(bytes(<h>.<entry_pre>), bytes(<h>.<ustar_device_post>))
where forall <h> in <ustar_node>: <h>.<ustar_node_chksum> == header_checksum(bytes(<h>.<entry_pre>), bytes(<h>.<ustar_node_post>))
where forall <h> in <gnu_file>: <h>.<gnu_file_chksum> == header_checksum(bytes(<h>.<gnu_file_pre>), bytes(<h>.<gnu_file_post>))
where forall <h> in <gnu_link>: <h>.<gnu_link_chksum> == header_checksum(bytes(<h>.<gnu_entry_pre>), bytes(<h>.<gnu_link_post>))
where forall <h> in <gnu_device>: <h>.<gnu_device_chksum> == header_checksum(bytes(<h>.<gnu_entry_pre>), bytes(<h>.<gnu_device_post>))
where forall <h> in <gnu_node>: <h>.<gnu_node_chksum> == header_checksum(bytes(<h>.<gnu_entry_pre>), bytes(<h>.<gnu_node_post>))
where forall <h> in <long_name>: <h>.<long_name_chksum> == header_checksum(bytes(<h>.<long_name_pre>), bytes(<h>.<long_name_post>))
where forall <h> in <long_link>: <h>.<long_link_chksum> == header_checksum(bytes(<h>.<long_link_pre>), bytes(<h>.<long_link_post>))
where forall <h> in <pax_extension>: <h>.<pax_chksum> == header_checksum(bytes(<h>.<pax_pre>), bytes(<h>.<pax_post>))
where forall <h> in <link_extension>: <h>.<link_ext_chksum> == header_checksum(bytes(<h>.<link_ext_pre>), bytes(<h>.<pax_post>))
where <global_chksum> == header_checksum(bytes(<global_pre>), bytes(<global_post>))

# A hard link names a member archived before it (POSIX ustar: LNKTYPE links to a file
# previously archived).
where hard_links_resolve(bytes(<start>))


def octal_size(length):
    """The size field: eleven octal digits and a NUL."""
    return b"%011o\x00" % length


def v7_octal_size(length):
    """The size field of a v7 header: eleven octal digits and a space."""
    return b"%011o " % length


def block_padding(length):
    """The zeros after `length` bytes of data up to the next 512-byte boundary."""
    return bytes(-length % 512)


def header_checksum(pre, post):
    """The checksum field of a header whose bytes before and after the field are `pre` and
    `post`: the field counts as eight spaces in the sum."""
    return b"%06o\x00 " % (sum(pre) + 8 * 32 + sum(post))


def pax_record_length(keyword_value):
    """The decimal length of the pax record "<length> <keyword_value>\n", its digits included."""
    rest = len(keyword_value) + 2
    length = rest + 1
    while length != len(str(length)) + rest:
        length += 1
    return str(length).encode()


def hard_links_resolve(archive):
    """Whether every hard link ('1') of a tar archive names a member before it: its link name
    (or GNU long link, or pax linkpath) is the name of an earlier member header, with that
    header's ustar prefix, GNU long name or pax path applied. A field the other constraints
    have not set yet reads as empty."""
    names, position = set(), 0
    long_name = long_link = None
    records = {}
    while position + 512 <= len(archive) and any(archive[position:position + 512]):
        header = archive[position:position + 512]
        typeflag, size = header[156:157], octal(header[124:136])
        body = archive[position + 512:position + 512 + size]
        position += 512 + -(-size // 512) * 512
        if typeflag == b"x":
            records = pax_records(body)
        elif typeflag in (b"L", b"K"):
            text = body.split(b"\x00")[0]
            long_name, long_link = (text, long_link) if typeflag == b"L" else (long_name, text)
        elif typeflag != b"g":
            name, link = header[:100].split(b"\x00")[0], header[157:257].split(b"\x00")[0]
            if header[257:263] == b"ustar\x00" and header[345]:
                name = header[345:500].split(b"\x00")[0] + b"/" + name
            name = records.get(b"path", long_name or name)
            link = records.get(b"linkpath", long_link or link)
            if typeflag == b"1" and link not in names:
                return False
            names.add(name)
            long_name = long_link = None
            records = {}
    return True


def octal(field):
    """The value of an octal numeric field, 0 if it holds no octal number."""
    digits = field.strip(b"\x00 ")
    return int(digits, 8) if digits and all(48 <= c <= 55 for c in digits) else 0


def pax_records(body):
    """keyword -> value of the records "<length> <keyword>=<value>\\n" of a pax header body."""
    records, start = {}, 0
    while start < len(body):
        length = body[start:start + 4].split(b" ")[0]
        if not length.isdigit() or int(length) < len(length) + 2:
            break
        record = body[start + len(length) + 1:start + int(length) - 1]
        keyword, _, value = record.partition(b"=")
        records[keyword] = value
        start += int(length)
    return records
