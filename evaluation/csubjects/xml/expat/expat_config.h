/* Minimal hand-written expat_config.h for the XML subject of the evaluation (Expat 2.6.4).
 *
 * Replaces the configure-generated header so lib/xmlparse.c, lib/xmlrole.c and lib/xmltok.c
 * compile without autotools/CMake. The feature macros match Expat's default build: general and
 * parameter entities (XML_GE, XML_DTD), namespace support (XML_NS), 1024 context bytes. Entropy
 * comes from /dev/urandom (portable Linux/macOS), but the harness fixes the hash salt with
 * XML_SetHashSalt, so no entropy is read and coverage is deterministic.
 */
#ifndef EXPAT_CONFIG_H
#define EXPAT_CONFIG_H 1

/* 1234 = little-endian (x86-64, arm64). */
#define BYTEORDER 1234

#define XML_DEV_URANDOM 1
#define XML_GE 1
#define XML_DTD 1
#define XML_NS 1
#define XML_CONTEXT_BYTES 1024

#endif /* EXPAT_CONFIG_H */
