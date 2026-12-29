"""The evaluation's subjects: the 8 large specifications, one benchmark.

The small and rich specifications of harness/formats stay registered for the tests; no stage
of the campaign runs them.
"""

from __future__ import annotations

BENCHMARK: tuple[str, ...] = (
    "png_large", "bmp_large", "tga_large", "cbor_large", "tar_large", "wave_large",
    "json_large", "xml_large")
