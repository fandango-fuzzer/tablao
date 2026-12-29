# Results

A declared class is one of the subject's labeller, an inferred class one of Tablao's. A subject's observed classes are the declared classes any arm produced in any stored run; k is their number.

## Subjects

| subject | spec lines | declared classes | observed classes (k) | inferred classes | parser | implementations | ceiling s | budget T s |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| png_large | 326 | 30 | 30 | 30 | libspng 0.7.4 | 11 | 183 | 91.3 |
| bmp_large | 117 | 64 | 64 | 32 | stb_image 2.30 | 12 | 507 | 253 |
| tga_large | 58 | 56 | 56 | 28 | stb_image 2.30 | 10 | 600 | 335 |
| cbor_large | 156 | 32 | 32 | 32 | tinycbor 0.6.0 | 6 | 120 | 2.8 |
| tar_large | 297 | 39 | 39 | 32 | libarchive 3.8.7 | 8 | 303 | 152 |
| wave_large | 101 | 60 | 60 | 20 | dr_wav 0.14.5 (dr_libs fa931f3285ced10ace628f7f1ac951e1951e7ea6) | 9 | 145 | 72.6 |
| json_large | 37 | 28 | 28 | 32 | cJSON 1.7.18 | 14 | 120 | 2.3 |
| xml_large | 284 | 76 | 73 | 32 | Expat 2.6.4 (libexpat; xmlparse.c, xmlrole.c, xmltok.c) | 9 | 120 | 14.1 |

## RQ1. What equivalence classes does Tablao infer, and how sensitive are they to the specification's wording?

### Setup

Tablao's inference seconds (median and maximum over its P1 seeds) and inferred classes (median), and each main arm's median setup seconds, over the seeds where its process delivered; failed: Tablao's seeds whose process crashed or hung (timed out: hung past its time limit, so its inference took at least that long), which these columns leave out.

| subject | inference s | inference max s | inferred classes | failed | tablao setup s | tablao-noturns setup s | tablao-nopartition setup s | fandango setup s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | 7.82 | 8.96 | 30 | 0 | 8.11 | 7.95 | 0.5 | 0.000293 |
| bmp_large | 6.23 | 9.44 | 32 | 0 | 6.43 | 6.06 | 0.38 | 0.00025 |
| tga_large | 2.63 | 3.51 | 28 | 0 | 2.71 | 2.69 | 0.168 | 0.000159 |
| cbor_large | 2.09 | 4.12 | 32 | 0 | 2.45 | 2.26 | 0.0823 | 0.000169 |
| tar_large | 15.1 | 19.8 | 32 | 0 | 15.4 | 15.6 | 0.479 | 0.000241 |
| wave_large | 2.15 | 3.15 | 20 | 0 | 2.26 | 2.21 | 0.282 | 0.000203 |
| json_large | 0.883 | 4.8 | 32 | 0 | 1.02 | 0.923 | 0.0265 | 0.000116 |
| xml_large | 7.57 | 7.89 | 32 | 0 | 8.14 | 7.95 | 0.09 | 0.000163 |


### Invariance: the same distinctions written another way

ARI marked * is a lower bound: the original's split-field signature does not determine its class there (repeated or nested choices), so even the original against itself scores below 1.

| Subject | Variant | Inferred classes | Lifted | ARI vs original | Classes within k (median) | Per seed | A12 vs original |
|---|---|---|---|---|---|---|---|
| bmp_large | original | 32 | - | 0.94* | 46 of 64 | 46 45 48 46 46 48 45 44 50 49 47 44 45 47 45 45 47 45 46 44 44 43 45 46 46 52 43 50 40 46 | 0.50 |
| bmp_large | reorder | 32 | - | 0.94* | 48 of 64 | 50 48 49 42 48 47 49 46 47 45 43 49 48 43 48 46 46 50 49 47 51 47 48 45 49 44 49 44 48 48 | 0.66 |
| bmp_large | membership | 32 | <bit_count>, <compression> | 0.94* | 46 of 64 | 46 45 48 46 46 48 45 44 50 49 47 44 45 47 45 45 47 45 46 44 44 43 45 46 46 52 43 50 40 46 | 0.50 |
| bmp_large | disjunction | 32 | <bit_count>, <compression> | 0.94* | 46 of 64 | 46 45 48 46 46 48 45 44 50 49 47 44 45 47 45 45 47 45 46 44 44 43 45 46 46 52 43 50 40 46 | 0.50 |
| bmp_large | inline | 32 | <bit_count>, <compression> | 0.94* | 47 of 64 | 44 43 45 49 50 43 48 45 45 48 48 51 49 42 49 50 50 46 47 45 46 47 45 50 44 43 51 48 47 48 | 0.61 |
| bmp_large | combined | 32 | <bit_count>, <compression> | 0.94* | 46 of 64 | 42 47 45 45 51 41 48 49 44 42 44 46 48 47 47 40 44 47 49 43 42 47 47 41 49 46 43 46 46 45 | 0.47 |
| cbor_large | original | 32 | - | 0.88* | 20 of 32 | 18 19 18 20 18 19 20 20 21 20 21 22 19 21 19 21 19 21 20 20 21 21 19 20 19 18 19 21 20 22 | 0.50 |
| cbor_large | reorder | 32 | - | 0.80* | 20 of 32 | 20 21 20 20 20 20 20 19 18 22 19 20 21 19 18 22 21 23 20 20 20 20 20 19 19 21 22 19 21 22 | 0.57 |
| cbor_large | membership | no change | | | | | |
| cbor_large | disjunction | no change | | | | | |
| cbor_large | inline | 32 | - | 0.76* | 21 of 32 | 23 22 21 22 21 21 20 20 23 22 20 23 20 22 23 21 20 21 19 21 19 21 19 21 24 22 23 20 21 19 | 0.74 |
| cbor_large | combined | 32 | <th_any> | 0.79* | 21 of 32 | 21 20 22 21 19 20 21 20 19 21 21 22 21 21 19 19 19 22 23 19 22 21 22 20 22 20 21 20 19 22 | 0.67 |
| json_large | original | 32 | - | 0.90* | 19 of 28 | 18 19 20 20 19 19 18 20 20 20 20 19 19 20 20 18 19 20 19 18 19 19 19 19 18 18 19 19 19 19 | 0.50 |
| json_large | reorder | 32 | - | 0.71* | 20 of 28 | 20 20 20 20 19 20 21 18 20 20 20 19 20 19 20 20 19 21 21 20 20 20 19 20 20 20 20 20 20 20 | 0.77 |
| json_large | membership | 32 | <literal> | 0.90* | 19 of 28 | 18 19 20 20 19 19 18 20 20 20 20 19 19 20 20 18 19 20 19 18 19 19 19 19 18 18 19 19 19 19 | 0.50 |
| json_large | disjunction | 32 | <literal> | 0.77* | 20 of 28 | 19 19 22 20 19 18 18 20 23 21 20 20 21 21 20 20 19 21 21 18 19 20 18 21 21 18 19 21 20 20 | 0.69 |
| json_large | inline | 32 | <literal> | 0.79* | 19 of 28 | 19 19 20 20 19 18 20 20 19 20 20 19 19 19 19 19 19 18 18 18 18 19 19 19 19 18 19 18 19 20 | 0.46 |
| json_large | combined | 32 | <literal> | 0.71* | 20 of 28 | 20 19 20 19 19 20 21 18 19 19 20 20 20 20 20 20 19 21 21 20 20 20 19 20 20 20 20 20 20 20 | 0.75 |
| png_large | original | 30 | - | 1.00 | 30 of 30 | 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 | 0.50 |
| png_large | reorder | 30 | - | 1.00 | 30 of 30 | 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 | 0.50 |
| png_large | membership | 30 | <colour_type>, <interlace>, <bit_depth> | 1.00 | 30 of 30 | 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 | 0.50 |
| png_large | disjunction | 30 | <colour_type>, <interlace>, <bit_depth> | 1.00 | 30 of 30 | 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 | 0.50 |
| png_large | inline | 30 | <bit_depth>, <colour_type>, <interlace> | 1.00 | 30 of 30 | 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 | 0.50 |
| png_large | combined | 30 | <bit_depth>, <colour_type>, <interlace> | 1.00 | 30 of 30 | 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 30 | 0.50 |
| tar_large | original | 32 | - | 0.65* | 23 of 39 | 21 23 25 25 23 24 21 25 24 24 24 22 21 25 25 24 25 25 23 20 21 23 21 19 20 24 23 20 21 20 | 0.50 |
| tar_large | reorder | 32 | - | 0.61* | 25 of 39 | 26 26 23 25 26 27 27 24 24 23 23 23 27 24 27 27 25 26 24 24 23 21 26 28 28 24 27 26 25 24 | 0.80 |
| tar_large | membership | no change | | | | | |
| tar_large | disjunction | no change | | | | | |
| tar_large | inline | no change | | | | | |
| tar_large | combined | 32 | - | 0.61* | 25 of 39 | 26 26 23 25 26 27 27 24 24 23 23 23 27 24 27 27 25 26 24 24 23 21 26 28 28 24 27 26 25 24 | 0.80 |
| tga_large | original | 28 | - | 1.00 | 37 of 56 | 37 38 35 31 37 34 36 34 34 39 36 35 34 38 35 41 35 37 37 37 36 39 37 41 35 39 37 36 38 37 | 0.50 |
| tga_large | reorder | 28 | - | 1.00 | 37 of 56 | 37 38 40 34 37 37 37 37 37 41 38 38 34 38 32 35 40 35 36 35 36 38 37 38 37 37 36 33 36 34 | 0.52 |
| tga_large | membership | 28 | <pixel_depth>, <cmap_entry_size>, <colour_mapped>, <true_colour>, <grayscale>, <descriptor> | 1.00 | 37 of 56 | 37 38 35 31 37 34 36 34 34 39 36 35 34 38 35 41 35 37 37 37 36 39 37 41 35 39 37 36 38 37 | 0.50 |
| tga_large | disjunction | 28 | <pixel_depth>, <cmap_entry_size>, <colour_mapped>, <true_colour>, <grayscale>, <descriptor> | 1.00 | 37 of 56 | 37 38 35 31 37 34 36 34 34 39 36 35 34 38 35 41 35 37 37 37 36 39 37 41 35 39 37 36 38 37 | 0.50 |
| tga_large | inline | 28 | - | 1.00 | 38 of 56 | 38 40 38 38 34 39 39 34 34 36 36 29 38 34 38 38 37 37 36 39 39 40 36 39 35 39 38 36 36 38 | 0.59 |
| tga_large | combined | 28 | <image_type>, <pixel_depth>, <cmap_entry_size>, <colour_mapped>, <true_colour>, <grayscale>, <descriptor> | 1.00 | 37 of 56 | 35 40 34 38 39 35 35 33 41 36 35 37 31 42 36 39 37 40 37 40 39 34 37 39 33 34 38 38 37 38 | 0.55 |
| wave_large | original | 20 | - | 1.00 | 60 of 60 | 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 | 0.50 |
| wave_large | reorder | 20 | - | 1.00 | 60 of 60 | 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 | 0.50 |
| wave_large | membership | 20 | <encoding>, <cb_size>, <bits> | 1.00 | 60 of 60 | 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 | 0.50 |
| wave_large | disjunction | 20 | <encoding>, <cb_size>, <bits> | 1.00 | 60 of 60 | 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 | 0.50 |
| wave_large | inline | 20 | <encoding>, <cb_size>, <bits> | 1.00 | 60 of 60 | 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 | 0.50 |
| wave_large | combined | 20 | <encoding>, <cb_size>, <bits> | 1.00 | 60 of 60 | 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 60 | 0.50 |
| xml_large | original | 32 | - | 1.00* | 29 of 76 | 32 30 27 29 31 29 31 28 27 30 25 31 29 29 29 27 29 26 31 26 30 28 27 28 29 29 31 30 26 28 | 0.50 |
| xml_large | reorder | 32 | - | 0.99* | 30 of 76 | 30 33 31 30 28 27 32 30 29 28 32 28 30 30 31 29 30 27 29 28 32 30 31 29 27 30 26 29 29 30 | 0.61 |
| xml_large | membership | no change | | | | | |
| xml_large | disjunction | no change | | | | | |
| xml_large | inline | no change | | | | | |
| xml_large | combined | 32 | - | 0.99* | 30 of 76 | 30 33 31 30 28 27 32 30 29 28 32 28 30 30 31 29 30 27 29 28 32 30 31 29 27 30 26 29 29 30 | 0.61 |



## RQ2. How does Tablao compare with Fandango and Peach in equivalence-class and parser-code coverage?

Per subject and arm (Tablao for reference): the share of its inputs in its most common declared class and their evenness over the k observed classes (from its class frequencies, pooled over seeds), the observed classes it missed within 300 inputs and within 10 min (median over seeds; in parentheses those it missed in every seed), its valid inputs within 300 and within 10 min and its validity in 10 min (medians), the predicted inputs to see every observed class from its frequencies (never: a class it never produced), and the observed inputs to every class in the subject's longest view (median over seeds; > n: the median seed did not reach them within its view, or a slower seed's view ended before it, n a lower bound on the median; seeds that reached them in parentheses). Lasted: the seconds its 10 min view actually lasted (median over seeds), with the seeds whose run the memory ceiling or an error ended before the budget (cut); its columns within 10 min cover that time only.

| subject | k | arm | top share | evenness | missed in 300 | missed in 10 min | valid in 300 | valid in 10 min | validity | lasted s | predicted inputs | observed inputs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | 30 | fandango | 1 | -0 | 30 (30) | 30 (29) | 0 | 0 | 0 | 600 | never | > 0 (0/30) |
| png_large | 30 | tablao-nopartition | 0.389 | 0.663 | 27 (14) | 24 (2) | 3.5 | 12 | 1 | 600 | never | > 12 (0/30) |
| png_large | 30 | tablao-noturns | 0.0349 | 1 | 0 (0) | 0 (0) | 300 | 1496 | 1 | 600 | 120 | 103 (30/30) |
| png_large | 30 | tablao | 0.0336 | 1 | 0 (0) | 0 (0) | 300 | 1536 | 1 | 600 | 120 | 30 (30/30) |
| bmp_large | 64 | fandango | - | - | 64 (64) | 64 (64) | 0 | 0 | 0 | 600 (cut 11/30) | - | > 0 (0/30) |
| bmp_large | 64 | tablao-nopartition | - | - | 64 (64) | 64 (64) | 0 | 0 | 0 | 19.3 (cut 30/30) | - | > 0 (0/30) |
| bmp_large | 64 | tablao-noturns | 0.0359 | 0.979 | 2 (0) | 0 (0) | 300 | 605 | 1 | 600 | 447 | 442 (27/30) |
| bmp_large | 64 | tablao | 0.0311 | 0.984 | 1 (0) | 0 (0) | 300 | 690 | 1 | 600 | 429 | 347 (30/30) |
| tga_large | 56 | fandango | 0.385 | 0.343 | 56 (49) | 56 (48) | 0 | 0 | 0 | 600 | never | > 0 (0/30) |
| tga_large | 56 | tablao-nopartition | 0.202 | 0.585 | 38 (32) | 37 (29) | 300 | 520 | 1 | 600 | never | > 520 (0/30) |
| tga_large | 56 | tablao-noturns | 0.0339 | 0.951 | 3.5 (0) | 0 (0) | 300 | 605 | 1 | 600 | 586 | 468 (20/30) |
| tga_large | 56 | tablao | 0.0338 | 0.948 | 2 (0) | 0 (0) | 300 | 594 | 1 | 600 | 608 | 454 (23/30) |
| cbor_large | 32 | fandango | 0.103 | 0.908 | 5 (1) | 0 (0) | 300 | 239368 | 1 | 600 | 2613 | 5621 (30/30) |
| cbor_large | 32 | tablao-nopartition | 0.0822 | 0.899 | 4 (1) | 0 (0) | 300 | 207132 | 1 | 600 | 33497 | 36412 (30/30) |
| cbor_large | 32 | tablao-noturns | 0.154 | 0.75 | 9 (3) | 1 (0) | 300 | 202118 | 1 | 600 | 233093 | > 166560 (13/30) |
| cbor_large | 32 | tablao | 0.127 | 0.857 | 4 (2) | 0 (0) | 300 | 74888 | 1 | 600 | 48602 | 31552 (23/30) |
| tar_large | 39 | fandango | 0.132 | 0.847 | 12 (12) | 12 (12) | 300 | 5086 | 1 | 176 (cut 30/30) | never | > 5086 (0/30) |
| tar_large | 39 | tablao-nopartition | 0.119 | 0.891 | 4 (0) | 1 (0) | 300 | 1614 | 1 | 600 | 4311 | > 1608 (3/30) |
| tar_large | 39 | tablao-noturns | 0.124 | 0.881 | 3 (0) | 0.5 (0) | 300 | 1057 | 1 | 600 | 1219 | > 985 (15/30) |
| tar_large | 39 | tablao | 0.0913 | 0.915 | 2 (0) | 0 (0) | 300 | 1127 | 1 | 600 | 946 | 970 (18/30) |
| wave_large | 60 | fandango | 0.162 | 0.718 | 58 (28) | 55 (23) | 300 | 1831 | 1 | 600 | never | > 1831 (0/30) |
| wave_large | 60 | tablao-nopartition | 0.298 | 0.666 | 45 (13) | 34 (5) | 37.5 | 133 | 1 | 600 | never | > 133 (0/30) |
| wave_large | 60 | tablao-noturns | 0.0565 | 0.897 | 6 (0) | 0 (0) | 300 | 2520 | 1 | 600 | 837 | 739 (30/30) |
| wave_large | 60 | tablao | 0.0372 | 0.915 | 0 (0) | 0 (0) | 300 | 1713 | 1 | 600 | 660 | 60 (30/30) |
| json_large | 28 | fandango | 0.103 | 0.89 | 5 (1) | 0 (0) | 300 | 468877 | 1 | 600 | 7907 | 17130 (30/30) |
| json_large | 28 | tablao-nopartition | 0.112 | 0.89 | 3 (1) | 0 (0) | 300 | 437781 | 1 | 600 | 12274 | 11526 (30/30) |
| json_large | 28 | tablao-noturns | 0.175 | 0.816 | 5 (0) | 0 (0) | 300 | 216500 | 1 | 600 | 16857 | 22207 (30/30) |
| json_large | 28 | tablao | 0.141 | 0.868 | 2 (0) | 0 (0) | 300 | 75118 | 1 | 600 | 2401 | 2188 (30/30) |
| xml_large | 73 | fandango | 0.175 | 0.571 | 55 (34) | 23 (13) | 300 | 108411 | 1 | 600 | never | > 108411 (0/30) |
| xml_large | 73 | tablao-nopartition | 0.167 | 0.677 | 41 (21) | 15 (8) | 300 | 53091 | 1 | 600 | never | > 53091 (0/30) |
| xml_large | 73 | tablao-noturns | 0.163 | 0.564 | 53 (27) | 24 (9) | 300 | 42325 | 1 | 600 | never | > 42325 (0/30) |
| xml_large | 73 | tablao | 0.0957 | 0.774 | 33 (16) | 11 (1) | 300 | 11224 | 1 | 600 | never | > 11224 (0/30) |

## RQ3. What do partitioning and turns each add to Tablao?

Medians over seeds; Â12 of Tablao against the arm, + win, = tie, - loss after Holm over the subjects, one family per comparison and metric.

### Classes within the first k inputs

Observed classes among each arm's first k inputs (the primary metric).

| subject | k | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | 30 | 30 | 19.5 | 1.00 + | 3 | 1.00 + | 0 | 1.00 + |
| bmp_large | 64 | 46 | 40 | 0.98 + | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 56 | 37 | 32 | 0.95 + | 13 | 1.00 + | 0 | 1.00 + |
| cbor_large | 32 | 20 | 13 | 1.00 + | 19 | 0.73 + | 15 | 0.98 + |
| tar_large | 39 | 23 | 20 | 0.83 + | 21 | 0.79 + | 19 | 0.91 + |
| wave_large | 60 | 60 | 31 | 1.00 + | 15 | 1.00 + | 2 | 1.00 + |
| json_large | 28 | 19 | 14 | 1.00 + | 17 | 0.82 + | 15 | 0.98 + |
| xml_large | 73 | 28 | 14 | 1.00 + | 20 | 0.99 + | 12 | 1.00 + |

- Tablao against tablao-noturns on classes@k: 8 wins, 0 ties, 0 losses
- Tablao against tablao-nopartition on classes@k: 8 wins, 0 ties, 0 losses
- Tablao against fandango on classes@k: 8 wins, 0 ties, 0 losses

### Code groups within the first k inputs

The code groups among each arm's first k inputs: declared classes whose inputs reach the same parser code count as one (RQ2, declared classes in the parser's code).

| subject | k | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | 30 | 30 | 19.5 | 1.00 + | 3 | 1.00 + | 0 | 1.00 + |
| bmp_large | 64 | 44 | 38.5 | 0.97 + | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 56 | 31 | 27 | 0.94 + | 12 | 1.00 + | 0 | 1.00 + |
| cbor_large | 32 | 20 | 13 | 1.00 + | 19 | 0.73 + | 15 | 0.98 + |
| tar_large | 39 | 23 | 20 | 0.83 + | 21 | 0.79 + | 19 | 0.91 + |
| wave_large | 60 | 51 | 28.5 | 1.00 + | 14 | 1.00 + | 2 | 1.00 + |
| json_large | 28 | 19 | 14 | 1.00 + | 17 | 0.82 + | 15 | 0.98 + |
| xml_large | 73 | 28 | 14 | 1.00 + | 20 | 0.99 + | 12 | 1.00 + |

- Tablao against tablao-noturns on groups@k: 8 wins, 0 ties, 0 losses
- Tablao against tablao-nopartition on groups@k: 8 wins, 0 ties, 0 losses
- Tablao against fandango on groups@k: 8 wins, 0 ties, 0 losses

### Tablao's own classes within one round

The inferred classes, which Tablao and Tablao without turns share (Tablao without a partition has one): those among each arm's first c inputs, c their number (one round), and the inputs by which every one has appeared (median over seeds, censored at the recorded 1000), next to the inputs chance needs, predicted from Tablao without turns' shares of them.

| subject | c | tablao within c | tablao-noturns within c | Â12 | tablao inputs to every class | tablao-noturns inputs to every class | predicted by chance |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 30 | 30 | 19.5 | 1.00 + | 30 (30/30) | 103 (30/30) | 121 |
| bmp_large | 32 | 32 | 20 | 1.00 + | 32 (30/30) | 137 (30/30) | 159 |
| tga_large | 28 | 28 | 18 | 1.00 + | 28 (30/30) | 98 (30/30) | 116 |
| cbor_large | 32 | 32 | 13 | 1.00 + | 32 (30/30) | > 300 (0/30) | 3074 |
| tar_large | 32 | 32 | 16 | 1.00 + | 32 (30/30) | > 300 (0/30) | 1907 |
| wave_large | 20 | 20 | 13 | 1.00 + | 20 (30/30) | 72.5 (30/30) | 88.7 |
| json_large | 32 | 32 | 14 | 1.00 + | 32 (30/30) | > 300 (0/30) | 5558 |
| xml_large | 32 | 32 | 10 | 1.00 + | 32 (30/30) | > 300 (0/30) | - |

- Tablao against tablao-noturns on inferred@c: 8 wins, 0 ties, 0 losses

### Inputs to every observed class

Observed in the subject's longest view (median over seeds, censored as in RQ2) and predicted from the arm's class frequencies.

| subject | k | view | tablao observed | tablao predicted | tablao-noturns observed | tablao-noturns predicted | tablao-nopartition observed | tablao-nopartition predicted | fandango observed | fandango predicted |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | 30 | long | 30 (30/30) | 120 | 103 (30/30) | 120 | > 12 (0/30) | never | > 0 (0/30) | never |
| bmp_large | 64 | long | 347 (30/30) | 429 | 442 (27/30) | 447 | > 0 (0/30) | - | > 0 (0/30) | - |
| tga_large | 56 | long | 454 (23/30) | 608 | 468 (20/30) | 586 | > 520 (0/30) | never | > 0 (0/30) | never |
| cbor_large | 32 | long | 31552 (23/30) | 48602 | > 166560 (13/30) | 233093 | 36412 (30/30) | 33497 | 5621 (30/30) | 2613 |
| tar_large | 39 | long | 970 (18/30) | 946 | > 985 (15/30) | 1219 | > 1608 (3/30) | 4311 | > 5086 (0/30) | never |
| wave_large | 60 | long | 60 (30/30) | 660 | 739 (30/30) | 837 | > 133 (0/30) | never | > 1831 (0/30) | never |
| json_large | 28 | long | 2188 (30/30) | 2401 | 22207 (30/30) | 16857 | 11526 (30/30) | 12274 | 17130 (30/30) | 7907 |
| xml_large | 73 | long | > 11224 (0/30) | never | > 42325 (0/30) | never | > 53091 (0/30) | never | > 108411 (0/30) | never |

### Classes within the same time

Producible classes among each arm's outputs within the subject's budget T (p2).

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 30 | 30 | 0.52 = | 2 | 1.00 + | 0 | 1.00 + |
| bmp_large | 63 | 62 | 0.74 + | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 55 | 54 | 0.59 = | 18 | 1.00 + | 0 | 1.00 + |
| cbor_large | 28 | 27 | 0.72 + | 29 | 0.11 - | 30 | 0.01 - |
| tar_large | 37 | 36 | 0.61 = | 36 | 0.72 + | 27 | 1.00 + |
| wave_large | 60 | 56 | 1.00 + | 10 | 1.00 + | 2.5 | 1.00 + |
| json_large | 26 | 25 | 0.68 + | 27 | 0.27 - | 26 | 0.40 = |
| xml_large | 41 | 28.5 | 1.00 + | 42 | 0.26 - | 34 | 0.98 + |

- Tablao against tablao-noturns on classes@T: 5 wins, 3 ties, 0 losses
- Tablao against tablao-nopartition on classes@T: 5 wins, 0 ties, 3 losses
- Tablao against fandango on classes@T: 6 wins, 1 ties, 1 losses

### Branches within 300 inputs

Parser branches covered by each arm's first 300 inputs.

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 888 | 888 | 0.45 = | 606 | 1.00 + | 0 | 1.00 + |
| bmp_large | 210 | 210 | 0.42 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 162 | 162 | 0.50 = | 115 | 1.00 + | 0 | 1.00 + |
| cbor_large | 143 | 143 | 0.50 = | 143 | 0.50 = | 143 | 0.50 = |
| tar_large | 1205 | 1205 | 0.62 = | 1203 | 0.92 + | 460 | 1.00 + |
| wave_large | 449 | 449 | 0.50 = | 436 | 0.93 + | 240 | 1.00 + |
| json_large | 245 | 245 | 0.60 = | 245 | 0.56 = | 244 | 0.87 + |
| xml_large | 2639 | 2607 | 0.99 + | 2628 | 0.83 + | 2398 | 1.00 + |

- Tablao against tablao-noturns on branches@300: 1 wins, 7 ties, 0 losses
- Tablao against tablao-nopartition on branches@300: 6 wins, 2 ties, 0 losses
- Tablao against fandango on branches@300: 7 wins, 1 ties, 0 losses

### Ablations

Tablao against Tablao without each part on classes@k, over the subjects: wins, ties and losses of Tablao after Holm.

| arm | wins | ties | losses | subjects | not compared |
|---|---:|---:|---:|---:|---|
| tablao-nofold | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-nolocal | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-noart | 0 | 8 | 0 | 8 | - |
| tablao-nocount | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-nopairwise | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-norepeat | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-nopresence | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-nooptional | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-noslots | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-noforms | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-nohomogeneous | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-notokens | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-nocases | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-nomembers | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-nofamilies | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-budget16 | 7 | 1 | 0 | 8 | - |
| tablao-nolift | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-novalueturns | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-budget64 | 4 | 4 | 0 | 8 | - |
| tablao-novalues | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-nocounts | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-norunmemory | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
| tablao-noblockedturns | 0 | 0 | 0 | 0 | png_large, bmp_large, tga_large, cbor_large, tar_large, wave_large, json_large, xml_large |
### Declared classes in the parser's code

Seeds 0 to 29, the first 120 inputs of every main arm. Items: the distinct inputs with a declared class and measured branch sides. 1-NN: an item's class predicted from its nearest items by the Jaccard distance of their branch sides, among the items of other seeds only (the majority of the equidistant nearest, ties at random), as accuracy and balanced accuracy (mean recall over the classes), beside the majority class's share, the same 1-NN on input size, and the largest accuracy over 100 permutations of the classes. Separable: the class pairs of which one reaches a branch side with every input and the other with none, with the largest share under the permutations, and the classes separable so from every other. Groups: declared classes whose inputs' sides cannot be told apart (mean distance between at most the mean within, or 1.1 times it), which RQ3 counts within k.

| subject | items | classes | 1-NN | balanced | majority | size | permuted max | separable pairs | permuted max | separable classes | groups | groups at 1.1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | 7321 | 30 | 0.733 | 0.737 | 0.0396 | 0.0597 | 0.0389 | 435/435 | 0 | 30 | 30 | 22 |
| bmp_large | 7200 | 64 | 0.944 | 0.898 | 0.0364 | 0.254 | 0.0325 | 2010/2016 | 0 | 52 | 59 | 58 |
| tga_large | 11303 | 56 | 0.868 | 0.708 | 0.104 | 0.216 | 0.102 | 1524/1540 | 0 | 24 | 43 | 40 |
| cbor_large | 12085 | 30 | 0.788 | 0.63 | 0.0973 | 0.212 | 0.0781 | 345/435 | 0 | 8 | 30 | 18 |
| tar_large | 14398 | 39 | 0.754 | 0.646 | 0.0994 | 0.164 | 0.0626 | 574/741 | 0 | 0 | 39 | 27 |
| wave_large | 11596 | 60 | 0.722 | 0.345 | 0.0637 | 0.0906 | 0.0637 | 1710/1770 | 0 | 0 | 51 | 22 |
| json_large | 12076 | 28 | 0.752 | 0.661 | 0.0856 | 0.229 | 0.0671 | 285/378 | 0 | 6 | 27 | 19 |
| xml_large | 12871 | 59 | 0.78 | 0.419 | 0.121 | 0.242 | 0.0728 | 1673/1711 | 0.127 | 23 | 56 | 36 |

- 1-NN accuracy over 8 subjects: median 0.767, mean 0.792, from 0.722 (wave_large) to 0.944 (bmp_large); balanced median 0.653; above every permutation in 8 subjects
- Separable class pairs: 8556 of 9026; separable classes 143 of 366; groups 335 (242 at 1.1)
- The classes of each group of more than one:
  - bmp_large: 108/16/bitfields-555/top-down, 108/16/bitfields-565/top-down; 124/16/bitfields-555/bottom-up, 124/16/bitfields-565/bottom-up; 124/16/bitfields-555/top-down, 124/16/bitfields-565/top-down; 40/16/bitfields-555/bottom-up, 40/16/bitfields-565/bottom-up; 40/16/bitfields-555/top-down, 40/16/bitfields-565/top-down
  - tga_large: 1/cm16/bl/id, 1/cm16/bl/noid; 1/cm16/tl/id, 1/cm16/tl/noid; 1/cm24/bl/id, 1/cm24/bl/noid; 1/cm24/tl/id, 1/cm24/tl/noid; 10/32/bl/noid, 10/32a/bl/noid; 10/32/tl/id, 10/32a/tl/id; 2/32/bl/id, 2/32a/bl/id; 2/32/bl/noid, 2/32a/bl/noid; 2/32/tl/id, 2/32a/tl/id; 2/32/tl/noid, 2/32a/tl/noid; 9/cm16/tl/id, 9/cm16/tl/noid; 9/cm24/bl/id, 9/cm24/bl/noid; 9/cm24/tl/id, 9/cm24/tl/noid
  - wave_large: alaw/waveformatex/mono, alaw/waveformatex/multichannel; float32/extensible/mono, float32/extensible/multichannel; float32/waveformatex/multichannel, float32/waveformatex/stereo; float64/extensible/mono, float64/extensible/multichannel; mulaw/extensible/mono, mulaw/extensible/multichannel, mulaw/extensible/stereo; mulaw/waveformatex/multichannel, mulaw/waveformatex/stereo; pcm24/extensible/mono, pcm24/extensible/stereo; pcm8/waveformatex/multichannel, pcm8/waveformatex/stereo
  - json_large: object/3/plain, object/4/plain
  - xml_large: utf8/doctype/depth2/plain, utf8/doctype/depth3/plain; utf8/none/depth2/plain, utf8/none/depth3/plain, utf8/none/depth4/plain

### New code from a new class

Within a run, each input of a declared class the run has not produced yet (first, from input 2 on) beside the nearest earlier and the nearest later input of a class the run has (before, after). Per subject and over all subjects (all) on the arms that leave the class to chance, then per arm; Tablao's turns give every seed the same schedule of new classes, so there position is not controlled (not identified). Comparisons: the inputs of a new class with both neighbours (after input 30). The rates of new code: a branch side at an AFL bucket of its hit count (side buckets: 1, 2, 3, 4-7, 8-15, 16-31, 32-127, 128+), or a branch side (sides), that no earlier input of the run reaches, over all positions and after input 30; the risk ratios of first against before and after with seed bootstrap 95% intervals; the runs where the first input wins more discordant pairs against the earlier one than it loses, with the two-sided sign p (Holm over the subjects in their rows); the Mantel-Haenszel odds ratio of first against seen-class inputs by run and position bin (2-5, 6-10, 11-20, 21-40, 41-80, 81-160, 161-300), and with the largest input so far as a further stratum (size); the same odds ratio when each run's classes are paired with another seed's outcomes (mismatched seeds, median and 95% range of the draws); and of the new side buckets or sides after input 30, the share inputs of a new class reach first against the share their positions predict.

| subject | k | outcome | runs | comparisons (after 30) | first / before / after % | after 30: first / before / after % | RR before | RR after | runs up/down (p) | MH OR | MH OR, size | mismatched seeds | new after 30 via first / expected % |
|---|---:|---|---:|---:|---|---|---|---|---|---|---|---|---|
| png_large | 30 | side buckets | 59 | 717 (307) | 90.4 / 85.5 / 82.4 | 78.8 / 68.4 / 63.5 | 1.06 [1.02, 1.09] | 1.1 [1.05, 1.15] | 19/7 (0.029) | 2.6 [2.03, 3.39] | 2.58 [2.01, 3.38] | 1.19 [0.92, 1.55] | 15.3 / 11.5 |
| png_large | 30 | sides | 59 | 717 (307) | 50.3 / 26.9 / 19.1 | 22.5 / 4.2 / 4.6 | 1.87 [1.56, 2.34] | 2.64 [2.14, 3.41] | 26/1 (1.67e-06) | 7.52 [5.97, 9.83] | 7.86 [6.08, 10.6] | 1.15 [0.882, 1.5] | 25.5 / 14.4 |
| bmp_large | 64 | side buckets | 30 | 1572 (1160) | 43.9 / 28.1 / 25.2 | 31.9 / 22.0 / 20.9 | 1.56 [1.32, 1.86] | 1.74 [1.52, 1.99] | 26/4 (0.000143) | 2.12 [1.83, 2.45] | 2.1 [1.8, 2.44] | 1.09 [0.931, 1.27] | 34.4 / 30.2 |
| bmp_large | 64 | sides | 30 | 1572 (1160) | 11.5 / 3.7 / 1.5 | 2.9 / 0.6 / 0.5 | 3.12 [1.79, 8.85] | 7.54 [4.24, 19.2] | 24/6 (0.00143) | 11.1 [7.28, 20.7] | 11.1 [7.33, 20.6] | 1.2 [0.845, 1.78] | 79.5 / 43.6 |
| tga_large | 56 | side buckets | 65 | 1818 (1175) | 39.8 / 27.3 / 25.1 | 22.2 / 15.0 / 14.0 | 1.45 [1.29, 1.68] | 1.59 [1.4, 1.8] | 52/9 (7.21e-08) | 2.44 [2.16, 2.79] | 2.37 [2.09, 2.72] | 1.11 [0.96, 1.27] | 25.8 / 18.5 |
| tga_large | 56 | sides | 65 | 1818 (1175) | 12.6 / 1.5 / 0.8 | 2.6 / 0.0 / 0.0 | 8.48 [4.39, 29.3] | 15.3 [5.5, 229] | 62/3 (1.49e-14) | 47.9 [25, 160] | 42.2 [22.2, 142] | 1.15 [0.863, 1.54] | 98.9 / 13.7 |
| cbor_large | 32 | side buckets | 90 | 1780 (975) | 66.2 / 33.0 / 31.7 | 50.5 / 15.1 / 16.6 | 2.01 [1.81, 2.24] | 2.08 [1.92, 2.27] | 87/1 (4.6e-24) | 6.2 [5.42, 7.1] | 5.78 [5.05, 6.61] | 1.07 [0.934, 1.22] | 33.3 / 9.4 |
| cbor_large | 32 | sides | 90 | 1780 (975) | 25.1 / 15.7 / 12.2 | 7.3 / 2.7 / 1.5 | 1.6 [1.32, 1.95] | 2.05 [1.74, 2.47] | 62/19 (5.32e-06) | 2.85 [2.31, 3.53] | 2.59 [2.1, 3.23] | 1.12 [0.953, 1.34] | 37.9 / 12.4 |
| tar_large | 39 | side buckets | 90 | 2463 (1391) | 65.3 / 57.8 / 55.2 | 47.1 / 39.2 / 38.4 | 1.13 [1.09, 1.17] | 1.18 [1.13, 1.24] | 59/22 (0.000143) | 1.72 [1.56, 1.92] | 1.71 [1.54, 1.9] | 1.11 [0.994, 1.24] | 16.9 / 13.5 |
| tar_large | 39 | sides | 90 | 2463 (1391) | 31.0 / 19.8 / 17.9 | 15.0 / 9.6 / 7.9 | 1.56 [1.41, 1.73] | 1.73 [1.54, 1.99] | 67/17 (1.75e-07) | 2.52 [2.29, 2.82] | 2.52 [2.27, 2.84] | 1.07 [0.934, 1.24] | 33.0 / 21.2 |
| wave_large | 60 | side buckets | 88 | 1781 (1074) | 50.3 / 23.9 / 20.4 | 33.4 / 14.2 / 13.7 | 2.1 [1.84, 2.37] | 2.47 [2.13, 2.87] | 79/1 (9.38e-22) | 4.3 [3.76, 4.88] | 4.27 [3.74, 4.81] | 1.06 [0.924, 1.22] | 48.0 / 20.8 |
| wave_large | 60 | sides | 88 | 1781 (1074) | 17.4 / 1.5 / 0.4 | 3.3 / 0.2 / 0.2 | 11.9 [7.56, 23.8] | 44.3 [23.1, 154] | 80/0 (1.32e-23) | 50.5 [32, 96.3] | 52.1 [33.7, 99] | 1.12 [0.861, 1.45] | 96.4 / 23.8 |
| json_large | 28 | side buckets | 90 | 1556 (674) | 78.5 / 51.4 / 48.5 | 67.5 / 31.2 / 32.9 | 1.53 [1.43, 1.63] | 1.62 [1.52, 1.73] | 75/10 (9.29e-13) | 5.03 [4.36, 5.76] | 4.72 [4.05, 5.42] | 1.07 [0.926, 1.22] | 29.7 / 9.9 |
| json_large | 28 | sides | 90 | 1556 (674) | 34.0 / 21.4 / 16.8 | 10.7 / 4.0 / 5.9 | 1.59 [1.34, 1.91] | 2.03 [1.72, 2.41] | 63/20 (5.32e-06) | 3.09 [2.58, 3.68] | 2.72 [2.23, 3.28] | 1.06 [0.906, 1.26] | 35.9 / 14.5 |
| xml_large | 73 | side buckets | 90 | 1745 (1088) | 96.6 / 75.8 / 74.1 | 94.6 / 63.5 / 61.0 | 1.27 [1.24, 1.31] | 1.3 [1.27, 1.34] | 83/2 (1.13e-21) | 14.3 [11.6, 18] | 13.2 [10.8, 16.6] | 1.08 [0.932, 1.24] | 23.3 / 8.5 |
| xml_large | 73 | sides | 90 | 1745 (1088) | 70.0 / 41.3 / 38.8 | 55.0 / 21.0 / 21.7 | 1.7 [1.6, 1.82] | 1.8 [1.7, 1.91] | 85/4 (5.79e-20) | 6.15 [5.41, 6.98] | 5.53 [4.84, 6.31] | 1.08 [0.954, 1.22] | 22.3 / 9.1 |
| all | - | side buckets | 602 | 13432 (7844) | 64.4 / 45.5 / 43.0 | 49.2 / 30.4 / 29.7 | 1.42 [1.38, 1.45] | 1.5 [1.46, 1.54] | 480/56 (4.91e-85) | 3.53 [3.36, 3.7] | 3.38 [3.22, 3.55] | 1.09 [1.03, 1.14] | 23.0 / 10.1 |
| all | - | sides | 602 | 13432 (7844) | 30.1 / 15.8 / 13.3 | 14.3 / 5.6 / 5.4 | 1.9 [1.8, 2.02] | 2.27 [2.14, 2.4] | 469/70 (1.63e-73) | 4.56 [4.27, 4.85] | 4.29 [4.01, 4.57] | 1.1 [1.03, 1.17] | 25.9 / 11.4 |
| fandango | - | side buckets | 153 | 2349 (1203) | 72.9 / 42.1 / 40.1 | 59.5 / 27.1 / 26.8 | 1.73 [1.64, 1.83] | 1.82 [1.72, 1.93] | 140/4 (1.59e-36) | 6.96 [6.29, 7.79] | 6.54 [5.9, 7.35] | 1.06 [0.948, 1.19] | 22.7 / 8.1 |
| fandango | - | sides | 153 | 2349 (1203) | 41.5 / 17.8 / 16.3 | 24.8 / 7.7 / 7.5 | 2.33 [2.07, 2.63] | 2.55 [2.26, 2.89] | 129/11 (1.06e-26) | 6.77 [5.91, 7.76] | 6.35 [5.55, 7.32] | 1.06 [0.92, 1.21] | 20.3 / 7.6 |
| tablao-nopartition | - | side buckets | 209 | 3507 (1815) | 71.2 / 56.9 / 54.3 | 58.1 / 42.5 / 42.8 | 1.25 [1.21, 1.29] | 1.31 [1.27, 1.36] | 137/26 (2.08e-19) | 2.81 [2.58, 3.06] | 2.67 [2.44, 2.92] | 1.09 [0.992, 1.2] | 20.9 / 11.4 |
| tablao-nopartition | - | sides | 209 | 3507 (1815) | 36.8 / 24.5 / 20.3 | 20.1 / 11.2 / 10.5 | 1.5 [1.4, 1.62] | 1.81 [1.67, 2] | 136/31 (6.88e-17) | 3.14 [2.85, 3.44] | 2.94 [2.66, 3.24] | 1.11 [0.998, 1.24] | 24.4 / 13.9 |
| tablao-noturns | - | side buckets | 240 | 7576 (4826) | 58.6 / 41.2 / 38.7 | 43.4 / 26.7 / 25.5 | 1.42 [1.37, 1.48] | 1.52 [1.46, 1.58] | 203/26 (3.42e-35) | 3.16 [2.96, 3.36] | 3.07 [2.87, 3.28] | 1.09 [1.02, 1.17] | 24.7 / 10.1 |
| tablao-noturns | - | sides | 240 | 7576 (4826) | 23.4 / 11.2 / 9.1 | 9.4 / 2.9 / 2.9 | 2.1 [1.91, 2.31] | 2.58 [2.33, 2.87] | 204/28 (3.45e-34) | 5.16 [4.66, 5.7] | 4.89 [4.4, 5.44] | 1.1 [1, 1.22] | 32.1 / 13.1 |
| tablao (not identified) | - | side buckets | 240 | 4532 (3088) | 53.4 / 55.8 / 53.9 | 40.2 / 36.5 / 35.6 | 0.957 [0.929, 0.985] | 0.989 [0.962, 1.02] | 64/105 (0.002) | 1.34 [1.25, 1.43] | 1.33 [1.24, 1.43] | 1.2 [1.13, 1.28] | 12.1 / 11.3 |
| tablao (not identified) | - | sides | 240 | 4532 (3088) | 18.7 / 20.9 / 18.5 | 5.9 / 6.0 / 5.3 | 0.894 [0.836, 0.962] | 1.01 [0.925, 1.1] | 43/67 (0.0279) | 1.64 [1.49, 1.79] | 1.63 [1.48, 1.79] | 1.57 [1.46, 1.69] | 12.3 / 11.8 |

- Side buckets, averaged over 8 subjects: inputs of a new class reach 28.4% of the new outcomes after input 30 first, against 15.3% expected from their positions; above it in 8 subjects
- Sides, averaged over 8 subjects: inputs of a new class reach 53.7% of the new outcomes after input 30 first, against 19.1% expected from their positions; above it in 8 subjects

### Coverage gap by input count

Tablao's median share of the subject's union (the code any input of any run reaches) minus the baseline's, in percentage points, after n inputs and on average over a range of n; at equal inputs, and at equal bytes (each run takes its inputs in order while they fit in the baseline's median bytes within n). Side buckets first, then sides. Size: each arm's mean input bytes within k (Tablao / baseline). Below each table, per baseline: the subjects ahead, behind and tied (within 0.05 points), and the sign test over every subject and seed. A seed in which an arm delivered nothing is left out of its medians and of the sign test (the records' tables score it zero).

- Runs without stored inputs, left out: png_large fandango (30); png_large tablao-nopartition (1); bmp_large tablao-nopartition (30); bmp_large fandango (30); tga_large fandango (25); wave_large fandango (2)

Side buckets, equal inputs:

| subject | k | union | baseline | at 1 | at 5 | at 10 | at 30 | at k | at 120 | at 300 | mean 1-10 | mean 1-k | mean 1-300 | size |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | 30 | 2328 | tablao-noturns | +0.1 | -3.5 | -0.2 | +0.6 | +0.6 | -0.2 | -0.8 | -1.1 | -0.4 | -0.5 | 460 / 488 |
| png_large | 30 | 2328 | tablao-nopartition | +0.6 | +6.4 | +20.5 | +37.3 | +37.3 | +52.0 | +57.9 | +9.6 | +23.8 | +49.8 | 460 / 229 |
| bmp_large | 64 | 513 | tablao-noturns | -2.1 | -7.7 | -2.7 | +1.5 | +2.3 | +0.6 | +0.8 | -6.4 | -0.0 | +0.5 | 418 / 419 |
| tga_large | 56 | 342 | tablao-noturns | +3.5 | -1.9 | +1.3 | +1.9 | +0.6 | +1.0 | +0.0 | +1.7 | +1.5 | +0.8 | 318 / 322 |
| tga_large | 56 | 342 | tablao-nopartition | +5.4 | +12.6 | +20.8 | +30.1 | +33.6 | +36.7 | +41.4 | +14.7 | +27.0 | +36.4 | 318 / 33.5 |
| tga_large | 56 | 342 | fandango | +8.2 | +25.6 | +38.6 | +53.9 | +60.8 | +68.3 | +73.5 | +27.2 | +49.2 | +66.2 | 318 / 24.9 |
| cbor_large | 32 | 776 | tablao-noturns | -2.5 | +15.8 | +22.7 | +31.6 | +29.4 | +21.4 | +15.1 | +12.1 | +22.6 | +20.4 | 29.1 / 11 |
| cbor_large | 32 | 776 | tablao-nopartition | -1.9 | +14.6 | +18.6 | +13.0 | +9.8 | +0.8 | -0.6 | +10.0 | +12.4 | +2.4 | 29.1 / 21.8 |
| cbor_large | 32 | 776 | fandango | -2.5 | +12.1 | +19.9 | +19.3 | +19.1 | +11.1 | +10.1 | +9.7 | +15.2 | +11.8 | 29.1 / 16.6 |
| tar_large | 39 | 4866 | tablao-noturns | -0.7 | -1.1 | -2.2 | +7.7 | +4.5 | +4.4 | +3.8 | -2.5 | +2.3 | +3.9 | 4056 / 3842 |
| tar_large | 39 | 4866 | tablao-nopartition | -0.6 | +0.7 | +2.4 | +9.1 | +6.8 | +7.6 | +8.0 | +0.3 | +4.2 | +7.2 | 4056 / 3534 |
| tar_large | 39 | 4866 | fandango | -0.0 | +13.1 | +19.7 | +45.0 | +46.7 | +61.1 | +68.1 | +11.9 | +31.3 | +58.3 | 4056 / 1970 |
| wave_large | 60 | 709 | tablao-noturns | -0.8 | -2.4 | +0.9 | +1.7 | +1.3 | -0.5 | -0.7 | -1.7 | +1.6 | +0.5 | 204 / 278 |
| wave_large | 60 | 709 | tablao-nopartition | +0.4 | +6.1 | +10.9 | +10.6 | +12.4 | +14.5 | +18.2 | +5.5 | +10.7 | +15.3 | 204 / 103 |
| wave_large | 60 | 709 | fandango | -0.4 | +20.7 | +29.9 | +41.8 | +44.9 | +46.9 | +50.4 | +18.5 | +38.0 | +46.6 | 204 / 131 |
| json_large | 28 | 1247 | tablao-noturns | -2.0 | +19.8 | +22.0 | +22.7 | +24.6 | +13.4 | +9.6 | +13.8 | +20.8 | +13.8 | 68.2 / 25.1 |
| json_large | 28 | 1247 | tablao-nopartition | -1.0 | +14.4 | +19.2 | +11.7 | +13.1 | +8.5 | +6.9 | +10.1 | +14.0 | +8.7 | 68.2 / 36 |
| json_large | 28 | 1247 | fandango | -1.9 | +17.2 | +21.6 | +23.6 | +25.1 | +16.5 | +17.8 | +12.1 | +20.3 | +17.9 | 68.2 / 22.5 |
| xml_large | 73 | 12546 | tablao-noturns | +3.1 | -0.0 | +7.4 | +17.1 | +12.5 | +12.0 | +8.9 | +1.9 | +12.8 | +11.6 | 347 / 158 |
| xml_large | 73 | 12546 | tablao-nopartition | +3.4 | -0.1 | +4.0 | +8.7 | +5.1 | +5.1 | +4.4 | +0.8 | +6.4 | +5.5 | 347 / 237 |
| xml_large | 73 | 12546 | fandango | +4.0 | +5.0 | +14.7 | +26.6 | +23.4 | +25.4 | +25.3 | +6.2 | +22.2 | +24.6 | 347 / 115 |
| ahead / behind / tied | | | tablao-noturns | 3/5/0 | 2/5/1 | 5/3/0 | 8/0/0 | 8/0/0 | 6/2/0 | 5/2/1 | 4/4/0 | 6/1/1 | 7/1/0 | |
| ahead / behind / tied | | | tablao-nopartition | 4/3/0 | 6/1/0 | 7/0/0 | 7/0/0 | 7/0/0 | 7/0/0 | 6/1/0 | 7/0/0 | 7/0/0 | 7/0/0 | |
| ahead / behind / tied | | | fandango | 2/3/1 | 6/0/0 | 6/0/0 | 6/0/0 | 6/0/0 | 6/0/0 | 6/0/0 | 6/0/0 | 6/0/0 | 6/0/0 | |

- Over every subject and seed, Tablao against tablao-noturns: after 30 inputs 192 more, 47 fewer, 1 equal (sign test p = 5.51e-22); after k inputs 189 more, 47 fewer, 4 equal (sign test p = 2.29e-21); on average over 1 to k 181 more, 59 fewer, 0 equal (sign test p = 1.34e-15)
- Over every subject and seed, Tablao against tablao-nopartition: after 30 inputs 205 more, 4 fewer, 0 equal (sign test p = 1.91e-55); after k inputs 202 more, 7 fewer, 0 equal (sign test p = 7.86e-51); on average over 1 to k 203 more, 6 fewer, 0 equal (sign test p = 2.7e-52)
- Over every subject and seed, Tablao against fandango: after 30 inputs 153 more, 0 fewer, 0 equal (sign test p = 1.75e-46); after k inputs 153 more, 0 fewer, 0 equal (sign test p = 1.75e-46); on average over 1 to k 153 more, 0 fewer, 0 equal (sign test p = 1.75e-46)

Side buckets, equal bytes:

| subject | k | union | baseline | at 1 | at 5 | at 10 | at 30 | at k | at 120 | at 300 | mean 1-10 | mean 1-k | mean 1-300 | size |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | 30 | 2328 | tablao-noturns | +12.2 | -1.1 | +3.2 | +0.6 | +0.6 | -0.4 | -0.5 | +2.4 | +1.1 | -0.4 | 460 / 488 |
| png_large | 30 | 2328 | tablao-nopartition | -6.9 | -2.9 | -2.9 | -2.9 | -2.9 | -2.9 | -2.9 | -3.9 | -3.2 | -2.9 | 460 / 229 |
| bmp_large | 64 | 513 | tablao-noturns | +7.4 | -3.0 | -2.2 | -0.3 | +2.4 | +0.8 | +0.8 | -2.4 | +1.0 | +1.0 | 418 / 419 |
| tga_large | 56 | 342 | tablao-noturns | -11.8 | -4.7 | +1.8 | +2.3 | +0.4 | +0.6 | +0.1 | -0.5 | +1.0 | +0.6 | 318 / 322 |
| tga_large | 56 | 342 | tablao-nopartition | -22.7 | -33.8 | -39.8 | -6.3 | -4.4 | +8.5 | +22.2 | -33.5 | -17.1 | +7.8 | 318 / 33.5 |
| tga_large | 56 | 342 | fandango | -21.9 | -22.2 | -22.2 | +6.7 | +17.7 | +31.6 | +42.4 | -22.2 | -3.8 | +28.2 | 318 / 24.9 |
| cbor_large | 32 | 776 | tablao-noturns | +0.1 | +2.6 | +2.1 | +9.0 | +9.9 | +12.8 | +11.6 | +0.2 | +4.6 | +12.0 | 29.1 / 11 |
| cbor_large | 32 | 776 | tablao-nopartition | -0.2 | +0.3 | +6.1 | +6.1 | +5.4 | +0.6 | -0.8 | +1.3 | +4.2 | +0.8 | 29.1 / 21.8 |
| cbor_large | 32 | 776 | fandango | -0.3 | +1.7 | +3.8 | +7.3 | +6.4 | +10.5 | +9.9 | +0.4 | +3.9 | +8.6 | 29.1 / 16.6 |
| tar_large | 39 | 4866 | tablao-noturns | +3.7 | -1.2 | -0.3 | +5.9 | +5.3 | +3.1 | +3.5 | -1.7 | +2.0 | +3.3 | 4056 / 3842 |
| tar_large | 39 | 4866 | tablao-nopartition | +0.3 | -3.5 | +1.2 | +4.9 | +6.2 | +6.0 | +6.9 | -1.6 | +1.9 | +5.8 | 4056 / 3534 |
| tar_large | 39 | 4866 | fandango | -6.9 | +0.1 | +10.0 | +27.3 | +32.3 | +52.0 | +61.1 | +1.0 | +17.4 | +49.0 | 4056 / 1970 |
| wave_large | 60 | 709 | tablao-noturns | +2.1 | +10.3 | +11.6 | +3.8 | +2.5 | -0.5 | -0.6 | +8.6 | +5.3 | +1.4 | 204 / 278 |
| wave_large | 60 | 709 | tablao-nopartition | -13.5 | -3.5 | +4.4 | +9.4 | +7.1 | +7.1 | +7.1 | -3.1 | +5.3 | +6.7 | 204 / 103 |
| wave_large | 60 | 709 | fandango | -0.6 | +11.4 | +27.4 | +39.4 | +42.5 | +46.0 | +47.7 | +14.4 | +35.0 | +44.0 | 204 / 131 |
| json_large | 28 | 1247 | tablao-noturns | +3.2 | -7.9 | -8.5 | +0.1 | +1.0 | +7.0 | +5.9 | -7.7 | -5.6 | +5.4 | 68.2 / 25.1 |
| json_large | 28 | 1247 | tablao-nopartition | -3.6 | -12.6 | -12.6 | +1.0 | -0.9 | +4.9 | +5.4 | -9.6 | -5.7 | +4.1 | 68.2 / 36 |
| json_large | 28 | 1247 | fandango | -1.8 | -9.9 | -9.3 | -0.3 | +1.0 | +11.7 | +17.2 | -9.6 | -7.3 | +10.5 | 68.2 / 22.5 |
| xml_large | 73 | 12546 | tablao-noturns | -2.2 | +2.0 | -2.0 | +1.4 | +2.4 | +3.8 | +3.5 | -0.1 | +1.0 | +3.2 | 347 / 158 |
| xml_large | 73 | 12546 | tablao-nopartition | -2.3 | +1.9 | -3.2 | -1.5 | +1.4 | +1.1 | +2.0 | -0.9 | -0.6 | +1.1 | 347 / 237 |
| xml_large | 73 | 12546 | fandango | -2.3 | -0.9 | -1.6 | +3.4 | +7.8 | +14.5 | +19.0 | -1.5 | +3.3 | +12.7 | 347 / 115 |
| ahead / behind / tied | | | tablao-noturns | 6/2/0 | 3/5/0 | 4/4/0 | 7/1/0 | 8/0/0 | 6/2/0 | 6/2/0 | 3/5/0 | 7/1/0 | 7/1/0 | |
| ahead / behind / tied | | | tablao-nopartition | 1/6/0 | 2/5/0 | 3/4/0 | 4/3/0 | 4/3/0 | 6/1/0 | 5/2/0 | 1/6/0 | 3/4/0 | 6/1/0 | |
| ahead / behind / tied | | | fandango | 0/6/0 | 3/3/0 | 3/3/0 | 5/1/0 | 6/0/0 | 6/0/0 | 6/0/0 | 3/3/0 | 4/2/0 | 6/0/0 | |

- Over every subject and seed, Tablao against tablao-noturns: after 30 inputs 172 more, 65 fewer, 3 equal (sign test p = 2.44e-12); after k inputs 173 more, 65 fewer, 2 equal (sign test p = 1.67e-12); on average over 1 to k 163 more, 77 fewer, 0 equal (sign test p = 2.94e-08)
- Over every subject and seed, Tablao against tablao-nopartition: after 30 inputs 111 more, 97 fewer, 1 equal (sign test p = 0.367); after k inputs 134 more, 75 fewer, 0 equal (sign test p = 5.42e-05); on average over 1 to k 98 more, 111 fewer, 0 equal (sign test p = 0.407)
- Over every subject and seed, Tablao against fandango: after 30 inputs 122 more, 30 fewer, 1 equal (sign test p = 2.31e-14); after k inputs 132 more, 20 fewer, 1 equal (sign test p = 1.98e-21); on average over 1 to k 118 more, 35 fewer, 0 equal (sign test p = 1.02e-11)

Sides, equal inputs:

| subject | k | union | baseline | at 1 | at 5 | at 10 | at 30 | at k | at 120 | at 300 | mean 1-10 | mean 1-k | mean 1-300 | size |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | 30 | 888 | tablao-noturns | +0.2 | -0.6 | -0.9 | +0.2 | +0.2 | -5.7 | +0.0 | -0.7 | -0.8 | -1.6 | 460 / 488 |
| png_large | 30 | 888 | tablao-nopartition | +1.5 | +9.9 | +16.8 | +25.3 | +25.3 | +25.6 | +31.5 | +10.2 | +18.2 | +28.0 | 460 / 229 |
| bmp_large | 64 | 213 | tablao-noturns | -5.2 | -20.9 | -8.5 | +0.5 | +0.0 | +0.0 | +0.0 | -18.2 | -3.9 | -0.8 | 418 / 419 |
| tga_large | 56 | 162 | tablao-noturns | +7.4 | -3.7 | +2.5 | +0.0 | +0.0 | +0.0 | +0.0 | +1.7 | +0.6 | +0.1 | 318 / 322 |
| tga_large | 56 | 162 | tablao-nopartition | +11.4 | +20.7 | +28.4 | +29.0 | +29.0 | +29.0 | +29.0 | +22.5 | +28.2 | +28.9 | 318 / 33.5 |
| tga_large | 56 | 162 | fandango | +17.3 | +39.5 | +51.2 | +52.5 | +52.5 | +52.5 | +52.5 | +40.4 | +50.4 | +52.1 | 318 / 24.9 |
| cbor_large | 32 | 143 | tablao-noturns | -13.6 | +20.3 | +11.9 | +3.5 | +3.1 | +0.0 | +0.0 | +11.6 | +7.6 | +1.1 | 29.1 / 11 |
| cbor_large | 32 | 143 | tablao-nopartition | -10.1 | +15.7 | +5.9 | +1.7 | +1.4 | +0.0 | +0.0 | +9.1 | +4.4 | +0.6 | 29.1 / 21.8 |
| cbor_large | 32 | 143 | fandango | -13.6 | +14.3 | +9.1 | +2.4 | +2.1 | +0.0 | +0.0 | +8.8 | +5.7 | +0.8 | 29.1 / 16.6 |
| tar_large | 39 | 1205 | tablao-noturns | -3.0 | -2.4 | -1.8 | +4.4 | +2.2 | +0.1 | +0.0 | -6.1 | +0.2 | +0.2 | 4056 / 3842 |
| tar_large | 39 | 1205 | tablao-nopartition | -2.3 | +1.9 | +3.8 | +3.7 | +2.5 | +0.5 | +0.2 | -1.8 | +1.9 | +0.7 | 4056 / 3534 |
| tar_large | 39 | 1205 | fandango | -0.1 | +32.0 | +41.1 | +60.0 | +60.2 | +61.7 | +61.8 | +25.2 | +48.0 | +59.9 | 4056 / 1970 |
| wave_large | 60 | 449 | tablao-noturns | -1.3 | -5.0 | +3.2 | +0.0 | +0.0 | +0.0 | +0.0 | -2.9 | +0.6 | +0.1 | 204 / 278 |
| wave_large | 60 | 449 | tablao-nopartition | +0.7 | +5.6 | +10.9 | +5.2 | +2.9 | +2.9 | +2.9 | +5.0 | +6.3 | +3.6 | 204 / 103 |
| wave_large | 60 | 449 | fandango | -0.7 | +23.3 | +35.2 | +46.9 | +46.9 | +46.9 | +45.2 | +20.6 | +42.2 | +45.8 | 204 / 131 |
| json_large | 28 | 247 | tablao-noturns | -10.1 | +18.4 | +6.5 | +1.8 | +2.0 | +0.4 | +0.0 | +10.9 | +5.9 | +0.7 | 68.2 / 25.1 |
| json_large | 28 | 247 | tablao-nopartition | -4.9 | +7.9 | +4.7 | +0.8 | +1.2 | +0.4 | +0.0 | +3.8 | +3.0 | +0.4 | 68.2 / 36 |
| json_large | 28 | 247 | fandango | -9.7 | +13.6 | +5.7 | +2.0 | +2.4 | +0.4 | +0.4 | +5.2 | +4.1 | +0.8 | 68.2 / 22.5 |
| xml_large | 73 | 2842 | tablao-noturns | +13.6 | -4.6 | +1.6 | +6.1 | +2.6 | +2.3 | +0.9 | -2.4 | +3.4 | +2.2 | 347 / 158 |
| xml_large | 73 | 2842 | tablao-nopartition | +15.1 | -1.9 | +0.3 | +3.0 | +0.2 | -0.2 | +0.3 | -1.3 | +1.6 | +0.6 | 347 / 237 |
| xml_large | 73 | 2842 | fandango | +17.8 | +6.4 | +15.1 | +17.0 | +10.9 | +10.6 | +8.4 | +8.1 | +14.1 | +10.7 | 347 / 115 |
| ahead / behind / tied | | | tablao-noturns | 3/5/0 | 2/6/0 | 5/3/0 | 6/0/2 | 5/0/3 | 3/1/4 | 1/0/7 | 3/5/0 | 6/2/0 | 6/2/0 | |
| ahead / behind / tied | | | tablao-nopartition | 4/3/0 | 6/1/0 | 7/0/0 | 7/0/0 | 7/0/0 | 5/1/1 | 5/0/2 | 5/2/0 | 7/0/0 | 7/0/0 | |
| ahead / behind / tied | | | fandango | 2/4/0 | 6/0/0 | 6/0/0 | 6/0/0 | 6/0/0 | 5/0/1 | 5/0/1 | 6/0/0 | 6/0/0 | 6/0/0 | |

- Over every subject and seed, Tablao against tablao-noturns: after 30 inputs 157 more, 33 fewer, 50 equal (sign test p = 1.53e-20); after k inputs 119 more, 33 fewer, 88 equal (sign test p = 1.3e-12); on average over 1 to k 163 more, 77 fewer, 0 equal (sign test p = 2.94e-08)
- Over every subject and seed, Tablao against tablao-nopartition: after 30 inputs 183 more, 15 fewer, 11 equal (sign test p = 6.78e-38); after k inputs 168 more, 27 fewer, 14 equal (sign test p = 4.46e-26); on average over 1 to k 179 more, 30 fewer, 0 equal (sign test p = 4.96e-27)
- Over every subject and seed, Tablao against fandango: after 30 inputs 145 more, 5 fewer, 3 equal (sign test p = 8.58e-37); after k inputs 144 more, 5 fewer, 4 equal (sign test p = 1.66e-36); on average over 1 to k 147 more, 6 fewer, 0 equal (sign test p = 2.94e-36)

Sides, equal bytes:

| subject | k | union | baseline | at 1 | at 5 | at 10 | at 30 | at k | at 120 | at 300 | mean 1-10 | mean 1-k | mean 1-300 | size |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | 30 | 888 | tablao-noturns | +32.0 | +1.2 | +1.7 | +0.4 | +0.4 | -5.7 | +0.0 | +3.9 | +1.1 | -1.3 | 460 / 488 |
| png_large | 30 | 888 | tablao-nopartition | -18.1 | -2.8 | -2.8 | -2.8 | -2.8 | -2.8 | -2.8 | -4.8 | -3.4 | -2.8 | 460 / 229 |
| bmp_large | 64 | 213 | tablao-noturns | +17.8 | -16.4 | -8.7 | +0.5 | +0.0 | +0.0 | +0.0 | -12.3 | -3.0 | -0.6 | 418 / 419 |
| tga_large | 56 | 162 | tablao-noturns | -25.0 | -6.5 | +1.9 | +0.3 | +0.0 | +0.0 | +0.0 | -1.5 | +0.0 | +0.0 | 318 / 322 |
| tga_large | 56 | 162 | tablao-nopartition | -47.8 | -65.1 | -69.4 | +9.3 | +14.2 | +28.4 | +29.0 | -63.4 | -15.0 | +20.0 | 318 / 33.5 |
| tga_large | 56 | 162 | fandango | -46.3 | -46.9 | -46.9 | +16.0 | +32.7 | +46.9 | +51.9 | -46.9 | -8.9 | +37.4 | 318 / 24.9 |
| cbor_large | 32 | 143 | tablao-noturns | +0.7 | +1.7 | +0.3 | +0.0 | -1.0 | -0.7 | +0.0 | -3.7 | -1.1 | -0.2 | 29.1 / 11 |
| cbor_large | 32 | 143 | tablao-nopartition | -1.0 | +0.0 | +0.7 | +1.4 | +0.7 | +0.0 | +0.0 | -1.7 | +0.0 | +0.1 | 29.1 / 21.8 |
| cbor_large | 32 | 143 | fandango | -1.4 | +5.6 | +4.2 | +1.7 | +0.7 | +0.0 | +0.0 | +0.0 | +1.3 | +0.2 | 29.1 / 16.6 |
| tar_large | 39 | 1205 | tablao-noturns | +15.0 | -5.1 | -2.2 | +3.7 | +2.7 | +0.1 | +0.0 | -5.2 | +0.2 | +0.2 | 4056 / 3842 |
| tar_large | 39 | 1205 | tablao-nopartition | +1.4 | -13.0 | +1.5 | +2.6 | +2.4 | +0.5 | +0.2 | -4.4 | +0.3 | +0.4 | 4056 / 3534 |
| tar_large | 39 | 1205 | fandango | -27.9 | -3.5 | +24.8 | +49.3 | +53.1 | +61.1 | +61.7 | -0.6 | +32.9 | +57.3 | 4056 / 1970 |
| wave_large | 60 | 449 | tablao-noturns | +3.3 | +13.3 | +17.4 | +0.0 | +0.0 | +0.0 | +0.0 | +10.3 | +3.4 | +0.7 | 204 / 278 |
| wave_large | 60 | 449 | tablao-nopartition | -21.3 | -4.8 | +4.9 | +10.1 | +3.1 | +3.1 | +3.1 | -4.8 | +3.1 | +3.1 | 204 / 103 |
| wave_large | 60 | 449 | fandango | -1.0 | +11.7 | +32.3 | +46.9 | +46.9 | +46.8 | +46.4 | +16.5 | +40.8 | +45.4 | 204 / 131 |
| json_large | 28 | 247 | tablao-noturns | +16.4 | -22.1 | -4.0 | +0.0 | -0.6 | +0.0 | +0.0 | -17.7 | -8.0 | -1.0 | 68.2 / 25.1 |
| json_large | 28 | 247 | tablao-nopartition | -18.2 | -41.7 | -9.5 | +0.4 | +0.4 | +0.0 | +0.0 | -23.0 | -8.5 | -0.8 | 68.2 / 36 |
| json_large | 28 | 247 | fandango | -9.1 | -35.4 | -12.1 | -0.8 | -0.8 | +0.0 | +0.4 | -28.1 | -12.5 | -1.0 | 68.2 / 22.5 |
| xml_large | 73 | 2842 | tablao-noturns | -9.6 | +0.8 | -12.9 | -0.2 | -0.6 | -0.9 | -0.8 | -4.2 | -2.9 | -1.2 | 347 / 158 |
| xml_large | 73 | 2842 | tablao-nopartition | -10.2 | +0.3 | -13.9 | -1.8 | -1.1 | -1.4 | -0.4 | -3.4 | -2.1 | -1.2 | 347 / 237 |
| xml_large | 73 | 2842 | fandango | -10.2 | +1.4 | -4.3 | +6.2 | +5.6 | +7.5 | +6.5 | -2.8 | +2.1 | +5.4 | 347 / 115 |
| ahead / behind / tied | | | tablao-noturns | 6/2/0 | 4/4/0 | 4/4/0 | 4/1/3 | 2/3/3 | 1/3/4 | 0/1/7 | 2/6/0 | 3/4/1 | 2/5/1 | |
| ahead / behind / tied | | | tablao-nopartition | 1/6/0 | 1/5/1 | 3/4/0 | 5/2/0 | 5/2/0 | 3/2/2 | 3/2/2 | 0/7/0 | 2/4/1 | 4/3/0 | |
| ahead / behind / tied | | | fandango | 0/6/0 | 3/3/0 | 3/3/0 | 5/1/0 | 5/1/0 | 4/0/2 | 5/0/1 | 1/4/1 | 4/2/0 | 5/1/0 | |

- Over every subject and seed, Tablao against tablao-noturns: after 30 inputs 111 more, 81 fewer, 48 equal (sign test p = 0.0361); after k inputs 76 more, 77 fewer, 87 equal (sign test p = 1); on average over 1 to k 109 more, 130 fewer, 1 equal (sign test p = 0.196)
- Over every subject and seed, Tablao against tablao-nopartition: after 30 inputs 130 more, 70 fewer, 9 equal (sign test p = 2.65e-05); after k inputs 134 more, 61 fewer, 14 equal (sign test p = 1.83e-07); on average over 1 to k 73 more, 136 fewer, 0 equal (sign test p = 1.56e-05)
- Over every subject and seed, Tablao against fandango: after 30 inputs 110 more, 35 fewer, 8 equal (sign test p = 3.19e-10); after k inputs 117 more, 28 fewer, 8 equal (sign test p = 3.89e-14); on average over 1 to k 102 more, 51 fewer, 0 equal (sign test p = 4.55e-05)

### Missed code and missed classes

Per run of each arm with stored inputs, after its first k inputs: the branch sides of the subject's union it lacks (median per run), the declared classes it has not produced (median), the share of the lacked sides (total over the runs) that only those classes reach among all inputs of the subject, against random sets of as many classes (mean of 200 draws), and the median share of the lacked sides that one input of each missing class recovers against as many inputs of produced classes, both drawn from the same arm's other seeds without inputs the run already has, with the runs where missing classes recover more and less. The chance arms are the test.

| subject | k | arm | lacked | missing classes | via missing classes | random classes | recovered by missing | by seen | runs more/less (p) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| png_large | 30 | tablao-nopartition | 280 | 27 | 41.8 | 30.7 | 51.6 | 18.9 | 29/0 (3.73e-09) |
| png_large | 30 | tablao-noturns | 57.5 | 10.5 | 9.1 | 1.5 | 25.5 | 15.3 | 26/4 (5.95e-05) |
| png_large | 30 | tablao | 55.5 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0/0 (1) |
| bmp_large | 64 | tablao-noturns | 3 | 24 | 6.7 | 1.5 | 1.2 | 1.5 | 9/13 (0.523) |
| bmp_large | 64 | tablao | 3 | 18 | 0.0 | 0.6 | 0.5 | 0.5 | 16/11 (0.442) |
| tga_large | 56 | fandango | 85 | 54 | 100.0 | 43.0 | 34.1 | 0.0 | 5/0 (0.0625) |
| tga_large | 56 | tablao-nopartition | 47 | 43 | 99.9 | 4.6 | 25.5 | 0.0 | 30/0 (1.86e-09) |
| tga_large | 56 | tablao-noturns | 0 | 24 | 80.0 | 3.3 | 100.0 | 0.0 | 4/0 (0.125) |
| tga_large | 56 | tablao | 0 | 19 | - | - | - | - | 0/0 (1) |
| cbor_large | 32 | fandango | 4 | 17 | 0.0 | 0.0 | 79.3 | 51.4 | 27/2 (1.62e-06) |
| cbor_large | 32 | tablao-nopartition | 3 | 13 | 0.0 | 0.0 | 66.0 | 39.5 | 27/2 (1.62e-06) |
| cbor_large | 32 | tablao-noturns | 5.5 | 19 | 8.1 | 0.5 | 82.0 | 40.4 | 28/1 (1.12e-07) |
| cbor_large | 32 | tablao | 1 | 12 | 0.0 | 0.0 | 59.8 | 31.2 | 21/1 (1.1e-05) |
| tar_large | 39 | fandango | 746 | 20 | 99.4 | 0.0 | 0.1 | 0.0 | 17/5 (0.0169) |
| tar_large | 39 | tablao-nopartition | 52 | 18 | 0.0 | 0.0 | 62.0 | 36.9 | 29/1 (5.77e-08) |
| tar_large | 39 | tablao-noturns | 47.5 | 19 | 0.1 | 0.0 | 74.8 | 49.8 | 29/1 (5.77e-08) |
| tar_large | 39 | tablao | 21.5 | 16 | 0.0 | 0.0 | 59.5 | 45.6 | 27/3 (8.43e-06) |
| wave_large | 60 | fandango | 210 | 58 | 99.3 | 72.8 | 99.1 | 0.0 | 28/0 (7.45e-09) |
| wave_large | 60 | tablao-nopartition | 13 | 45 | 96.3 | 18.7 | 100.0 | 1.7 | 25/1 (8.05e-07) |
| wave_large | 60 | tablao-noturns | 0 | 29 | - | - | - | - | 0/0 (1) |
| wave_large | 60 | tablao | 0 | 0 | - | - | - | - | 0/0 (1) |
| json_large | 28 | fandango | 10 | 13 | 0.6 | 0.2 | 42.1 | 29.9 | 23/7 (0.00522) |
| json_large | 28 | tablao-nopartition | 7 | 11 | 0.0 | 0.0 | 21.8 | 23.6 | 16/14 (0.856) |
| json_large | 28 | tablao-noturns | 9 | 14 | 0.7 | 0.2 | 44.3 | 32.3 | 24/5 (0.000546) |
| json_large | 28 | tablao | 4 | 9 | 0.0 | 0.0 | 1.1 | 9.5 | 4/24 (0.00018) |
| xml_large | 73 | fandango | 474 | 49 | 6.0 | 6.4 | 33.2 | 22.0 | 30/0 (1.86e-09) |
| xml_large | 73 | tablao-nopartition | 170 | 41 | 2.9 | 8.3 | 36.7 | 22.6 | 29/1 (5.77e-08) |
| xml_large | 73 | tablao-noturns | 238 | 47 | 9.9 | 8.8 | 61.3 | 32.2 | 30/0 (1.86e-09) |
| xml_large | 73 | tablao | 164 | 33 | 1.3 | 8.5 | 17.5 | 18.7 | 12/18 (0.362) |
| all | - | fandango | 199 | 20 | 67.0 | 11.9 | 40.7 | 18.1 | 130/14 (9.87e-25) |
| all | - | tablao-nopartition | 47 | 27 | 32.3 | 17.9 | 48.8 | 24.1 | 185/19 (2.29e-35) |
| all | - | tablao-noturns | 7 | 21 | 8.0 | 6.0 | 57.9 | 31.1 | 150/24 (1.8e-23) |
| all | - | tablao | 3 | 14 | 0.9 | 5.9 | 10.2 | 14.8 | 80/57 (0.0598) |

- fandango: missing classes recover more than seen ones in 6 subjects, less in 0, as much in 0 (sign test p = 0.0312)
- tablao-nopartition: missing classes recover more than seen ones in 6 subjects, less in 1, as much in 0 (sign test p = 0.125)
- tablao-noturns: missing classes recover more than seen ones in 6 subjects, less in 1, as much in 0 (sign test p = 0.125)
- tablao: missing classes recover more than seen ones in 2 subjects, less in 2, as much in 2 (sign test p = 1)

### Code coverage

Parser branches (and lines) covered by each arm's first k, 30, 120 and 300 inputs, k the subject's declared classes (medians over seeds).

branches@k:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 832 | 830 | 0.61 = | 606 | 1.00 + | 0 | 1.00 + |
| bmp_large | 210 | 210 | 0.50 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 162 | 162 | 0.57 = | 115 | 1.00 + | 0 | 1.00 + |
| cbor_large | 142 | 138 | 0.90 + | 140 | 0.80 + | 139 | 0.90 + |
| tar_large | 1184 | 1158 | 0.77 + | 1154 | 0.83 + | 458 | 1.00 + |
| wave_large | 449 | 449 | 0.50 = | 436 | 0.93 + | 235 | 1.00 + |
| json_large | 243 | 238 | 0.90 + | 240 | 0.82 + | 237 | 0.88 + |
| xml_large | 2550 | 2454 | 0.96 + | 2525 | 0.66 + | 2224 | 1.00 + |

- Tablao against tablao-noturns on branches@k: 4 wins, 4 ties, 0 losses
- Tablao against tablao-nopartition on branches@k: 8 wins, 0 ties, 0 losses
- Tablao against fandango on branches@k: 8 wins, 0 ties, 0 losses
- Over every subject and seed, Tablao against tablao-noturns: 121 more, 31 fewer, 88 equal (sign test p = 9.21e-14)
- Over every subject and seed, Tablao against tablao-nopartition: 201 more, 25 fewer, 14 equal (sign test p = 2.45e-35)
- Over every subject and seed, Tablao against fandango: 231 more, 5 fewer, 4 equal (sign test p = 1.08e-61)

branches@30:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 832 | 830 | 0.61 = | 606 | 1.00 + | 0 | 1.00 + |
| bmp_large | 210 | 209 | 0.76 + | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 162 | 162 | 0.67 + | 115 | 1.00 + | 0 | 1.00 + |
| cbor_large | 142 | 136 | 0.91 + | 139 | 0.81 + | 138 | 0.91 + |
| tar_large | 1178 | 1126 | 0.85 + | 1133 | 0.87 + | 455 | 1.00 + |
| wave_large | 449 | 449 | 0.67 + | 426 | 0.97 + | 235 | 1.00 + |
| json_large | 243 | 238 | 0.87 + | 241 | 0.80 + | 238 | 0.87 + |
| xml_large | 2524 | 2290 | 1.00 + | 2394 | 0.98 + | 1984 | 1.00 + |

- Tablao against tablao-noturns on branches@30: 7 wins, 1 ties, 0 losses
- Tablao against tablao-nopartition on branches@30: 8 wins, 0 ties, 0 losses
- Tablao against fandango on branches@30: 8 wins, 0 ties, 0 losses
- Over every subject and seed, Tablao against tablao-noturns: 158 more, 32 fewer, 50 equal (sign test p = 3.16e-21)
- Over every subject and seed, Tablao against tablao-nopartition: 216 more, 13 fewer, 11 equal (sign test p = 1.33e-48)
- Over every subject and seed, Tablao against fandango: 232 more, 5 fewer, 3 equal (sign test p = 5.53e-62)

branches@120:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 835 | 886 | 0.36 = | 606 | 1.00 + | 0 | 1.00 + |
| bmp_large | 210 | 210 | 0.50 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 162 | 162 | 0.50 = | 115 | 1.00 + | 0 | 1.00 + |
| cbor_large | 143 | 143 | 0.65 + | 143 | 0.57 = | 143 | 0.64 + |
| tar_large | 1204 | 1202 | 0.71 + | 1198 | 0.91 + | 460 | 1.00 + |
| wave_large | 449 | 449 | 0.50 = | 436 | 0.93 + | 236 | 1.00 + |
| json_large | 245 | 244 | 0.60 = | 244 | 0.57 = | 244 | 0.74 + |
| xml_large | 2604 | 2512 | 0.98 + | 2587 | 0.84 + | 2274 | 1.00 + |

- Tablao against tablao-noturns on branches@120: 3 wins, 5 ties, 0 losses
- Tablao against tablao-nopartition on branches@120: 6 wins, 2 ties, 0 losses
- Tablao against fandango on branches@120: 8 wins, 0 ties, 0 losses
- Over every subject and seed, Tablao against tablao-noturns: 81 more, 33 fewer, 126 equal (sign test p = 8e-06)
- Over every subject and seed, Tablao against tablao-nopartition: 183 more, 12 fewer, 45 equal (sign test p = 1.9e-40)
- Over every subject and seed, Tablao against fandango: 207 more, 3 fewer, 30 equal (sign test p = 1.88e-57)

branches@300:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 888 | 888 | 0.45 = | 606 | 1.00 + | 0 | 1.00 + |
| bmp_large | 210 | 210 | 0.42 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 162 | 162 | 0.50 = | 115 | 1.00 + | 0 | 1.00 + |
| cbor_large | 143 | 143 | 0.50 = | 143 | 0.50 = | 143 | 0.50 = |
| tar_large | 1205 | 1205 | 0.62 = | 1203 | 0.92 + | 460 | 1.00 + |
| wave_large | 449 | 449 | 0.50 = | 436 | 0.93 + | 240 | 1.00 + |
| json_large | 245 | 245 | 0.60 = | 245 | 0.56 = | 244 | 0.87 + |
| xml_large | 2639 | 2607 | 0.99 + | 2628 | 0.83 + | 2398 | 1.00 + |

- Tablao against tablao-noturns on branches@300: 1 wins, 7 ties, 0 losses
- Tablao against tablao-nopartition on branches@300: 6 wins, 2 ties, 0 losses
- Tablao against fandango on branches@300: 7 wins, 1 ties, 0 losses
- Over every subject and seed, Tablao against tablao-noturns: 59 more, 25 fewer, 156 equal (sign test p = 0.000266)
- Over every subject and seed, Tablao against tablao-nopartition: 174 more, 6 fewer, 60 equal (sign test p = 5.87e-44)
- Over every subject and seed, Tablao against fandango: 204 more, 1 fewer, 35 equal (sign test p = 8.01e-60)

lines@300:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 1977 | 1977 | 0.40 = | 1324 | 1.00 + | 0 | 1.00 + |
| bmp_large | 398 | 398 | 0.42 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 415 | 415 | 0.50 = | 359 | 1.00 + | 0 | 1.00 + |
| cbor_large | 278 | 278 | 0.50 = | 278 | 0.50 = | 278 | 0.50 = |
| tar_large | 2935 | 2935 | 0.48 = | 2934 | 0.75 + | 1549 | 1.00 + |
| wave_large | 1047 | 1047 | 0.50 = | 1021 | 0.78 + | 583 | 1.00 + |
| json_large | 463 | 463 | 0.60 = | 463 | 0.56 = | 459 | 0.83 + |
| xml_large | 4451 | 4414 | 0.95 + | 4442 | 0.72 + | 4079 | 1.00 + |

- Tablao against tablao-noturns on lines@300: 1 wins, 7 ties, 0 losses
- Tablao against tablao-nopartition on lines@300: 6 wins, 2 ties, 0 losses
- Tablao against fandango on lines@300: 7 wins, 1 ties, 0 losses
- Over every subject and seed, Tablao against tablao-noturns: 44 more, 19 fewer, 177 equal (sign test p = 0.00223)
- Over every subject and seed, Tablao against tablao-nopartition: 148 more, 13 fewer, 79 equal (sign test p = 3.57e-30)
- Over every subject and seed, Tablao against fandango: 202 more, 2 fewer, 36 equal (sign test p = 1.63e-57)

### Coverage over the 10-minute run

Median branches after each number of inputs of the 10-minute view, and at its end (with the inputs it held).

| subject | arm | 2 | 4 | 5 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 16 | 17 | 19 | 22 | 30 | 31 | 86 | 111 | 112 | 113 | 114 | 116 | 120 | 123 | 125 | 128 | 129 | 131 | 132 | 134 | 135 | 136 | 139 | 141 | 142 | 148 | 150 | 152 | 153 | 155 | 175 | 212 | 318 | 429 | 448 | 451 | 457 | 459 | 480 | 492 | 496 | 499 | 500 | 504 | 505 | 508 | 509 | 510 | 514 | 515 | 516 | 518 | 519 | 520 | 521 | 522 | 523 | 525 | 527 | 529 | 530 | 531 | 532 | 533 | 534 | 543 | 545 | 546 | 547 | 550 | 553 | 554 | 556 | 559 | 560 | 565 | 568 | 570 | 571 | 573 | 577 | 586 | 588 | 589 | 591 | 592 | 593 | 594 | 596 | 597 | 604 | 605 | 606 | 607 | 608 | 611 | 613 | 615 | 616 | 617 | 618 | 620 | 625 | 626 | 627 | 633 | 637 | 638 | 639 | 640 | 641 | 642 | 643 | 645 | 646 | 647 | 651 | 652 | 654 | 656 | 662 | 663 | 665 | 666 | 669 | 671 | 673 | 674 | 677 | 687 | 690 | 691 | 697 | 698 | 702 | 709 | 710 | 712 | 717 | 720 | 721 | 724 | 736 | 752 | 761 | 779 | 843 | 880 | 933 | 955 | 971 | 980 | 997 | 999 | 1000 | 1002 | 1009 | 1021 | 1039 | 1041 | 1049 | 1052 | 1056 | 1062 | 1063 | 1068 | 1076 | 1078 | 1080 | 1082 | 1088 | 1090 | 1093 | 1097 | 1102 | 1104 | 1106 | 1107 | 1114 | 1115 | 1116 | 1120 | 1121 | 1122 | 1125 | 1129 | 1130 | 1133 | 1140 | 1146 | 1153 | 1154 | 1155 | 1164 | 1173 | 1175 | 1180 | 1181 | 1183 | 1192 | 1195 | 1226 | 1231 | 1236 | 1314 | 1316 | 1360 | 1399 | 1415 | 1429 | 1432 | 1434 | 1436 | 1437 | 1438 | 1445 | 1447 | 1449 | 1457 | 1460 | 1464 | 1470 | 1472 | 1474 | 1478 | 1482 | 1484 | 1485 | 1489 | 1493 | 1494 | 1495 | 1496 | 1499 | 1500 | 1501 | 1502 | 1503 | 1506 | 1507 | 1509 | 1512 | 1515 | 1519 | 1524 | 1525 | 1526 | 1527 | 1532 | 1534 | 1536 | 1537 | 1539 | 1552 | 1558 | 1560 | 1561 | 1569 | 1576 | 1577 | 1578 | 1579 | 1584 | 1588 | 1589 | 1591 | 1593 | 1594 | 1596 | 1598 | 1602 | 1603 | 1606 | 1613 | 1614 | 1616 | 1617 | 1619 | 1621 | 1625 | 1627 | 1629 | 1637 | 1638 | 1643 | 1666 | 1667 | 1675 | 1678 | 1679 | 1681 | 1687 | 1697 | 1701 | 1708 | 1711 | 1715 | 1718 | 1724 | 1727 | 1737 | 1761 | 1769 | 1777 | 1791 | 1797 | 1798 | 1803 | 1811 | 1812 | 1830 | 1840 | 1850 | 1899 | 1903 | 1918 | 1921 | 1933 | 1953 | 1989 | 1992 | 2003 | 2012 | 2018 | 2088 | 2090 | 2100 | 2124 | 2127 | 2128 | 2148 | 2162 | 2164 | 2165 | 2184 | 2189 | 2287 | 2288 | 2305 | 2372 | 2385 | 2402 | 2440 | 2470 | 2482 | 2485 | 2506 | 2535 | 2544 | 2586 | 2591 | 2623 | 2639 | 2675 | 2774 | 2826 | 2831 | 2836 | 2857 | 2862 | 3023 | 3025 | 4895 | 4921 | 4964 | 4995 | 5000 | 5004 | 5031 | 5039 | 5050 | 5056 | 5059 | 5065 | 5074 | 5076 | 5084 | 5086 | 5087 | 5089 | 5090 | 5095 | 5098 | 5108 | 5109 | 5125 | 5134 | 5138 | 5158 | 5164 | 5185 | 5260 | 10766 | 10838 | 10958 | 10972 | 11084 | 11094 | 11101 | 11137 | 11147 | 11159 | 11166 | 11169 | 11181 | 11220 | 11228 | 11278 | 11285 | 11353 | 11382 | 11441 | 11461 | 11463 | 11492 | 11522 | 11627 | 11648 | 11938 | 13642 | 20000 | 37168 | 37908 | 40333 | 40612 | 41154 | 41453 | 41459 | 41476 | 41603 | 41755 | 41819 | 42033 | 42131 | 42169 | 42289 | 42291 | 42294 | 42322 | 42328 | 42417 | 42515 | 42674 | 43009 | 43031 | 43511 | 43816 | 44066 | 44438 | 44546 | 44571 | 45656 | 46242 | 46826 | 47466 | 49329 | 51400 | 51432 | 51480 | 51727 | 51850 | 52342 | 52345 | 52445 | 52642 | 52819 | 52871 | 52923 | 52989 | 53036 | 53058 | 53124 | 53136 | 53194 | 53541 | 53629 | 53906 | 53978 | 54716 | 56232 | 57111 | 57625 | 57900 | 58793 | 59119 | 59675 | 59940 | 60354 | 61328 | 61943 | 61962 | 62001 | 62264 | 63025 | 64474 | 68768 | 68944 | 69304 | 69466 | 69681 | 69781 | 71051 | 71312 | 71957 | 72461 | 73181 | 73211 | 73833 | 74024 | 74294 | 74416 | 75482 | 75819 | 76288 | 77694 | 78015 | 78183 | 78774 | 79212 | 79589 | 80526 | 81252 | 81396 | 81705 | 81733 | 83385 | 83392 | 85313 | 86244 | 86754 | 87178 | 87319 | 87511 | 87878 | 88038 | 88256 | 88882 | 89029 | 89242 | 90298 | 91737 | 104771 | 105716 | 106137 | 106284 | 106302 | 106391 | 106494 | 106634 | 106915 | 107447 | 107791 | 108091 | 108120 | 108188 | 108239 | 108583 | 109074 | 109313 | 109455 | 109626 | 109724 | 109741 | 109844 | 110920 | 113725 | 118813 | 121963 | 122429 | 127623 | 128392 | 130753 | 131698 | 132504 | 133001 | 137790 | 151218 | 156905 | 157320 | 157459 | 159728 | 160331 | 163446 | 166937 | 169674 | 170371 | 170594 | 171196 | 172442 | 173777 | 177237 | 177307 | 178396 | 183192 | 184148 | 185297 | 185877 | 186446 | 187047 | 188657 | 191128 | 192486 | 192982 | 193560 | 195702 | 195856 | 197874 | 198555 | 199833 | 201178 | 201443 | 201746 | 201803 | 201825 | 202183 | 203989 | 204604 | 205681 | 207885 | 209036 | 212081 | 212166 | 213624 | 215072 | 215448 | 215499 | 216137 | 216966 | 217325 | 217501 | 217756 | 218596 | 218609 | 218615 | 218943 | 222039 | 222343 | 222349 | 223114 | 223740 | 224197 | 224526 | 224879 | 225522 | 225588 | 225873 | 225985 | 226283 | 226462 | 226921 | 227484 | 227981 | 229157 | 229854 | 231180 | 232347 | 232596 | 232703 | 232873 | 235060 | 235122 | 237574 | 238390 | 238424 | 239087 | 239649 | 240706 | 241881 | 241903 | 242624 | 243274 | 243986 | 244097 | 244965 | 245425 | 245945 | 246427 | 247273 | 247309 | 247333 | 248658 | 251304 | 252930 | 255809 | 259358 | 269980 | 273955 | 279256 | 280165 | 283371 | 285524 | 286399 | 291160 | 292156 | 300915 | 348354 | 351212 | 354905 | 355966 | 361421 | 367707 | 373754 | 380200 | 381478 | 383797 | 391448 | 392065 | 400600 | 402775 | 403165 | 403554 | 406060 | 406814 | 411934 | 416559 | 429898 | 436295 | 439267 | 439900 | 444005 | 444456 | 444755 | 445528 | 445640 | 445904 | 446655 | 447467 | 448090 | 453495 | 456165 | 456218 | 465083 | 465610 | 466857 | 467490 | 468464 | 469290 | 474619 | 475050 | 479820 | 485254 | 487478 | 492090 | 496763 | 503359 | 503871 | 504392 | 507723 | 511186 | 511823 | 524332 | end | inputs |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| png_large | tablao | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 832 | - | - | - | - | - | - | - | 835 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 888 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 888 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 888 | - | - | 888 | 888 | 888 | - | - | 888 | 888 | - | - | 888 | - | 888 | - | - | - | - | - | 888 | - | - | - | 888 | - | - | 888 | - | - | 888 | 888 | 888 | 888 | - | 888 | - | 888 | 888 | 888 | 888 | 888 | - | - | 888 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 888 | - | - | - | - | 888 | - | - | 888 | - | - | - | - | - | 888 | 888 | - | - | - | - | - | - | - | - | 888 | - | - | - | - | - | - | - | - | - | - | 888 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 888 | 1536 |
| png_large | tablao-noturns | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 830 | - | - | - | - | - | - | - | 886 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 888 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 888 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 888 | 888 | 888 | 888 | 888 | - | - | 888 | - | - | 888 | - | - | - | 888 | 888 | - | - | 888 | 888 | - | 888 | 888 | 888 | 888 | 888 | 888 | 888 | - | 888 | 888 | 888 | - | 888 | - | - | 888 | - | - | - | - | - | 888 | - | - | - | - | - | - | - | 888 | - | - | - | 888 | - | - | - | - | - | - | 888 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 888 | 888 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 888 | 1496 |
| png_large | tablao-nopartition | 499 | - | 641 | 657 | 686 | 675 | 699 | 750 | 689 | 662 | 714 | 679 | 723 | 778 | 718 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 688 | 12 |
| png_large | fandango | - | 496 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 0 | 0 |
| bmp_large | tablao | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 210 | - | - | - | - | - | - | - | 210 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 210 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 213 | - | - | - | - | - | 210 | - | - | - | - | - | - | 213 | - | 210 | - | - | - | - | 210 | - | 213 | - | - | - | 210 | - | 210 | 210 | 210 | 213 | - | 210 | 210 | - | - | 210 | 212 | 213 | 213 | 210 | 210 | 210 | 213 | 210 | 210 | 210 | 213 | 210 | 213 | 210 | - | 210 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 210 | 690 |
| bmp_large | tablao-noturns | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 209 | - | - | - | - | - | - | - | 210 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 210 | - | - | - | 210 | - | - | - | - | - | - | 212 | - | - | 210 | - | - | - | - | - | - | - | - | - | - | - | 212 | - | - | 210 | - | - | - | 213 | - | - | - | - | - | - | - | - | - | - | - | 213 | - | 213 | 210 | - | - | 213 | - | - | - | 213 | 213 | - | 210 | - | 210 | - | 213 | - | - | 213 | - | - | 213 | - | 210 | - | - | - | - | - | - | - | - | - | 213 | 213 | - | - | - | 210 | - | - | - | 210 | 213 | - | - | 213 | 210 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 213 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 213 | 605 |
| bmp_large | tablao-nopartition | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 0 | 0 |
| bmp_large | fandango | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 0 | 0 |
| tga_large | tablao | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 162 | - | - | - | - | - | - | - | 162 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 162 | - | 162 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 162 | - | - | - | - | - | - | - | - | - | - | 162 | 162 | 162 | 162 | 162 | - | 162 | - | - | 162 | 162 | - | 162 | 162 | - | - | - | 162 | - | 162 | 162 | 162 | - | - | - | - | - | 162 | - | - | 162 | - | 162 | - | 162 | 162 | 162 | - | - | - | - | - | - | 162 | 162 | - | - | 162 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 162 | 594 |
| tga_large | tablao-noturns | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 162 | - | - | - | - | - | - | - | 162 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 162 | - | - | - | - | - | - | - | 162 | - | - | - | - | - | - | - | - | - | 162 | - | - | - | - | 162 | - | - | 162 | 162 | - | - | 162 | 162 | 162 | - | - | 162 | - | - | - | 162 | 162 | - | - | - | - | 162 | - | - | - | 162 | 162 | 162 | - | - | - | - | - | - | 162 | 162 | 162 | 162 | 162 | - | 162 | 162 | 162 | - | - | 162 | 162 | - | - | 162 | 162 | 162 | - | - | 162 | 162 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 162 | 605 |
| tga_large | tablao-nopartition | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 115 | - | - | - | - | - | - | - | 115 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 115 | - | 115 | - | 115 | 115 | 115 | 128 | 115 | 115 | 115 | 115 | - | - | 121 | - | 115 | 122 | 115 | 115 | 115 | 115 | 123 | - | 115 | 115 | 115 | 115 | - | 126 | 115 | - | - | 115 | 124 | - | - | - | 115 | 124 | - | 115 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 115 | 520 |
| tga_large | fandango | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 77 | 77 | - | - | - | - | - | - | 77 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 77 | 77 | 76 | - | - | - | - | - | 93 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 93 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 0 | 0 |
| cbor_large | tablao | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 142 | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | 143 | 143 | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | 143 | - | - | - | 143 | 143 | 143 | 143 | - | 143 | 143 | 143 | - | - | 143 | 143 | - | 143 | - | 143 | - | 143 | - | 143 | 143 | - | - | 143 | - | 143 | 143 | 143 | 143 | 143 | 143 | - | - | - | - | - | - | 143 | - | - | 143 | - | - | 143 | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | 74888 |
| cbor_large | tablao-noturns | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 136 | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | 143 | 143 | 143 | - | 143 | 143 | 143 | - | 143 | 143 | - | 143 | - | 143 | 143 | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | 143 | - | - | - | - | - | - | - | - | - | 143 | 143 | - | - | - | - | - | - | - | 143 | 143 | 143 | - | - | 143 | - | - | 143 | - | 143 | - | - | - | - | - | 143 | - | - | - | - | 143 | - | - | - | - | - | - | 143 | 143 | - | - | - | - | - | - | - | - | - | - | 143 | - | - | 143 | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | 202118 |
| cbor_large | tablao-nopartition | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 139 | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | 143 | 143 | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | 143 | - | - | - | - | 143 | - | 143 | 143 | - | - | 143 | 143 | - | 143 | - | - | - | 143 | 143 | - | - | 143 | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | 143 | - | - | - | 143 | 143 | 143 | - | - | 143 | 143 | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | 143 | - | - | - | - | - | 143 | 143 | - | - | 143 | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | 207132 |
| cbor_large | fandango | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 138 | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | 143 | - | 143 | - | 143 | - | - | - | - | - | - | - | - | 143 | - | - | 143 | - | - | - | - | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | - | - | 143 | 143 | - | 143 | 143 | 143 | - | 143 | - | - | - | - | 143 | - | 143 | 143 | - | - | 143 | 143 | - | 143 | 143 | - | 143 | - | 143 | 143 | 143 | 143 | - | 143 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 143 | 239368 |
| tar_large | tablao | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1178 | - | - | - | - | - | - | - | 1204 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1205 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1205 | - | 1205 | - | - | - | 1205 | - | 1205 | - | - | - | - | 1205 | 1205 | - | 1205 | 1205 | 1205 | - | 1205 | 1205 | - | - | 1205 | - | 1205 | 1205 | 1205 | - | 1205 | 1205 | - | - | - | 1205 | 1205 | 1205 | 1205 | 1205 | 1205 | 1205 | 1205 | 1205 | 1205 | 1205 | 1205 | 1219 | - | 1205 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1205 | 1127 |
| tar_large | tablao-noturns | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1126 | - | - | - | - | - | - | - | 1202 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1205 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1205 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1215 | 1205 | 1205 | 1205 | 1205 | 1205 | 1205 | 1205 | - | 1205 | 1205 | 1205 | 1205 | 1205 | - | 1205 | 1205 | 1205 | 1205 | - | - | 1205 | - | 1205 | - | 1205 | - | - | 1205 | 1205 | - | - | - | - | 1205 | 1205 | - | - | 1205 | 1205 | 1205 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1205 | 1057 |
| tar_large | tablao-nopartition | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1133 | - | - | - | - | - | - | - | 1198 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1204 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1205 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1205 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1215 | - | - | - | - | - | 1205 | - | - | - | 1205 | - | 1205 | - | 1205 | 1205 | 1205 | 1205 | 1205 | - | - | 1205 | 1210 | - | 1205 | 1205 | - | 1205 | 1205 | 1205 | 1205 | - | 1205 | 1205 | - | 1205 | - | 1205 | 1205 | 1205 | - | - | - | 1205 | - | 1205 | - | 1205 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1205 | 1614 |
| tar_large | fandango | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 455 | - | - | - | - | - | - | - | 460 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 460 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 460 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | 460 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 460 | 5086 |
| wave_large | tablao | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | - | - | - | - | - | - | - | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | 449 | - | 449 | - | - | - | - | 449 | 449 | - | - | 449 | - | - | - | - | - | - | - | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | - | - | 449 | - | - | 449 | - | - | - | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | - | 449 | 449 | - | - | 449 | 449 | - | - | - | 449 | - | 449 | - | 449 | 449 | 449 | - | - | 449 | - | 449 | 449 | - | - | 449 | 449 | - | - | - | 449 | - | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | 1713 |
| wave_large | tablao-noturns | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | - | - | - | - | - | - | - | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | - | 449 | - | - | - | - | 449 | 449 | - | - | 449 | - | 449 | - | 449 | - | - | 449 | - | - | 449 | - | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | 2520 |
| wave_large | tablao-nopartition | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 426 | - | 449 | 448 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 449 | 448 | 449 | 449 | 449 | 449 | 449 | 449 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 449 | 133 |
| wave_large | fandango | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 240 | - | - | - | - | - | - | - | 240 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 270 | 255 | - | 293 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 254 | 331 | - | - | - | - | - | - | 281 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 369 | - | 233 | - | - | 344 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 276 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 344 | - | 244 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 286 | - | - | - | - | - | - | - | - | - | 316 | - | - | - | - | - | - | - | 233 | - | 358 | - | - | - | 241 | - | - | 331 | - | - | 361 | 331 | - | - | - | 366 | - | - | 324 | - | 320 | - | - | 263 | 350 | - | 336 | - | 350 | - | 400 | 358 | - | 289 | 300 | - | 307 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 322 | 1831 |
| json_large | tablao | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 243 | - | - | - | - | - | - | - | 245 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 245 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 245 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | 247 | 247 | 247 | - | 247 | 247 | 247 | - | - | - | - | 247 | - | - | - | 247 | 247 | - | - | 247 | - | 247 | - | 247 | - | 247 | - | - | 247 | 247 | - | 247 | - | - | - | - | - | - | 247 | 247 | 247 | 247 | 247 | 247 | - | 247 | 247 | - | 247 | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | 75118 |
| json_large | tablao-noturns | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 238 | - | - | - | - | - | - | - | 244 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 245 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 245 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | 247 | 247 | 247 | - | 247 | - | - | - | 247 | - | - | - | - | - | 247 | 247 | - | - | 247 | 247 | - | 247 | - | - | - | - | - | - | 247 | - | 247 | 247 | - | - | - | 247 | 247 | - | - | 247 | - | - | - | 247 | 247 | - | - | - | - | 247 | - | - | - | - | 247 | - | - | 247 | - | 247 | - | - | 247 | - | 247 | 247 | - | - | 247 | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | 216500 |
| json_large | tablao-nopartition | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 241 | - | - | - | - | - | - | - | 244 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 245 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 245 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | 247 | 247 | 247 | - | 247 | 247 | - | 247 | 247 | - | - | 247 | 247 | 247 | 247 | - | 247 | 247 | 247 | 247 | 247 | - | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | - | 247 | - | 247 | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | 437781 |
| json_large | fandango | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 238 | - | - | - | - | - | - | - | 244 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 244 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 244 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 245 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 247 | - | 247 | 247 | 247 | 247 | - | 247 | - | - | - | 247 | - | - | 247 | - | - | 247 | 247 | - | - | - | - | 247 | - | - | - | - | - | 247 | - | - | - | - | - | - | - | - | - | - | 247 | - | 247 | - | - | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 468877 |
| xml_large | tablao | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2524 | - | - | - | - | - | - | - | 2604 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2651 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2660 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2676 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2678 | 2695 | 2678 | 2677 | 2674 | 2678 | 2678 | 2679 | 2678 | 2679 | 2668 | 2677 | 2678 | 2678 | 2680 | 2678 | 2668 | 2678 | 2678 | 2678 | 2678 | 2678 | 2678 | 2678 | 2678 | 2678 | 2677 | 2678 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2678 | 11224 |
| xml_large | tablao-noturns | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2290 | - | - | - | - | - | - | - | 2512 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2630 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2646 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2658 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2669 | - | - | - | 2676 | 2675 | 2679 | 2671 | 2672 | 2676 | 2678 | 2675 | 2679 | 2678 | 2671 | 2671 | 2678 | 2674 | 2668 | 2675 | 2666 | 2669 | 2679 | 2668 | - | 2678 | 2676 | 2679 | 2676 | 2677 | 2679 | 2677 | 2679 | 2677 | 2677 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2676 | 42325 |
| xml_large | tablao-nopartition | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2394 | - | - | - | - | - | - | - | 2587 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2644 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2652 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2664 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2676 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2678 | 2678 | 2679 | 2680 | 2680 | 2679 | 2676 | 2680 | 2679 | 2678 | 2669 | 2680 | 2679 | 2680 | 2680 | 2677 | 2679 | 2680 | - | 2679 | 2678 | 2679 | 2679 | 2679 | 2679 | 2679 | 2682 | 2680 | 2680 | - | 2679 | 2670 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2679 | 53091 |
| xml_large | fandango | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 1984 | - | - | - | - | - | - | - | 2274 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2469 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2554 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2637 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2648 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2659 | 2663 | 2658 | 2653 | 2659 | 2672 | 2662 | 2658 | 2662 | 2654 | 2656 | 2666 | 2652 | 2666 | 2674 | 2662 | 2656 | 2656 | 2671 | 2657 | 2657 | 2666 | 2657 | 2658 | 2655 | 2670 | 2665 | 2662 | - | 2656 | - | - | - | 2673 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | 2659 | 108411 |

### Input diversity

The diversity of each arm's first 120 inputs (medians over seeds): distinct grammar productions and k-paths, distinct outputs, mean structural distance, size entropy and byte 4-gram distance.

distinct productions:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 2592 | 2395 | 0.57 = | 260 | 1.00 + | 0 | 1.00 + |
| bmp_large | 390 | 389 | 0.50 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 353 | 352 | 0.57 = | 300 | 1.00 + | 0 | 1.00 + |
| cbor_large | 874 | 555 | 1.00 + | 816 | 0.87 + | 652 | 1.00 + |
| tar_large | 1531 | 1456 | 0.88 + | 1358 | 1.00 + | 729 | 1.00 + |
| wave_large | 580 | 643 | 0.00 - | 467 | 1.00 + | 146 | 1.00 + |
| json_large | 838 | 465 | 1.00 + | 638 | 1.00 + | 358 | 1.00 + |
| xml_large | 3618 | 1899 | 1.00 + | 2770 | 1.00 + | 1128 | 1.00 + |

- Tablao against tablao-noturns on distinct productions: 4 wins, 3 ties, 1 losses
- Tablao against tablao-nopartition on distinct productions: 8 wins, 0 ties, 0 losses
- Tablao against fandango on distinct productions: 8 wins, 0 ties, 0 losses
- Over every subject and seed, Tablao against tablao-noturns: 158 more, 76 fewer, 6 equal (sign test p = 8.87e-08)
- Over every subject and seed, Tablao against tablao-nopartition: 238 more, 2 fewer, 0 equal (sign test p = 3.27e-68)
- Over every subject and seed, Tablao against fandango: 240 more, 0 fewer, 0 equal (sign test p = 1.13e-72)

distinct k-paths:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 593 | 593 | 0.50 = | 360 | 1.00 + | 0 | 1.00 + |
| bmp_large | 214 | 214 | 0.48 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 67 | 67 | 0.50 = | 61 | 1.00 + | 0 | 1.00 + |
| cbor_large | 645 | 426 | 1.00 + | 604 | 0.99 + | 534 | 1.00 + |
| tar_large | 1025 | 1026 | 0.36 = | 1014 | 0.88 + | 624 | 1.00 + |
| wave_large | 208 | 208 | 0.50 = | 170 | 1.00 + | 140 | 1.00 + |
| json_large | 232 | 183 | 1.00 + | 226 | 0.91 + | 194 | 1.00 + |
| xml_large | 1046 | 892 | 1.00 + | 1002 | 0.98 + | 716 | 1.00 + |

- Tablao against tablao-noturns on distinct k-paths: 3 wins, 5 ties, 0 losses
- Tablao against tablao-nopartition on distinct k-paths: 8 wins, 0 ties, 0 losses
- Tablao against fandango on distinct k-paths: 8 wins, 0 ties, 0 losses
- Over every subject and seed, Tablao against tablao-noturns: 99 more, 18 fewer, 123 equal (sign test p = 9.72e-15)
- Over every subject and seed, Tablao against tablao-nopartition: 231 more, 6 fewer, 3 equal (sign test p = 2.15e-60)
- Over every subject and seed, Tablao against fandango: 240 more, 0 fewer, 0 equal (sign test p = 1.13e-72)

distinct outputs:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 120 | 120 | 0.50 = | 3.5 | 1.00 + | 0 | 1.00 + |
| bmp_large | 120 | 120 | 0.50 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 120 | 120 | 0.50 = | 120 | 0.50 = | 0 | 0.93 + |
| cbor_large | 120 | 120 | 0.50 = | 120 | 0.50 = | 120 | 0.50 = |
| tar_large | 120 | 120 | 0.50 = | 120 | 0.50 = | 120 | 0.50 = |
| wave_large | 120 | 120 | 0.50 = | 37.5 | 1.00 + | 120 | 0.57 = |
| json_large | 120 | 120 | 0.50 = | 120 | 0.50 = | 120 | 0.50 = |
| xml_large | 120 | 120 | 0.50 = | 120 | 0.50 = | 120 | 0.50 = |

- Tablao against tablao-noturns on distinct outputs: 0 wins, 8 ties, 0 losses
- Tablao against tablao-nopartition on distinct outputs: 3 wins, 5 ties, 0 losses
- Tablao against fandango on distinct outputs: 3 wins, 5 ties, 0 losses
- Over every subject and seed, Tablao against tablao-noturns: 0 more, 0 fewer, 240 equal (sign test p = 1)
- Over every subject and seed, Tablao against tablao-nopartition: 90 more, 0 fewer, 150 equal (sign test p = 1.62e-27)
- Over every subject and seed, Tablao against fandango: 90 more, 0 fewer, 150 equal (sign test p = 1.62e-27)

structural distance:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 0.681 | 0.681 | 0.51 = | 0.626 | 0.87 + | 0 | 1.00 + |
| bmp_large | 0.553 | 0.55 | 0.53 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 0.543 | 0.532 | 0.75 + | 0.403 | 1.00 + | 0 | 1.00 + |
| cbor_large | 0.878 | 0.811 | 1.00 + | 0.874 | 0.72 + | 0.86 | 0.94 + |
| tar_large | 0.733 | 0.74 | 0.17 - | 0.755 | 0.01 - | 0.725 | 0.77 + |
| wave_large | 0.623 | 0.612 | 0.92 + | 0.49 | 1.00 + | 0.177 | 1.00 + |
| json_large | 0.757 | 0.691 | 1.00 + | 0.735 | 1.00 + | 0.699 | 1.00 + |
| xml_large | 0.769 | 0.844 | 0.00 - | 0.84 | 0.00 - | 0.855 | 0.00 - |

- Tablao against tablao-noturns on structural distance: 4 wins, 2 ties, 2 losses
- Tablao against tablao-nopartition on structural distance: 6 wins, 0 ties, 2 losses
- Tablao against fandango on structural distance: 7 wins, 0 ties, 1 losses
- Over every subject and seed, Tablao against tablao-noturns: 147 more, 93 fewer, 0 equal (sign test p = 0.000595)
- Over every subject and seed, Tablao against tablao-nopartition: 167 more, 73 fewer, 0 equal (sign test p = 1.2e-09)
- Over every subject and seed, Tablao against fandango: 199 more, 41 fewer, 0 equal (sign test p = 4.38e-26)

size entropy:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 6.69 | 6.7 | 0.40 = | 1.79 | 1.00 + | 0 | 1.00 + |
| bmp_large | 6.17 | 6.2 | 0.46 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 6 | 5.96 | 0.61 = | 4.19 | 1.00 + | 0 | 1.00 + |
| cbor_large | 5.35 | 4.01 | 1.00 + | 5.04 | 0.99 + | 4.72 | 1.00 + |
| tar_large | 3.6 | 3.48 | 0.85 + | 3.32 | 0.98 + | 1.59 | 1.00 + |
| wave_large | 6.32 | 6.38 | 0.34 = | 4.35 | 1.00 + | 2.44 | 1.00 + |
| json_large | 5.95 | 4.97 | 1.00 + | 5.49 | 1.00 + | 4.9 | 1.00 + |
| xml_large | 6.74 | 6.13 | 1.00 + | 6.63 | 0.90 + | 6.19 | 1.00 + |

- Tablao against tablao-noturns on size entropy: 4 wins, 4 ties, 0 losses
- Tablao against tablao-nopartition on size entropy: 8 wins, 0 ties, 0 losses
- Tablao against fandango on size entropy: 8 wins, 0 ties, 0 losses
- Over every subject and seed, Tablao against tablao-noturns: 173 more, 65 fewer, 2 equal (sign test p = 1.67e-12)
- Over every subject and seed, Tablao against tablao-nopartition: 236 more, 3 fewer, 1 equal (sign test p = 5.15e-66)
- Over every subject and seed, Tablao against fandango: 240 more, 0 fewer, 0 equal (sign test p = 1.13e-72)

byte 4-gram distance:

| subject | tablao | tablao-noturns | Â12 | tablao-nopartition | Â12 | fandango | Â12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| png_large | 0.92 | 0.926 | 0.11 - | 0.865 | 0.99 + | 0 | 1.00 + |
| bmp_large | 0.964 | 0.964 | 0.42 = | 0 | 1.00 + | 0 | 1.00 + |
| tga_large | 0.981 | 0.983 | 0.45 = | 0.935 | 1.00 + | 0 | 1.00 + |
| cbor_large | 0.993 | 0.998 | 0.00 - | 0.995 | 0.26 - | 0.994 | 0.33 = |
| tar_large | 0.962 | 0.97 | 0.00 - | 0.964 | 0.18 - | 0.945 | 1.00 + |
| wave_large | 0.925 | 0.916 | 0.94 + | 0.817 | 1.00 + | 0.436 | 1.00 + |
| json_large | 0.994 | 0.993 | 0.64 = | 0.998 | 0.02 - | 0.993 | 0.63 = |
| xml_large | 0.953 | 0.861 | 1.00 + | 0.954 | 0.47 = | 0.895 | 1.00 + |

- Tablao against tablao-noturns on byte 4-gram distance: 2 wins, 3 ties, 3 losses
- Tablao against tablao-nopartition on byte 4-gram distance: 4 wins, 1 ties, 3 losses
- Tablao against fandango on byte 4-gram distance: 6 wins, 2 ties, 0 losses
- Over every subject and seed, Tablao against tablao-noturns: 109 more, 131 fewer, 0 equal (sign test p = 0.175)
- Over every subject and seed, Tablao against tablao-nopartition: 147 more, 93 fewer, 0 equal (sign test p = 0.000595)
- Over every subject and seed, Tablao against fandango: 209 more, 31 fewer, 0 equal (sign test p = 1.3e-33)


## RQ4. Which bugs and vulnerabilities do these class gains expose, and why?

### Bugs

Two instruments run every main arm's P1 inputs: the subjects' independent implementations (every P1 seed), whose disagreements are grouped by signature, and the reader population (its recorded seeds), whose rejections, crashes, departures from the majority of an input's readers and misidentifications are grouped by signature.

Adjudicated catalog (BUGS.md); distinct defects, separately from deviations.

| Generator | Bugs | Vulnerabilities |
|---|---:|---:|
| tablao | 93 | 14 |
| noturns | 90 | 14 |
| nopartition | 81 | 13 |
| fandango | 75 | 11 |
| peach | 31 | 2 |
| All generators | 93 | 14 |

### Subjects' implementations

Distinct deviations within each arm's first 30, 120 and 300 inputs (medians over seeds). A deviation is one implementation and how it departs from the majority of the input's implementations; a verdict whose majority is a tie counts its dissenters too.

| subject | tablao 30 / 120 / 300 | tablao-noturns 30 / 120 / 300 | tablao-nopartition 30 / 120 / 300 | fandango 30 / 120 / 300 |
|---|---:|---:|---:|---:|
| png_large | 4 / 4 / 4 | 4 / 4 / 4 | 0 / 0 / 0 | 0 / 0 / 0 |
| bmp_large | 15 / 17 / 17 | 14 / 17 / 17 | 0 / 0 / 0 | 0 / 0 / 0 |
| tga_large | 4 / 4 / 4 | 4 / 4 / 4 | 3 / 3 / 3 | 0 / 0 / 0 |
| cbor_large | 5.5 / 8 / 12 | 4.5 / 7 / 10 | 4 / 9 / 12 | 3 / 8 / 11.5 |
| tar_large | 6 / 6 / 7 | 6 / 7 / 8 | 6 / 7 / 8 | 3 / 3 / 3 |
| wave_large | 9 / 9 / 10 | 8 / 9 / 9 | 5 / 5 / 5 | 1 / 1 / 1 |
| json_large | 5 / 7 / 9 | 5 / 6 / 7 | 5 / 6 / 8 | 5 / 5.5 / 5.5 |
| xml_large | 30 / 39 / 45.5 | 19 / 31 / 38 | 22 / 35.5 / 42 | 13 / 19 / 22.5 |

- Tablao against tablao-noturns on deviations@30: 4 wins, 4 ties, 0 losses
- Tablao against tablao-noturns on deviations@120: 3 wins, 5 ties, 0 losses
- Tablao against tablao-noturns on deviations@300: 3 wins, 5 ties, 0 losses
- Tablao against tablao-nopartition on deviations@30: 6 wins, 2 ties, 0 losses
- Tablao against tablao-nopartition on deviations@120: 5 wins, 3 ties, 0 losses
- Tablao against tablao-nopartition on deviations@300: 5 wins, 3 ties, 0 losses
- Tablao against fandango on deviations@30: 8 wins, 0 ties, 0 losses
- Tablao against fandango on deviations@120: 7 wins, 1 ties, 0 losses
- Tablao against fandango on deviations@300: 8 wins, 0 ties, 0 losses

Over every subject and seed, Tablao against tablao-noturns: 30 inputs 127 more, 31 fewer, 82 equal (sign test p = 5.38e-15); 120 inputs 97 more, 35 fewer, 108 equal (sign test p = 6.36e-08); 300 inputs 98 more, 25 fewer, 117 equal (sign test p = 2.08e-11).
Over every subject and seed, Tablao against tablao-nopartition: 30 inputs 192 more, 21 fewer, 27 equal (sign test p = 9.47e-36); 120 inputs 180 more, 44 fewer, 16 equal (sign test p = 1.02e-20); 300 inputs 179 more, 41 fewer, 20 equal (sign test p = 9.38e-22).
Over every subject and seed, Tablao against fandango: 30 inputs 223 more, 10 fewer, 7 equal (sign test p = 1.62e-53); 120 inputs 220 more, 10 fewer, 10 equal (sign test p = 1.14e-52); 300 inputs 226 more, 6 fewer, 8 equal (sign test p = 6.04e-59).

#### New deviations from a new class (implementations)

Within a run, each input of a declared class the run has not produced yet (first, from input 2 on) beside the nearest earlier and the nearest later input of a class the run has (before, after). Per subject and over all subjects (all) on the arms that leave the class to chance, then per arm; Tablao's turns give every seed the same schedule of new classes, so there position is not controlled (not identified). Comparisons: the inputs of a new class with both neighbours (after input 30). The rates of a new deviation: the input exposes a deviation that no earlier input of the run exposes, over all positions and after input 30; the risk ratios of first against before and after with seed bootstrap 95% intervals; the runs where the first input wins more discordant pairs against the earlier one than it loses, with the two-sided sign p (Holm over the subjects in their rows); the Mantel-Haenszel odds ratio of first against seen-class inputs by run and position bin (2-5, 6-10, 11-20, 21-40, 41-80, 81-160, 161-300), and with the largest input so far as a further stratum (size); the same odds ratio when each run's classes are paired with another seed's outcomes (mismatched seeds, median and 95% range of the draws); and of the new deviations after input 30, the share inputs of a new class reach first against the share their positions predict.

| subject | k | outcome | runs | comparisons (after 30) | first / before / after % | after 30: first / before / after % | RR before | RR after | runs up/down (p) | MH OR | MH OR, size | mismatched seeds | new after 30 via first / expected % |
|---|---:|---|---:|---:|---|---|---|---|---|---|---|---|---|
| png_large | 30 | deviations | 59 | 717 (307) | 3.9 / 2.4 / 4.2 | 1.0 / 1.0 / 0.7 | 1.65 [0.731, 5] | 0.933 [0.429, 2.46] | 14/7 (0.189) | 1.39 [0.65, 3.29] | 1.31 [0.59, 3.17] | 1.18 [0.642, 2.13] | 21.1 / 22.7 |
| bmp_large | 64 | deviations | 30 | 1572 (1160) | 8.8 / 5.5 / 5.3 | 5.0 / 2.2 / 1.8 | 1.6 [1.06, 3.05] | 1.64 [1.12, 3.16] | 21/7 (0.0376) | 2.84 [2.08, 4.47] | 3.37 [2.44, 5.31] | 1.1 [0.785, 1.55] | 67.7 / 41.6 |
| tga_large | 56 | deviations | 65 | 1818 (1175) | 1.2 / 0.7 / 0.4 | 0.1 / 0.0 / 0.0 | 1.69 [0.7, 6.75] | 2.75 [1, 24] | 17/6 (0.0694) | 2.42 [1.36, 4.66] | 2.41 [1.11, 5.69] | 1.24 [0.731, 2.32] | 50.0 / 1.6 |
| cbor_large | 32 | deviations | 90 | 1780 (975) | 6.3 / 3.6 / 4.5 | 4.4 / 2.3 / 1.8 | 1.75 [1.17, 2.84] | 1.4 [1.01, 2.08] | 48/21 (0.00775) | 1.7 [1.33, 2.15] | 1.44 [1.1, 1.83] | 1.06 [0.805, 1.38] | 12.1 / 7.2 |
| tar_large | 39 | deviations | 90 | 2463 (1391) | 6.3 / 1.9 / 1.3 | 1.3 / 0.6 / 0.4 | 3.3 [2.14, 5.81] | 5 [3.45, 8.26] | 67/7 (1.27e-12) | 3.44 [2.66, 4.59] | 3.4 [2.54, 4.74] | 1.14 [0.874, 1.47] | 12.2 / 10.9 |
| wave_large | 60 | deviations | 88 | 1781 (1074) | 6.5 / 1.0 / 0.3 | 2.2 / 0.6 / 0.0 | 6.44 [2.72, 39.3] | 23.2 [8.75, inf] | 59/4 (9.67e-13) | 12 [7.61, 21.3] | 12.1 [7.63, 21] | 1.09 [0.773, 1.56] | 54.1 / 20.0 |
| json_large | 28 | deviations | 90 | 1556 (674) | 3.7 / 2.1 / 1.9 | 2.4 / 1.6 / 1.3 | 1.78 [0.98, 3.78] | 1.9 [1.13, 3.56] | 39/17 (0.0182) | 1.93 [1.23, 2.92] | 1.56 [0.989, 2.34] | 0.99 [0.671, 1.45] | 8.5 / 6.8 |
| xml_large | 73 | deviations | 90 | 1745 (1088) | 32.9 / 10.0 / 8.0 | 22.3 / 5.4 / 3.5 | 3.28 [2.7, 4.14] | 4.13 [3.32, 5.52] | 83/5 (2.15e-18) | 5.98 [5.3, 6.82] | 5.29 [4.63, 6.07] | 1.02 [0.861, 1.19] | 25.1 / 8.3 |
| all | - | deviations | 602 | 13432 (7844) | 8.9 / 3.4 / 3.0 | 5.2 / 1.7 / 1.2 | 2.66 [2.27, 3.19] | 2.95 [2.53, 3.54] | 348/74 (1.47e-43) | 3.82 [3.46, 4.22] | 3.54 [3.18, 3.91] | 1.07 [0.96, 1.18] | 22.0 / 9.7 |
| fandango | - | deviations | 153 | 2349 (1203) | 10.9 / 2.4 / 2.3 | 7.1 / 1.2 / 1.5 | 4.49 [2.94, 7.69] | 4.83 [3.62, 6.97] | 97/9 (8.9e-20) | 5.43 [4.37, 6.63] | 5.15 [4.13, 6.3] | 1.04 [0.825, 1.31] | 22.5 / 7.7 |
| tablao-nopartition | - | deviations | 209 | 3507 (1815) | 12.0 / 4.9 / 4.6 | 7.2 / 3.0 / 1.8 | 2.43 [1.99, 2.99] | 2.58 [2.09, 3.34] | 104/26 (3.03e-12) | 3.24 [2.82, 3.7] | 3 [2.61, 3.49] | 1.07 [0.903, 1.27] | 18.8 / 9.4 |
| tablao-noturns | - | deviations | 240 | 7576 (4826) | 6.9 / 2.9 / 2.5 | 3.9 / 1.4 / 0.9 | 2.36 [1.87, 3.13] | 2.75 [2.15, 3.76] | 147/39 (6e-16) | 3.71 [3.2, 4.38] | 3.44 [2.94, 4.08] | 1.08 [0.917, 1.25] | 24.8 / 11.0 |
| tablao (not identified) | - | deviations | 240 | 4532 (3088) | 9.0 / 5.9 / 6.0 | 3.3 / 1.8 / 1.2 | 1.53 [1.25, 1.9] | 1.5 [1.27, 1.8] | 79/38 (0.000189) | 2.36 [2.06, 2.69] | 2.31 [1.99, 2.64] | 1.87 [1.66, 2.09] | 14.0 / 10.0 |

- Deviations, averaged over 8 subjects: inputs of a new class reach 31.3% of the new outcomes after input 30 first, against 14.9% expected from their positions; above it in 7 subjects

#### Signatures only one arm exposes (implementations)

Per signature that one main arm exposes within 300 inputs in some seed and no other main arm in any: the seeds that expose it, the declared class of the first exposing input (the most common over those seeds), each main arm's share of inputs in that class (RQ2's frequencies), and the median position and seconds after setup of the first exposing input.

| subject | signature | arm | seeds | class | tablao share | tablao-noturns share | tablao-nopartition share | fandango share | first at input | first after s |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| bmp_large | go-x/image/bmp: reject; libgd: pixels; pillow: pixels; stb_i | tablao-noturns | 2/30 | 108/4/rle4/bottom-up | 0.0311 | 0.0302 | - | - | 106 | 90.9 |
| bmp_large | go-x/image/bmp: reject; pillow: pixels; stb_image: reject; w | tablao-noturns | 1/30 | 40/4/rle4/bottom-up | 0.0311 | 0.0359 | - | - | 218 | 168 |
| cbor_large | go-fxamacker/cbor: item.kind; qcbor: reject; rust-ciborium:  | tablao | 2/30 | array/1/indefinite | 0.066 | 0.0229 | 0.0359 | 0.0247 | 102 | 0.914 |
| json_large | cjson: object.object; jansson: reject; json-c: object.object | tablao | 1/30 | object/4/escaped | 0.0349 | 0.0069 | 0.0259 | 0.0349 | 229 | 1.54 |
| json_large | json-c: object.string; rapidjson: reject | tablao | 2/30 | array/4/escaped | 0.0923 | 0.00624 | 0.0298 | 0.0606 | 76.5 | 0.575 |
| json_large | json-c: array.object; rapidjson: reject | tablao-nopartition | 1/30 | array/4/escaped | 0.0923 | 0.00624 | 0.0298 | 0.0606 | 160 | 0.195 |
| json_large | json-c: object; rapidjson: reject | tablao-nopartition | 3/30 | object/2/escaped | 0.141 | 0.027 | 0.0683 | 0.0784 | 195 | 0.21 |
| json_large | js-JSON.parse: object | fandango | 1/30 | object/3/escaped | 0.0349 | 0.0119 | 0.0367 | 0.0403 | 296 | 0.285 |
| tar_large | 7-zip: entries.sha256; gnu-tar: entries.kind | tablao | 1/30 | v7/file/short | 0.0436 | 0.118 | 0.0901 | 0.132 | 106 | 41.7 |
| tar_large | 7-zip: entries.sha256; gnu-tar: entries.sha256; microtar: en | tablao | 1/30 | pax/file/short | 0.0395 | 0.0406 | 0.00667 | 0 | 75 | 33.9 |
| tar_large | 7-zip: reject; gnu-tar: reject; unar: reject | tablao | 1/30 | v7/symlink/short | 0.0376 | 0.0543 | 0.0549 | 0.0614 | 173 | 78.8 |
| tar_large | 7-zip: entries.sha256; gnu-tar: entries.sha256; microtar: en | tablao-noturns | 1/30 | gnu/chardev/short | 0.0425 | 0.0143 | 0.0257 | 0.0244 | 199 | 87 |
| tar_large | 7-zip: entries.sha256; gnu-tar: entries.sha256; microtar: en | tablao-noturns | 1/30 | ustar/file/short | 0.0196 | 0.0471 | 0.0357 | 0.0503 | 178 | 77.1 |
| tar_large | 7-zip: entries.sha256; gnu-tar: reject; microtar: entries.le | tablao-noturns | 2/30 | pax/file/short | 0.0395 | 0.0406 | 0.00667 | 0 | 140 | 51.9 |
| tar_large | 7-zip: reject; gnu-tar: reject; microtar: entries.length; un | tablao-noturns | 1/30 | pax/symlink/short | 0.0747 | 0.124 | 0.0446 | 0 | 119 | 45.1 |
| tar_large | 7-zip: reject; microtar: entries.length; unar: reject | tablao-noturns | 1/30 | gnu/file/long | 0.0465 | 0.0409 | 0.0316 | 0.049 | 146 | 64 |
| tar_large | 7-zip: reject; microtar: entries.name | tablao-noturns | 1/30 | ustar/symlink/long | 0.0178 | 0.0223 | 0.0169 | 0.0247 | 138 | 45.5 |
| tar_large | gnu-tar: entries.kind; microtar: entries.name; unar: entries | tablao-noturns | 1/30 | ustar/file/long | 0.0253 | 0.0618 | 0.0381 | 0.0487 | 122 | 46.3 |
| tar_large | 7-zip: entries.kind; gnu-tar: reject; microtar: entries.leng | tablao-nopartition | 1/30 | pax/directory/short | 0.0276 | 0.0154 | 0.0688 | 0 | 94 | 22.2 |
| tar_large | 7-zip: entries.kind; gnu-tar: reject; unar: entries.kind | tablao-nopartition | 1/30 | v7/symlink/short | 0.0376 | 0.0543 | 0.0549 | 0.0614 | 232 | 48.6 |
| tar_large | 7-zip: entries.sha256; gnu-tar: entries.kind; microtar: entr | tablao-nopartition | 1/30 | gnu/file/long | 0.0465 | 0.0409 | 0.0316 | 0.049 | 164 | 39.3 |
| tar_large | 7-zip: entries.sha256; gnu-tar: entries.kind; microtar: entr | tablao-nopartition | 2/30 | ustar/blockdev/long | 0.00739 | 0.0162 | 0.0132 | 0.0249 | 79 | 16.8 |
| tar_large | 7-zip: entries.type; gnu-tar: entries.type; microtar: entrie | tablao-nopartition | 1/30 | pax/fifo/short | 0.0138 | 0.016 | 0.0675 | 0 | 121 | 26.4 |
| tar_large | 7-zip: entries.type; gnu-tar: entries.type; microtar: entrie | tablao-nopartition | 2/30 | pax/directory/short | 0.0276 | 0.0154 | 0.0688 | 0 | 228 | 57.4 |
| tar_large | 7-zip: reject; gnu-tar: entries.type; microtar: entries.leng | tablao-nopartition | 4/30 | pax/directory/short | 0.0276 | 0.0154 | 0.0688 | 0 | 246 | 60.7 |
| tar_large | 7-zip: reject; microtar: entries.length; unar: entries.kind | tablao-nopartition | 1/30 | gnu/blockdev/long | 0.012 | 0.0141 | 0.0156 | 0.0236 | 191 | 45.7 |
| tar_large | microtar: entries.length; unar: reject | tablao-nopartition | 1/30 | pax/directory/short | 0.0276 | 0.0154 | 0.0688 | 0 | 66 | 12.7 |
| tar_large | unar: entries.type | tablao-nopartition | 1/30 | gnu/chardev/short | 0.0425 | 0.0143 | 0.0257 | 0.0244 | 295 | 66.6 |
| tar_large | 7-zip: entries.sha256; gnu-tar: reject; unar: entries.kind | fandango | 1/30 | gnu/file/short | 0.0573 | 0.0463 | 0.0541 | 0.0499 | 225 | 8.86 |
| xml_large | expat: accepts; java-sax: accepts; libxml2: accepts; pugixml | tablao | 2/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 182 | 10 |
| xml_large | expat: accepts; java-sax: accepts; libxml2: accepts; pugixml | tablao | 3/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 138 | 9.3 |
| xml_large | expat: attribute names; go-encoding/xml: attribute value; ja | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 125 | 8.89 |
| xml_large | expat: attribute names; go-encoding/xml: attribute value; ja | tablao | 2/30 | utf8/subset/depth3/plain | 0.00297 | 7.82e-05 | 0.000324 | 9.01e-07 | 42 | 4.13 |
| xml_large | go-encoding/xml: attribute names; pugixml: attribute names;  | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 284 | 13 |
| xml_large | go-encoding/xml: attribute names; pugixml: attribute names;  | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 26 | 1.14 |
| xml_large | go-encoding/xml: attribute value; pugixml: attribute names;  | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 285 | 13 |
| xml_large | go-encoding/xml: attribute value; pugixml: attribute names;  | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 154 | 9.45 |
| xml_large | go-encoding/xml: attribute value; pugixml: attribute names;  | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 280 | 13.1 |
| xml_large | go-encoding/xml: attribute value; pugixml: attribute names;  | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 251 | 10.9 |
| xml_large | go-encoding/xml: attribute value; pugixml: attribute names;  | tablao | 1/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 277 | 12.9 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 261 | 12.5 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao | 2/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 128 | 6.21 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 214 | 11.2 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 95 | 8.04 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao | 2/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 106 | 8.31 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 52 | 4.99 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao | 2/30 | utf8/none/depth3/ns | 0.0318 | 0.00168 | 0.0152 | 0.00387 | 207 | 10.8 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 134 | 8.94 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 251 | 9.75 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 2/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 233 | 11.2 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 2/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 166 | 9.91 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 250 | 12 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 22 | 0.925 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 2/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 85.5 | 5.43 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 202 | 10.5 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 278 | 12.9 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 2/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 136 | 9.19 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao | 1/30 | latin1/none/depth4/ns | 0.00757 | 0.000151 | 0.00185 | 2.4e-06 | 80 | 7.68 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: attribute  | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 222 | 11.4 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: attribute  | tablao | 4/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 90.5 | 7.89 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: attribute  | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 300 | 12.8 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: attribute  | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 95 | 8.05 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: attribute  | tablao | 2/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 245 | 11.8 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: comment; r | tablao | 2/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 198 | 10.7 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: comment; r | tablao | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 275 | 12.9 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: comment; r | tablao | 1/30 | latin1/none/depth4/ns | 0.00757 | 0.000151 | 0.00185 | 2.4e-06 | 208 | 11.1 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: crash [rus | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 186 | 10.7 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: crash [rus | tablao | 1/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 247 | 11.1 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 77 | 7.5 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 101 | 8.39 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao | 2/30 | latin1/doctype/depth4/ns | 0.0105 | 5.04e-05 | 0.000669 | 0 | 33 | 3.39 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 121 | 9.23 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao | 1/30 | latin1/doctype/depth4/ns | 0.0105 | 5.04e-05 | 0.000669 | 0 | 123 | 8.33 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 277 | 12.7 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document p | tablao | 1/30 | latin1/none/depth4/ns | 0.00757 | 0.000151 | 0.00185 | 2.4e-06 | 175 | 10.1 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; rust | tablao | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 262 | 12.5 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; rust | tablao | 2/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 278 | 12.8 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; rust | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 251 | 11.9 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; rust | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 300 | 13.2 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; rust | tablao | 1/30 | latin1/none/depth4/ns | 0.00757 | 0.000151 | 0.00185 | 2.4e-06 | 176 | 9.86 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; rust | tablao | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 262 | 11.9 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; rust | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 187 | 9.66 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; tiny | tablao | 3/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 294 | 11.8 |
| xml_large | go-encoding/xml: attribute value; rust-roxmltree: attribute  | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 84 | 7.69 |
| xml_large | go-encoding/xml: attribute value; rust-roxmltree: comment; t | tablao | 2/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 115 | 8.78 |
| xml_large | go-encoding/xml: attribute value; rust-roxmltree: document p | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 275 | 12.5 |
| xml_large | go-encoding/xml: attribute value; rust-roxmltree: document s | tablao | 6/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 191 | 10.4 |
| xml_large | go-encoding/xml: attribute value; rust-roxmltree: reject; ti | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 29 | 1.2 |
| xml_large | go-encoding/xml: attribute value; rust-roxmltree: text; tiny | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 61 | 7.34 |
| xml_large | go-encoding/xml: attribute value; rust-roxmltree: text; tiny | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 265 | 12.4 |
| xml_large | go-encoding/xml: attribute value; rust-xml-rs: attribute nam | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 61 | 7.15 |
| xml_large | go-encoding/xml: comment; pugixml: document processing instr | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 119 | 8.15 |
| xml_large | go-encoding/xml: comment; pugixml: processing instruction; r | tablao | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 22 | 0.927 |
| xml_large | go-encoding/xml: comment; pugixml: processing instruction; r | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 91 | 8.11 |
| xml_large | go-encoding/xml: comment; pugixml: processing instruction; r | tablao | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 276 | 12.3 |
| xml_large | go-encoding/xml: comment; pugixml: processing instruction; r | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 22 | 0.919 |
| xml_large | go-encoding/xml: comment; pugixml: processing instruction; r | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 276 | 12.8 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: attribute value; r | tablao | 2/30 | latin1/none/depth4/ns | 0.00757 | 0.000151 | 0.00185 | 2.4e-06 | 141 | 6.7 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: comment; tinyxml2: | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 186 | 10.2 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: comment; tinyxml2: | tablao | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 21 | 0.881 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: crash [rust panic: | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 13 | 0.569 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: crash [rust panic: | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 86 | 8.16 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: crash [rust panic: | tablao | 1/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 118 | 8.78 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: crash [rust panic: | tablao | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 277 | 12.3 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: document comment;  | tablao | 1/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 55 | 5.28 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: processing instruc | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 187 | 10.7 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: text; rust-roxmltr | tablao | 1/30 | latin1/doctype/depth4/ns | 0.0105 | 5.04e-05 | 0.000669 | 0 | 250 | 12.2 |
| xml_large | go-encoding/xml: comment; rust-roxmltree: comment; rust-xml- | tablao | 3/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 201 | 10.9 |
| xml_large | go-encoding/xml: comment; rust-roxmltree: comment; tinyxml2: | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 274 | 12.8 |
| xml_large | go-encoding/xml: comment; rust-roxmltree: reject; rust-xml-r | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 251 | 12 |
| xml_large | go-encoding/xml: document comment; pugixml: attribute names; | tablao | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 219 | 11.4 |
| xml_large | go-encoding/xml: document comment; pugixml: attribute names; | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 281 | 12.8 |
| xml_large | go-encoding/xml: document comment; pugixml: attribute names; | tablao | 5/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 115 | 8.78 |
| xml_large | go-encoding/xml: document comment; pugixml: attribute names; | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 20 | 0.874 |
| xml_large | go-encoding/xml: document comment; pugixml: attribute names; | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 31 | 1.4 |
| xml_large | go-encoding/xml: document comment; pugixml: attribute names; | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 283 | 13.1 |
| xml_large | go-encoding/xml: document comment; pugixml: attribute names; | tablao | 2/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 170 | 10.1 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao | 1/30 | latin1/doctype/depth4/ns | 0.0105 | 5.04e-05 | 0.000669 | 0 | 123 | 8.84 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao | 3/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 123 | 8.3 |
| xml_large | go-encoding/xml: document comment; pugixml: processing instr | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 123 | 8.77 |
| xml_large | go-encoding/xml: document comment; pugixml: processing instr | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 150 | 9.22 |
| xml_large | go-encoding/xml: document comment; pugixml: processing instr | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 249 | 11.9 |
| xml_large | go-encoding/xml: document comment; pugixml: processing instr | tablao | 2/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 83 | 7.85 |
| xml_large | go-encoding/xml: document comment; pugixml: processing instr | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 179 | 10.3 |
| xml_large | go-encoding/xml: document comment; pugixml: processing instr | tablao | 1/30 | latin1/doctype/depth4/ns | 0.0105 | 5.04e-05 | 0.000669 | 0 | 281 | 12.5 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: attribute | tablao | 2/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 290 | 12.5 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: attribute | tablao | 2/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 90.5 | 7.64 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: attribute | tablao | 1/30 | latin1/doctype/depth4/ns | 0.0105 | 5.04e-05 | 0.000669 | 0 | 27 | 0.958 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: comment;  | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 86 | 7.69 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: comment;  | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 249 | 12.2 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: crash [ru | tablao | 1/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 215 | 11.4 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: crash [ru | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 157 | 9.8 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 222 | 11.3 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao | 2/30 | latin1/none/depth4/ns | 0.00757 | 0.000151 | 0.00185 | 2.4e-06 | 43.5 | 2.77 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 150 | 9.62 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 222 | 11.1 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: text; rus | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 140 | 9.45 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: text; rus | tablao | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 71 | 7.35 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: text; rus | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 204 | 10.7 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: text; rus | tablao | 2/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 184 | 10.3 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: document  | tablao | 4/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 153 | 9.58 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: document  | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 23 | 1.04 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: document  | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 52 | 4.66 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: document  | tablao | 1/30 | utf8/none/depth1/ns | 0.0957 | 0.112 | 0.167 | 0.127 | 128 | 9.12 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: reject; t | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 156 | 9.59 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: reject; t | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 10 | 0.302 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 22 | 0.969 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 218 | 11.2 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 31 | 1.34 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 221 | 11.7 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 77 | 7.47 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 204 | 10.9 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao | 4/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 150 | 9.26 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: p | tablao | 1/30 | latin1/none/depth2/ns | 0.00642 | 0.00179 | 0.00936 | 0.0028 | 142 | 8.68 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao | 2/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 153 | 8.18 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 223 | 11.1 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 31 | 1.41 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao | 1/30 | latin1/doctype/depth4/ns | 0.0105 | 5.04e-05 | 0.000669 | 0 | 155 | 9.76 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao | 3/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 122 | 8.88 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 223 | 10.6 |
| xml_large | go-encoding/xml: document structure; pugixml: attribute name | tablao | 2/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 124 | 9 |
| xml_large | go-encoding/xml: document structure; pugixml: attribute name | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 215 | 10.9 |
| xml_large | go-encoding/xml: document structure; pugixml: attribute name | tablao | 3/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 26 | 1.15 |
| xml_large | go-encoding/xml: document structure; pugixml: attribute name | tablao | 2/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 150 | 9.59 |
| xml_large | go-encoding/xml: document structure; pugixml: attribute name | tablao | 3/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 75 | 7.57 |
| xml_large | go-encoding/xml: document structure; pugixml: document proce | tablao | 2/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 130 | 9.09 |
| xml_large | go-encoding/xml: document structure; pugixml: document proce | tablao | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 286 | 12 |
| xml_large | go-encoding/xml: document structure; pugixml: document proce | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 139 | 9.15 |
| xml_large | go-encoding/xml: document structure; pugixml: document proce | tablao | 3/30 | utf8/none/depth4/ns | 0.0563 | 0.000651 | 0.0086 | 0.000184 | 207 | 11.1 |
| xml_large | go-encoding/xml: document structure; pugixml: processing ins | tablao | 2/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 240 | 11.8 |
| xml_large | go-encoding/xml: document structure; pugixml: processing ins | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 138 | 9.51 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: attribu | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 268 | 12.6 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: attribu | tablao | 2/30 | utf8/subset/depth4/plain | 0.00222 | 1.78e-05 | 7.86e-05 | 0 | 282 | 12.2 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao | 3/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 298 | 13.2 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 76 | 7.48 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao | 4/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 44 | 4 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao | 1/30 | utf8/none/depth1/plain | 0.0177 | 0.0345 | 0.0518 | 0.0304 | 213 | 11.1 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao | 10/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 216 | 11.2 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: reject; | tablao | 4/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 240 | 10.5 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: text; r | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 271 | 12.8 |
| xml_large | go-encoding/xml: document structure; rust-xml-rs: reject | tablao | 3/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 176 | 10.2 |
| xml_large | go-encoding/xml: document structure; rust-xml-rs: reject; ti | tablao | 6/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 178 | 10.2 |
| xml_large | go-encoding/xml: document structure; tinyxml2: node count | tablao | 1/30 | utf8/none/depth2/ns | 0.0536 | 0.00716 | 0.0421 | 0.0255 | 36 | 1.49 |
| xml_large | go-encoding/xml: processing instruction; pugixml: processing | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 141 | 9.11 |
| xml_large | go-encoding/xml: processing instruction; pugixml: processing | tablao | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 276 | 12.7 |
| xml_large | go-encoding/xml: processing instruction; pugixml: processing | tablao | 2/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 167 | 9.53 |
| xml_large | go-encoding/xml: processing instruction; pugixml: processing | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 275 | 12.3 |
| xml_large | go-encoding/xml: processing instruction; rust-xml-rs: reject | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 189 | 9.59 |
| xml_large | go-encoding/xml: reject; java-sax: attribute value; libxml2: | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 203 | 10.5 |
| xml_large | go-encoding/xml: reject; java-sax: attribute value; pugixml: | tablao | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 271 | 12.3 |
| xml_large | go-encoding/xml: reject; java-sax: attribute value; pugixml: | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 148 | 8.85 |
| xml_large | go-encoding/xml: reject; java-sax: attribute value; pugixml: | tablao | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 272 | 12.5 |
| xml_large | go-encoding/xml: reject; java-sax: attribute value; pugixml: | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 265 | 12.6 |
| xml_large | go-encoding/xml: reject; java-sax: text; libxml2: element na | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 75 | 6.11 |
| xml_large | go-encoding/xml: reject; java-sax: text; pugixml: text; rust | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 29 | 1.08 |
| xml_large | go-encoding/xml: reject; java-sax: text; pugixml: text; rust | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 276 | 12.8 |
| xml_large | go-encoding/xml: reject; libxml2: attribute value; pugixml:  | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 27 | 1.19 |
| xml_large | go-encoding/xml: reject; libxml2: attribute value; pugixml:  | tablao | 2/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 253 | 12.2 |
| xml_large | go-encoding/xml: reject; libxml2: attribute value; pugixml:  | tablao | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 32 | 1.47 |
| xml_large | go-encoding/xml: reject; libxml2: attribute value; pugixml:  | tablao | 1/30 | latin1/subset/depth2/plain | 0.0014 | 0.000297 | 0.000692 | 0.00033 | 212 | 11 |
| xml_large | go-encoding/xml: reject; libxml2: attribute value; pugixml:  | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 147 | 9.5 |
| xml_large | go-encoding/xml: reject; libxml2: attribute value; pugixml:  | tablao | 3/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 93 | 8.26 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: att | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 93 | 8.04 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: att | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 93 | 7.96 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: att | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 20 | 0.864 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: doc | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 213 | 11.1 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: pro | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 217 | 11 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: pro | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 219 | 11.5 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: str | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 153 | 9.55 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: str | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 152 | 8.85 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: str | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 151 | 8.9 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 140 | 9.36 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 2/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 180 | 10.4 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 2/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 114 | 8.54 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 141 | 8.62 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 2/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 291 | 13.3 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 153 | 9.42 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 20 | 0.941 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 59 | 6.8 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 2/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 153 | 7.05 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 211 | 11 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 139 | 9.26 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 155 | 9.85 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 18 | 0.728 |
| xml_large | go-encoding/xml: reject; pugixml: attribute names; rust-quic | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 59 | 5.44 |
| xml_large | go-encoding/xml: reject; pugixml: attribute names; rust-quic | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 93 | 8.19 |
| xml_large | go-encoding/xml: reject; pugixml: attribute names; rust-quic | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 151 | 9.68 |
| xml_large | go-encoding/xml: reject; pugixml: attribute names; rust-quic | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 248 | 11.3 |
| xml_large | go-encoding/xml: reject; pugixml: attribute names; rust-quic | tablao | 2/30 | utf8/subset/depth4/plain | 0.00222 | 1.78e-05 | 7.86e-05 | 0 | 20 | 0.889 |
| xml_large | go-encoding/xml: reject; pugixml: attribute names; rust-quic | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 281 | 12.4 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 77 | 7.67 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 27 | 1.22 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 5/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 155 | 9.38 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 3/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 91 | 8.01 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 91 | 8 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 2/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 170 | 9.46 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 2/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 92.5 | 5.52 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 223 | 10.5 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 2/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 196 | 10.3 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 29 | 1.27 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 3/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 252 | 12.2 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 265 | 12.6 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 93 | 7.87 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 2/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 72 | 6 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 84 | 7.88 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 203 | 11 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 154 | 9.54 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 218 | 11.4 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 2/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 237 | 11.9 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 28 | 1.24 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 20 | 0.992 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 279 | 10.2 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 27 | 1.18 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 154 | 9.8 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 2/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 177 | 9.96 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 2/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 122 | 8.65 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 2/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 218 | 11.1 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 171 | 9.03 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 77 | 7.32 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 75 | 7.41 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 1/30 | utf8/subset/depth4/plain | 0.00222 | 1.78e-05 | 7.86e-05 | 0 | 219 | 11.1 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 52 | 4.94 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 2/30 | utf8/subset/depth2/plain | 0.00465 | 0.00121 | 0.00353 | 0.00282 | 22.5 | 0.984 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 12 | 0.409 |
| xml_large | go-encoding/xml: reject; pugixml: processing instruction; ru | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 27 | 1.24 |
| xml_large | go-encoding/xml: reject; pugixml: processing instruction; ru | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 18 | 0.766 |
| xml_large | go-encoding/xml: reject; pugixml: processing instruction; ru | tablao | 1/30 | utf8/subset/depth3/plain | 0.00297 | 7.82e-05 | 0.000324 | 9.01e-07 | 202 | 10.6 |
| xml_large | go-encoding/xml: reject; pugixml: processing instruction; ru | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 74 | 7.28 |
| xml_large | go-encoding/xml: reject; pugixml: structure; rust-quick-xml: | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 75 | 7.66 |
| xml_large | go-encoding/xml: reject; pugixml: structure; rust-quick-xml: | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 76 | 7.23 |
| xml_large | go-encoding/xml: reject; pugixml: structure; rust-quick-xml: | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 82 | 7.4 |
| xml_large | go-encoding/xml: reject; pugixml: structure; rust-quick-xml: | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 83 | 7.85 |
| xml_large | go-encoding/xml: reject; pugixml: structure; rust-quick-xml: | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 215 | 11.2 |
| xml_large | go-encoding/xml: reject; pugixml: structure; rust-quick-xml: | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 209 | 11.4 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 219 | 11.4 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 2/30 | latin1/subset/depth2/plain | 0.0014 | 0.000297 | 0.000692 | 0.00033 | 17.5 | 0.794 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 27 | 1.26 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 27 | 1.27 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 1/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 87 | 8.24 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 153 | 9.75 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 153 | 10 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 282 | 11.6 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 149 | 9.57 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 13 | 0.375 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao | 3/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 122 | 8.81 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 3/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 279 | 12.9 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 214 | 11.1 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 152 | 9.69 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 5/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 44 | 3.01 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 2/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 132 | 7.11 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 2/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 133 | 9.13 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 203 | 11.3 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 5/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 217 | 11.1 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 208 | 11.3 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 3/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 87 | 7.54 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 1/30 | utf8/subset/depth4/plain | 0.00222 | 1.78e-05 | 7.86e-05 | 0 | 88 | 8.04 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 210 | 10.9 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 1/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 215 | 10.4 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 2/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 138 | 8.97 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 282 | 12.1 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 76 | 7.88 |
| xml_large | go-encoding/xml: reject; rust-quick-xml: attribute value; ru | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 108 | 8.4 |
| xml_large | go-encoding/xml: reject; rust-quick-xml: attribute value; ti | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 127 | 9.23 |
| xml_large | go-encoding/xml: reject; rust-quick-xml: crash [rust panic:  | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 158 | 9.65 |
| xml_large | go-encoding/xml: reject; rust-quick-xml: document comment; r | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 185 | 10.8 |
| xml_large | go-encoding/xml: reject; rust-roxmltree: document processing | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 178 | 10.2 |
| xml_large | go-encoding/xml: reject; rust-roxmltree: document structure; | tablao | 2/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 82.5 | 6.29 |
| xml_large | go-encoding/xml: reject; rust-roxmltree: document structure; | tablao | 2/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 212 | 11.2 |
| xml_large | go-encoding/xml: reject; rust-roxmltree: document structure; | tablao | 2/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 114 | 8.08 |
| xml_large | go-encoding/xml: reject; rust-roxmltree: text; rust-xml-rs:  | tablao | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 11 | 0.294 |
| xml_large | go-encoding/xml: reject; tinyxml2: document structure | tablao | 2/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 180 | 10.5 |
| xml_large | go-encoding/xml: text; pugixml: document processing instruct | tablao | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 230 | 11.1 |
| xml_large | go-encoding/xml: text; pugixml: document processing instruct | tablao | 1/30 | latin1/none/depth4/ns | 0.00757 | 0.000151 | 0.00185 | 2.4e-06 | 270 | 12.9 |
| xml_large | go-encoding/xml: text; pugixml: document processing instruct | tablao | 2/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 84.5 | 5.18 |
| xml_large | go-encoding/xml: text; pugixml: document processing instruct | tablao | 1/30 | latin1/doctype/depth4/ns | 0.0105 | 5.04e-05 | 0.000669 | 0 | 249 | 11.8 |
| xml_large | go-encoding/xml: text; rust-quick-xml: attribute value; rust | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 59 | 6.49 |
| xml_large | go-encoding/xml: text; rust-quick-xml: attribute value; rust | tablao | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 102 | 8.29 |
| xml_large | go-encoding/xml: text; rust-quick-xml: crash [rust panic: se | tablao | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 204 | 10.8 |
| xml_large | go-encoding/xml: text; rust-quick-xml: crash [rust panic: se | tablao | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 262 | 12.3 |
| xml_large | go-encoding/xml: text; rust-quick-xml: crash [rust panic: se | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 122 | 9.04 |
| xml_large | go-encoding/xml: text; rust-quick-xml: crash [rust panic: se | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 140 | 9.32 |
| xml_large | go-encoding/xml: text; rust-quick-xml: crash [rust panic: se | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 122 | 8.88 |
| xml_large | go-encoding/xml: text; rust-quick-xml: text; rust-roxmltree: | tablao | 1/30 | latin1/none/depth4/ns | 0.00757 | 0.000151 | 0.00185 | 2.4e-06 | 271 | 12.1 |
| xml_large | go-encoding/xml: text; rust-quick-xml: text; rust-roxmltree: | tablao | 1/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 181 | 10.8 |
| xml_large | go-encoding/xml: text; rust-quick-xml: text; tinyxml2: docum | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 117 | 8.77 |
| xml_large | go-encoding/xml: text; rust-quick-xml: text; tinyxml2: text | tablao | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 278 | 10.2 |
| xml_large | go-encoding/xml: text; rust-roxmltree: document structure; r | tablao | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 59 | 6.62 |
| xml_large | go-encoding/xml: text; rust-roxmltree: document structure; t | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 235 | 11.8 |
| xml_large | rust-quick-xml: attribute value; rust-roxmltree: document st | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 125 | 9.45 |
| xml_large | rust-quick-xml: attribute value; tinyxml2: document structur | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 126 | 9.13 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | tablao | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 85 | 7.51 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 299 | 13.4 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 299 | 13.5 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | tablao | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 54 | 4.34 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 77 | 7.79 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | tablao | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 181 | 10.2 |
| xml_large | rust-quick-xml: text; rust-roxmltree: document structure; ru | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 300 | 12.8 |
| xml_large | rust-quick-xml: text; rust-roxmltree: document structure; ti | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 246 | 10.8 |
| xml_large | rust-quick-xml: text; rust-roxmltree: document structure; ti | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 245 | 11.9 |
| xml_large | rust-quick-xml: text; rust-roxmltree: document structure; ti | tablao | 9/30 | latin1/doctype/depth1/plain | 0.00327 | 0.00182 | 0.00733 | 0.002 | 45 | 3.11 |
| xml_large | rust-quick-xml: text; rust-roxmltree: document structure; ti | tablao | 5/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 54 | 4.88 |
| xml_large | rust-quick-xml: text; rust-roxmltree: text; tinyxml2: reject | tablao | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 235 | 11.4 |
| xml_large | rust-quick-xml: text; tinyxml2: reject | tablao | 2/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 172 | 10.1 |
| xml_large | rust-roxmltree: document structure; rust-xml-rs: reject | tablao | 2/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 256 | 11.7 |
| xml_large | rust-roxmltree: document structure; tinyxml2: text | tablao | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 53 | 5.08 |
| xml_large | rust-roxmltree: reject; rust-xml-rs: reject; tinyxml2: eleme | tablao | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 208 | 11.2 |
| xml_large | rust-roxmltree: text; rust-xml-rs: reject; tinyxml2: reject | tablao | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 74 | 7.71 |
| xml_large | tinyxml2: attribute value | tablao | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 245 | 11.9 |
| xml_large | go-encoding/xml: attribute names; pugixml: attribute names;  | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 167 | 2.31 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 300 | 3.54 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: attribute  | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 47 | 0.883 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: crash [rus | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 275 | 3.08 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: crash [rus | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 71 | 1.11 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: crash [rus | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 172 | 2.22 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: crash [rus | tablao-noturns | 1/30 | latin1/subset/depth2/plain | 0.0014 | 0.000297 | 0.000692 | 0.00033 | 95 | 1.19 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: crash [rus | tablao-noturns | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 132 | 1.54 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao-noturns | 1/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 6 | 0.0427 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 257 | 2.5 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document p | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 285 | 2.91 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; rust | tablao-noturns | 1/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 131 | 1.52 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; rust | tablao-noturns | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 286 | 3.09 |
| xml_large | go-encoding/xml: comment; pugixml: document processing instr | tablao-noturns | 1/30 | utf8/none/depth2/ns | 0.0536 | 0.00716 | 0.0421 | 0.0255 | 223 | 2.89 |
| xml_large | go-encoding/xml: comment; pugixml: document processing instr | tablao-noturns | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 2 | 0.0804 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: crash [rust panic: | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 12 | 0.156 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: crash [rust panic: | tablao-noturns | 1/30 | latin1/none/depth2/ns | 0.00642 | 0.00179 | 0.00936 | 0.0028 | 230 | 2.95 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: crash [rust panic: | tablao-noturns | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 239 | 3.11 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: text; tinyxml2: re | tablao-noturns | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 140 | 1.51 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 10 | 0.183 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 51 | 0.715 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-noturns | 2/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 194 | 2.29 |
| xml_large | go-encoding/xml: document comment; pugixml: processing instr | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 170 | 1.94 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: crash [ru | tablao-noturns | 1/30 | latin1/doctype/depth3/ns | 0.00316 | 0.000105 | 0.00113 | 3.37e-05 | 73 | 1.06 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao-noturns | 2/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 229 | 2.42 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: document  | tablao-noturns | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 264 | 3.12 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 291 | 3.04 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 262 | 2.58 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 56 | 1.02 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-noturns | 1/30 | utf8/none/depth1/plain | 0.0177 | 0.0345 | 0.0518 | 0.0304 | 170 | 1.88 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 93 | 1.25 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: p | tablao-noturns | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 141 | 1.72 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 243 | 2.73 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 137 | 1.61 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: comment | tablao-noturns | 1/30 | utf8/none/depth2/ns | 0.0536 | 0.00716 | 0.0421 | 0.0255 | 135 | 1.92 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 24 | 0.421 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao-noturns | 2/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 43.5 | 0.628 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao-noturns | 2/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 161 | 2.1 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: reject; | tablao-noturns | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 299 | 3.12 |
| xml_large | go-encoding/xml: processing instruction; rust-quick-xml: cra | tablao-noturns | 1/30 | latin1/doctype/depth1/plain | 0.00327 | 0.00182 | 0.00733 | 0.002 | 287 | 2.7 |
| xml_large | go-encoding/xml: processing instruction; rust-quick-xml: pro | tablao-noturns | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 132 | 1.89 |
| xml_large | go-encoding/xml: processing instruction; rust-quick-xml: pro | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 118 | 1.67 |
| xml_large | go-encoding/xml: reject; java-sax: attribute value; pugixml: | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 135 | 1.56 |
| xml_large | go-encoding/xml: reject; java-sax: text; pugixml: text; rust | tablao-noturns | 1/30 | utf8/subset/depth3/plain | 0.00297 | 7.82e-05 | 0.000324 | 9.01e-07 | 3 | 0.047 |
| xml_large | go-encoding/xml: reject; java-sax: text; pugixml: text; rust | tablao-noturns | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 56 | 0.849 |
| xml_large | go-encoding/xml: reject; libxml2: attribute value; pugixml:  | tablao-noturns | 2/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 27 | 0.533 |
| xml_large | go-encoding/xml: reject; libxml2: attribute value; pugixml:  | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 295 | 3.53 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: att | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 243 | 2.48 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: doc | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 289 | 3.32 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 59 | 0.475 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao-noturns | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 144 | 1.76 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 40 | 0.691 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao-noturns | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 253 | 2.71 |
| xml_large | go-encoding/xml: reject; pugixml: attribute names; rust-quic | tablao-noturns | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 212 | 2.49 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 110 | 1.67 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 256 | 2.49 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-noturns | 1/30 | latin1/subset/depth2/plain | 0.0014 | 0.000297 | 0.000692 | 0.00033 | 125 | 1.5 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 96 | 1.24 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 218 | 2.55 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-noturns | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 160 | 1.86 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 216 | 2.54 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao-noturns | 2/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 222 | 2.57 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 23 | 0.379 |
| xml_large | go-encoding/xml: reject; pugixml: processing instruction; ru | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 48 | 0.819 |
| xml_large | go-encoding/xml: reject; pugixml: processing instruction; ru | tablao-noturns | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 250 | 2.8 |
| xml_large | go-encoding/xml: reject; pugixml: structure; rust-quick-xml: | tablao-noturns | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 62 | 0.994 |
| xml_large | go-encoding/xml: reject; pugixml: structure; rust-quick-xml: | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 99 | 1.41 |
| xml_large | go-encoding/xml: reject; pugixml: structure; rust-quick-xml: | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 203 | 2 |
| xml_large | go-encoding/xml: reject; pugixml: structure; rust-quick-xml: | tablao-noturns | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 74 | 1.12 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 213 | 2.72 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao-noturns | 2/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 248 | 3.01 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao-noturns | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 26 | 0.427 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao-noturns | 1/30 | latin1/subset/depth2/plain | 0.0014 | 0.000297 | 0.000692 | 0.00033 | 173 | 2.07 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 223 | 2.86 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 134 | 1.68 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao-noturns | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 76 | 1.04 |
| xml_large | go-encoding/xml: reject; rust-roxmltree: document comment; t | tablao-noturns | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 34 | 0.46 |
| xml_large | go-encoding/xml: text; rust-quick-xml: crash [rust panic: se | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 267 | 3.24 |
| xml_large | go-encoding/xml: text; rust-quick-xml: text; rust-roxmltree: | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 296 | 3.35 |
| xml_large | rust-quick-xml: attribute value; rust-roxmltree: document pr | tablao-noturns | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 59 | 0.833 |
| xml_large | rust-quick-xml: comment; rust-roxmltree: document processing | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 172 | 1.84 |
| xml_large | rust-quick-xml: document comment; rust-roxmltree: document p | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 98 | 1.33 |
| xml_large | rust-quick-xml: text; rust-xml-rs: reject; tinyxml2: reject | tablao-noturns | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 121 | 1.38 |
| xml_large | rust-roxmltree: reject; tinyxml2: document node count | tablao-noturns | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 54 | 0.846 |
| xml_large | expat: document processing instruction; java-sax: document p | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 178 | 1.57 |
| xml_large | go-encoding/xml: attribute names; pugixml: attribute names;  | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 61 | 0.583 |
| xml_large | go-encoding/xml: attribute names; rust-roxmltree: attribute  | tablao-nopartition | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 209 | 2.18 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao-nopartition | 1/30 | latin1/none/depth2/ns | 0.00642 | 0.00179 | 0.00936 | 0.0028 | 37 | 0.4 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 238 | 2.18 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 128 | 1.23 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 227 | 2.46 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao-nopartition | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 228 | 2.23 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao-nopartition | 3/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 157 | 1.61 |
| xml_large | go-encoding/xml: attribute value; pugixml: document processi | tablao-nopartition | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 93 | 0.843 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao-nopartition | 1/30 | latin1/doctype/depth1/plain | 0.00327 | 0.00182 | 0.00733 | 0.002 | 67 | 0.737 |
| xml_large | go-encoding/xml: attribute value; pugixml: processing instru | tablao-nopartition | 1/30 | latin1/none/depth4/ns | 0.00757 | 0.000151 | 0.00185 | 2.4e-06 | 58 | 0.59 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: attribute  | tablao-nopartition | 4/30 | latin1/none/depth2/ns | 0.00642 | 0.00179 | 0.00936 | 0.0028 | 187 | 1.92 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: comment; r | tablao-nopartition | 1/30 | latin1/doctype/depth1/plain | 0.00327 | 0.00182 | 0.00733 | 0.002 | 227 | 2.21 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: crash [rus | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 155 | 1.63 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: crash [rus | tablao-nopartition | 1/30 | latin1/none/depth2/plain | 0.000382 | 8.44e-05 | 0.000832 | 0.000501 | 42 | 0.36 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 125 | 1.2 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao-nopartition | 1/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 28 | 0.287 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document c | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 29 | 0.345 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document p | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 253 | 2.39 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; rust | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 162 | 1.78 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: text; tiny | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 143 | 1.51 |
| xml_large | go-encoding/xml: attribute value; rust-roxmltree: document c | tablao-nopartition | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 136 | 1.2 |
| xml_large | go-encoding/xml: attribute value; rust-roxmltree: document s | tablao-nopartition | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 152 | 1.63 |
| xml_large | go-encoding/xml: attribute value; tinyxml2: document node co | tablao-nopartition | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 190 | 1.88 |
| xml_large | go-encoding/xml: comment; pugixml: document processing instr | tablao-nopartition | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 49 | 0.545 |
| xml_large | go-encoding/xml: comment; pugixml: processing instruction; r | tablao-nopartition | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 198 | 2.25 |
| xml_large | go-encoding/xml: comment; pugixml: processing instruction; r | tablao-nopartition | 3/30 | utf8/none/depth1/ns | 0.0957 | 0.112 | 0.167 | 0.127 | 48 | 0.507 |
| xml_large | go-encoding/xml: comment; pugixml: processing instruction; r | tablao-nopartition | 1/30 | utf8/none/depth3/ns | 0.0318 | 0.00168 | 0.0152 | 0.00387 | 52 | 0.653 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: attribute value; r | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 34 | 0.38 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: comment; rust-roxm | tablao-nopartition | 1/30 | latin1/subset/depth2/plain | 0.0014 | 0.000297 | 0.000692 | 0.00033 | 48 | 0.529 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: comment; rust-roxm | tablao-nopartition | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 222 | 1.89 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: comment; rust-roxm | tablao-nopartition | 2/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 134 | 1.33 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: crash [rust panic: | tablao-nopartition | 1/30 | ascii/doctype/depth2/plain | 6.76e-05 | 0 | 2.46e-06 | 3.31e-06 | 288 | 2.66 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: crash [rust panic: | tablao-nopartition | 1/30 | latin1/doctype/depth1/plain | 0.00327 | 0.00182 | 0.00733 | 0.002 | 128 | 1.42 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: document comment;  | tablao-nopartition | 1/30 | latin1/doctype/depth1/plain | 0.00327 | 0.00182 | 0.00733 | 0.002 | 169 | 1.87 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: document comment;  | tablao-nopartition | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 287 | 2.91 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: document processin | tablao-nopartition | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 244 | 2.53 |
| xml_large | go-encoding/xml: comment; rust-roxmltree: document structure | tablao-nopartition | 3/30 | utf8/none/depth2/ns | 0.0536 | 0.00716 | 0.0421 | 0.0255 | 208 | 1.97 |
| xml_large | go-encoding/xml: comment; rust-roxmltree: reject; tinyxml2:  | tablao-nopartition | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 229 | 2.23 |
| xml_large | go-encoding/xml: comment; rust-roxmltree: text | tablao-nopartition | 1/30 | utf8/none/depth1/ns | 0.0957 | 0.112 | 0.167 | 0.127 | 40 | 0.445 |
| xml_large | go-encoding/xml: document comment; pugixml: attribute names; | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 106 | 0.962 |
| xml_large | go-encoding/xml: document comment; pugixml: attribute names; | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 299 | 2.83 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 10 | 0.168 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 248 | 2.66 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-nopartition | 1/30 | latin1/doctype/depth4/ns | 0.0105 | 5.04e-05 | 0.000669 | 0 | 206 | 2.09 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-nopartition | 2/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 76 | 0.842 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 289 | 3.11 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 294 | 3.09 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 270 | 2.48 |
| xml_large | go-encoding/xml: document comment; pugixml: document process | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 238 | 2.14 |
| xml_large | go-encoding/xml: document comment; pugixml: processing instr | tablao-nopartition | 2/30 | latin1/subset/depth3/ns | 0.00599 | 0.000224 | 0.000568 | 0 | 106 | 1.14 |
| xml_large | go-encoding/xml: document comment; pugixml: processing instr | tablao-nopartition | 1/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 142 | 1.7 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: attribute | tablao-nopartition | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 111 | 1.11 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: comment;  | tablao-nopartition | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 18 | 0.241 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: crash [ru | tablao-nopartition | 1/30 | ascii/none/depth1/ns | 0.00185 | 0.00105 | 0.00219 | 0.0016 | 225 | 2.21 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: crash [ru | tablao-nopartition | 1/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 283 | 3.03 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: crash [ru | tablao-nopartition | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 145 | 1.41 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: crash [ru | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 182 | 1.78 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 198 | 1.81 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao-nopartition | 2/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 119 | 1.31 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 200 | 2.17 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 201 | 1.8 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao-nopartition | 2/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 84 | 0.956 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 213 | 2.31 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 63 | 0.739 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 135 | 1.28 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 39 | 0.417 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: text; rus | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 91 | 0.936 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: document  | tablao-nopartition | 1/30 | utf8/none/depth2/ns | 0.0536 | 0.00716 | 0.0421 | 0.0255 | 242 | 2.1 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: document  | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 143 | 1.67 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: document  | tablao-nopartition | 1/30 | utf8/doctype/depth1/plain | 0.00747 | 0.00795 | 0.0289 | 0.0127 | 57 | 0.7 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: document  | tablao-nopartition | 1/30 | utf8/none/depth2/ns | 0.0536 | 0.00716 | 0.0421 | 0.0255 | 50 | 0.599 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: reject; r | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 37 | 0.378 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: reject; r | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 258 | 2.81 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 258 | 2.68 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 300 | 2.98 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 150 | 1.52 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-nopartition | 1/30 | latin1/none/depth2/ns | 0.00642 | 0.00179 | 0.00936 | 0.0028 | 20 | 0.271 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 93 | 1.02 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-nopartition | 2/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 226 | 2.25 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-nopartition | 2/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 168 | 1.9 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-nopartition | 2/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 175 | 1.86 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 50 | 0.491 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: p | tablao-nopartition | 1/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 290 | 2.91 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 158 | 1.48 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 79 | 0.893 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao-nopartition | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 268 | 2.68 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 40 | 0.389 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 63 | 0.722 |
| xml_large | go-encoding/xml: document processing instruction; rust-quick | tablao-nopartition | 2/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 244 | 2.68 |
| xml_large | go-encoding/xml: document processing instruction; rust-roxml | tablao-nopartition | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 191 | 2.05 |
| xml_large | go-encoding/xml: document structure; pugixml: document proce | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 229 | 2.05 |
| xml_large | go-encoding/xml: document structure; pugixml: document proce | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 193 | 1.96 |
| xml_large | go-encoding/xml: document structure; pugixml: document proce | tablao-nopartition | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 23 | 0.212 |
| xml_large | go-encoding/xml: document structure; rust-quick-xml: documen | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 193 | 1.91 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao-nopartition | 2/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 160 | 1.78 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 252 | 2.88 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 243 | 2.78 |
| xml_large | go-encoding/xml: document structure; rust-xml-rs: reject; ti | tablao-nopartition | 2/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 167 | 1.48 |
| xml_large | go-encoding/xml: processing instruction; pugixml: processing | tablao-nopartition | 1/30 | utf8/none/depth2/plain | 0.00312 | 0.000373 | 0.00324 | 0.00393 | 167 | 1.95 |
| xml_large | go-encoding/xml: processing instruction; rust-quick-xml: cra | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 267 | 2.74 |
| xml_large | go-encoding/xml: processing instruction; rust-quick-xml: pro | tablao-nopartition | 1/30 | latin1/none/depth2/ns | 0.00642 | 0.00179 | 0.00936 | 0.0028 | 215 | 2.18 |
| xml_large | go-encoding/xml: reject; java-sax: attribute value; pugixml: | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 54 | 0.643 |
| xml_large | go-encoding/xml: reject; java-sax: attribute value; pugixml: | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 79 | 0.734 |
| xml_large | go-encoding/xml: reject; java-sax: attribute value; pugixml: | tablao-nopartition | 2/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 82.5 | 0.872 |
| xml_large | go-encoding/xml: reject; java-sax: attribute value; pugixml: | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 233 | 2.12 |
| xml_large | go-encoding/xml: reject; java-sax: text; pugixml: text; rust | tablao-nopartition | 2/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 190 | 2.1 |
| xml_large | go-encoding/xml: reject; libxml2: attribute value; pugixml:  | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 231 | 2.1 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: att | tablao-nopartition | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 185 | 1.85 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao-nopartition | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 289 | 3.29 |
| xml_large | go-encoding/xml: reject; libxml2: element name; pugixml: tex | tablao-nopartition | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 249 | 2.6 |
| xml_large | go-encoding/xml: reject; pugixml: attribute names; rust-quic | tablao-nopartition | 1/30 | utf8/subset/depth3/ns | 0.0552 | 0.0011 | 0.00293 | 3e-07 | 24 | 0.322 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 180 | 1.85 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 272 | 3.09 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 113 | 1.24 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 69 | 0.821 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-nopartition | 1/30 | latin1/subset/depth1/ns | 0.0322 | 0.0113 | 0.00671 | 0.000797 | 83 | 0.944 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-nopartition | 1/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 298 | 3.3 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 217 | 2.28 |
| xml_large | go-encoding/xml: reject; pugixml: attribute value; rust-quic | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 71 | 0.718 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 108 | 1.15 |
| xml_large | go-encoding/xml: reject; pugixml: document processing instru | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 77 | 0.788 |
| xml_large | go-encoding/xml: reject; pugixml: processing instruction; ru | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 117 | 1.12 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao-nopartition | 1/30 | latin1/subset/depth2/plain | 0.0014 | 0.000297 | 0.000692 | 0.00033 | 88 | 0.922 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao-nopartition | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 253 | 2.43 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao-nopartition | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 233 | 2.43 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | tablao-nopartition | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 158 | 1.63 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao-nopartition | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 155 | 1.83 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao-nopartition | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 255 | 2.8 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao-nopartition | 1/30 | utf8/subset/depth2/plain | 0.00465 | 0.00121 | 0.00353 | 0.00282 | 276 | 3.19 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: reje | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 237 | 2.46 |
| xml_large | go-encoding/xml: reject; rust-roxmltree: document processing | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 118 | 1.09 |
| xml_large | go-encoding/xml: text; pugixml: document processing instruct | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 19 | 0.208 |
| xml_large | go-encoding/xml: text; pugixml: document processing instruct | tablao-nopartition | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 43 | 0.49 |
| xml_large | go-encoding/xml: text; pugixml: document processing instruct | tablao-nopartition | 1/30 | latin1/doctype/depth4/ns | 0.0105 | 5.04e-05 | 0.000669 | 0 | 126 | 1.36 |
| xml_large | go-encoding/xml: text; pugixml: processing instruction; rust | tablao-nopartition | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 153 | 1.56 |
| xml_large | go-encoding/xml: text; pugixml: processing instruction; rust | tablao-nopartition | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 215 | 2.23 |
| xml_large | go-encoding/xml: text; rust-quick-xml: attribute value; rust | tablao-nopartition | 1/30 | latin1/none/depth3/ns | 0.0317 | 0.000411 | 0.00321 | 0.000245 | 188 | 2.04 |
| xml_large | go-encoding/xml: text; rust-quick-xml: crash [rust panic: se | tablao-nopartition | 1/30 | latin1/doctype/depth3/plain | 3.82e-05 | 1.55e-06 | 5.1e-05 | 5.11e-06 | 280 | 2.58 |
| xml_large | go-encoding/xml: text; rust-quick-xml: crash [rust panic: se | tablao-nopartition | 1/30 | latin1/none/depth2/ns | 0.00642 | 0.00179 | 0.00936 | 0.0028 | 34 | 0.311 |
| xml_large | go-encoding/xml: text; rust-quick-xml: crash [rust panic: se | tablao-nopartition | 1/30 | latin1/subset/depth4/ns | 0.0208 | 9.92e-05 | 0.000327 | 0 | 82 | 0.953 |
| xml_large | go-encoding/xml: text; rust-quick-xml: text; rust-roxmltree: | tablao-nopartition | 1/30 | latin1/none/depth4/ns | 0.00757 | 0.000151 | 0.00185 | 2.4e-06 | 104 | 1.33 |
| xml_large | go-encoding/xml: text; rust-quick-xml: text; rust-roxmltree: | tablao-nopartition | 1/30 | latin1/subset/depth2/plain | 0.0014 | 0.000297 | 0.000692 | 0.00033 | 243 | 2.53 |
| xml_large | go-encoding/xml: text; tinyxml2: reject | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 283 | 3.13 |
| xml_large | rust-quick-xml: attribute value; rust-roxmltree: document pr | tablao-nopartition | 1/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 290 | 2.98 |
| xml_large | rust-quick-xml: attribute value; rust-xml-rs: reject; tinyxm | tablao-nopartition | 1/30 | latin1/subset/depth2/ns | 0.0189 | 0.00106 | 0.00186 | 0.000107 | 232 | 2.47 |
| xml_large | rust-quick-xml: comment; tinyxml2: reject | tablao-nopartition | 1/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 291 | 3.08 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 265 | 2.44 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 138 | 1.65 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | tablao-nopartition | 2/30 | ascii/subset/depth1/plain | 0.000817 | 0.000518 | 0.00179 | 0.00618 | 246 | 2.51 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 34 | 0.44 |
| xml_large | rust-quick-xml: document comment; rust-roxmltree: document s | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 138 | 1.34 |
| xml_large | rust-quick-xml: document processing instruction; rust-xml-rs | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 194 | 2.12 |
| xml_large | rust-roxmltree: document processing instruction; rust-xml-rs | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 89 | 1.01 |
| xml_large | rust-roxmltree: document processing instruction; tinyxml2: d | tablao-nopartition | 2/30 | utf8/subset/depth1/ns | 0.0713 | 0.0479 | 0.0382 | 0.00698 | 235 | 2.43 |
| xml_large | rust-roxmltree: reject; rust-xml-rs: attribute names; tinyxm | tablao-nopartition | 1/30 | utf8/subset/depth2/ns | 0.0597 | 0.0042 | 0.00972 | 0.00109 | 32 | 0.3 |
| xml_large | rust-roxmltree: reject; rust-xml-rs: attribute names; tinyxm | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 10 | 0.146 |
| xml_large | rust-roxmltree: reject; rust-xml-rs: reject; tinyxml2: docum | tablao-nopartition | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 71 | 0.652 |
| xml_large | tinyxml2: element name | tablao-nopartition | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 77 | 0.757 |
| xml_large | go-encoding/xml: attribute value; rust-quick-xml: document p | fandango | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 143 | 0.268 |
| xml_large | go-encoding/xml: comment; rust-quick-xml: crash [rust panic: | fandango | 1/30 | ascii/none/depth2/ns | 0.000597 | 4.65e-06 | 2.15e-05 | 0.000167 | 137 | 0.311 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: crash [ru | fandango | 1/30 | latin1/none/depth2/ns | 0.00642 | 0.00179 | 0.00936 | 0.0028 | 175 | 0.489 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: document  | fandango | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 6 | 0.0456 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: text; rus | fandango | 1/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 251 | 0.773 |
| xml_large | go-encoding/xml: document comment; rust-quick-xml: text; rus | fandango | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 52 | 0.0808 |
| xml_large | go-encoding/xml: document comment; rust-roxmltree: document  | fandango | 1/30 | utf8/doctype/depth2/ns | 0.0301 | 0.00185 | 0.0151 | 0.00619 | 8 | 0.0352 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | fandango | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 124 | 0.23 |
| xml_large | go-encoding/xml: document processing instruction; pugixml: d | fandango | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 186 | 0.405 |
| xml_large | go-encoding/xml: document processing instruction; tinyxml2:  | fandango | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 74 | 0.169 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | fandango | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 96 | 0.151 |
| xml_large | go-encoding/xml: document structure; rust-roxmltree: documen | fandango | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 56 | 0.104 |
| xml_large | go-encoding/xml: document structure; rust-xml-rs: reject; ti | fandango | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 73 | 0.166 |
| xml_large | go-encoding/xml: reject; pugixml: text; rust-quick-xml: cras | fandango | 1/30 | ascii/subset/depth1/plain | 0.000817 | 0.000518 | 0.00179 | 0.00618 | 140 | 0.372 |
| xml_large | go-encoding/xml: text; rust-quick-xml: processing instructio | fandango | 1/30 | latin1/none/depth1/plain | 0.00183 | 0.0074 | 0.0133 | 0.00414 | 257 | 0.692 |
| xml_large | go-encoding/xml: text; tinyxml2: text | fandango | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 105 | 0.258 |
| xml_large | rust-quick-xml: attribute value; rust-roxmltree: document st | fandango | 1/30 | latin1/doctype/depth2/ns | 0.00979 | 0.000449 | 0.0033 | 0.000716 | 112 | 0.253 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | fandango | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 229 | 0.537 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | fandango | 1/30 | ascii/subset/depth1/plain | 0.000817 | 0.000518 | 0.00179 | 0.00618 | 115 | 0.277 |
| xml_large | rust-quick-xml: crash [rust panic: set_encoding() called aft | fandango | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 277 | 0.854 |
| xml_large | rust-quick-xml: document comment; rust-xml-rs: reject; tinyx | fandango | 1/30 | latin1/subset/depth2/plain | 0.0014 | 0.000297 | 0.000692 | 0.00033 | 245 | 0.578 |
| xml_large | rust-quick-xml: document comment; tinyxml2: document comment | fandango | 1/30 | latin1/none/depth1/ns | 0.0107 | 0.0254 | 0.0363 | 0.0167 | 219 | 0.612 |
| xml_large | rust-quick-xml: document processing instruction; tinyxml2: d | fandango | 1/30 | latin1/doctype/depth3/plain | 3.82e-05 | 1.55e-06 | 5.1e-05 | 5.11e-06 | 220 | 0.613 |
| xml_large | rust-roxmltree: document structure; rust-xml-rs: reject; tin | fandango | 1/30 | latin1/subset/depth1/plain | 0.00742 | 0.0167 | 0.0312 | 0.0197 | 31 | 0.0684 |

### Reader population

Distinct deviations within each arm's first 30, 120 and 300 inputs (medians over seeds). A deviation is one reader and how it departs: a rejection with its cause, a departure from the majority on one field, a wrong type. Seeds 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29. A reader's value is judged against the majority of all readers of the same input.

| subject | tablao 30 / 120 / 300 | tablao-noturns 30 / 120 / 300 | tablao-nopartition 30 / 120 / 300 | fandango 30 / 120 / 300 |
|---|---:|---:|---:|---:|
| png_large | 4 / 4 / 4 | 4 / 4 / 4 | 2 / 2 / 2 | 0 / 0 / 0 |
| bmp_large | 13 / 14 / 14 | 12 / 14 / 14 | 0 / 0 / 0 | 0 / 0 / 0 |
| tga_large | 6 / 6 / 6 | 6 / 6 / 6 | 5 / 5 / 5 | 0 / 0 / 0 |
| cbor_large | 27 / 36 / 43 | 22 / 33 / 37.5 | 25 / 36 / 42 | 24 / 34 / 41 |
| tar_large | 16 / 18 / 21 | 16 / 18 / 20 | 16 / 18 / 20.5 | 13 / 13 / 13 |
| wave_large | 34 / 39 / 39 | 33 / 39 / 39 | 28 / 30.5 / 30.5 | 7 / 7 / 7 |
| json_large | 25 / 30 / 32 | 21.5 / 27.5 / 30 | 24 / 28.5 / 32 | 20 / 26 / 27 |
| xml_large | 41 / 52 / 58 | 34 / 48 / 54 | 36.5 / 53 / 58 | 25 / 36.5 / 44 |

- Tablao against tablao-noturns on deviations@30: 5 wins, 3 ties, 0 losses
- Tablao against tablao-noturns on deviations@120: 2 wins, 6 ties, 0 losses
- Tablao against tablao-noturns on deviations@300: 3 wins, 5 ties, 0 losses
- Tablao against tablao-nopartition on deviations@30: 6 wins, 2 ties, 0 losses
- Tablao against tablao-nopartition on deviations@120: 4 wins, 4 ties, 0 losses
- Tablao against tablao-nopartition on deviations@300: 4 wins, 4 ties, 0 losses
- Tablao against fandango on deviations@30: 8 wins, 0 ties, 0 losses
- Tablao against fandango on deviations@120: 8 wins, 0 ties, 0 losses
- Tablao against fandango on deviations@300: 8 wins, 0 ties, 0 losses

Over every subject and seed, Tablao against tablao-noturns: 30 inputs 136 more, 38 fewer, 66 equal (sign test p = 3.86e-14); 120 inputs 96 more, 40 fewer, 104 equal (sign test p = 1.74e-06); 300 inputs 98 more, 34 fewer, 108 equal (sign test p = 2.23e-08).
Over every subject and seed, Tablao against tablao-nopartition: 30 inputs 182 more, 39 fewer, 19 equal (sign test p = 2.81e-23); 120 inputs 176 more, 49 fewer, 15 equal (sign test p = 5.35e-18); 300 inputs 169 more, 50 fewer, 21 equal (sign test p = 2.68e-16).
Over every subject and seed, Tablao against fandango: 30 inputs 228 more, 8 fewer, 4 equal (sign test p = 3.97e-57); 120 inputs 219 more, 11 fewer, 10 equal (sign test p = 2.28e-51); 300 inputs 229 more, 7 fewer, 4 equal (sign test p = 1.38e-58).

#### New deviations from a new class (readers)

Within a run, each input of a declared class the run has not produced yet (first, from input 2 on) beside the nearest earlier and the nearest later input of a class the run has (before, after). Per subject and over all subjects (all) on the arms that leave the class to chance, then per arm; Tablao's turns give every seed the same schedule of new classes, so there position is not controlled (not identified). Comparisons: the inputs of a new class with both neighbours (after input 30). The rates of a new deviation: the input exposes a reader signature that no earlier input of the run exposes, over all positions and after input 30; the risk ratios of first against before and after with seed bootstrap 95% intervals; the runs where the first input wins more discordant pairs against the earlier one than it loses, with the two-sided sign p (Holm over the subjects in their rows); the Mantel-Haenszel odds ratio of first against seen-class inputs by run and position bin (2-5, 6-10, 11-20, 21-40, 41-80, 81-160, 161-300), and with the largest input so far as a further stratum (size); the same odds ratio when each run's classes are paired with another seed's outcomes (mismatched seeds, median and 95% range of the draws); and of the new deviations after input 30, the share inputs of a new class reach first against the share their positions predict. The readers ran on the first 300 inputs.

| subject | k | outcome | runs | comparisons (after 30) | first / before / after % | after 30: first / before / after % | RR before | RR after | runs up/down (p) | MH OR | MH OR, size | mismatched seeds | new after 30 via first / expected % |
|---|---:|---|---:|---:|---|---|---|---|---|---|---|---|---|
| png_large | 30 | deviations | 59 | 717 (307) | 4.7 / 2.6 / 1.5 | 0.0 / 0.0 / 0.7 | 1.79 [0.865, 10.3] | 3.09 [1.43, inf] | 22/4 (0.000534) | 4.4 [2.44, 11.4] | 5.31 [2.87, 15] | 1.05 [0.591, 2] | 0.0 / 7.6 |
| bmp_large | 64 | deviations | 30 | 1572 (1160) | 8.5 / 1.3 / 3.9 | 4.5 / 0.5 / 1.4 | 6.65 [3.24, 32] | 2.18 [1.22, 6.24] | 27/2 (3.44e-06) | 6.62 [4.21, 12.2] | 7.22 [4.76, 12.7] | 1.13 [0.807, 1.61] | 74.4 / 42.0 |
| tga_large | 56 | deviations | 65 | 1818 (1175) | 4.6 / 0.3 / 0.4 | 0.8 / 0.0 / 0.0 | 13.8 [7.64, 42] | 10.4 [4.62, 87] | 52/0 (3.11e-15) | 13.1 [7.91, 29.6] | 14.1 [7.72, 37.1] | 1.1 [0.749, 1.61] | 90.9 / 27.8 |
| cbor_large | 32 | deviations | 90 | 1780 (975) | 25.7 / 14.2 / 15.2 | 17.7 / 8.0 / 8.0 | 1.81 [1.48, 2.26] | 1.69 [1.46, 1.96] | 63/19 (3.44e-06) | 2.4 [2.06, 2.76] | 2.16 [1.85, 2.5] | 1.07 [0.914, 1.25] | 17.3 / 8.3 |
| tar_large | 39 | deviations | 90 | 2463 (1391) | 6.6 / 3.2 / 2.9 | 2.3 / 2.3 / 1.4 | 2.04 [1.38, 3.09] | 2.3 [1.71, 3.24] | 63/15 (1.5e-07) | 2.16 [1.66, 2.75] | 2.14 [1.6, 2.76] | 1.08 [0.85, 1.37] | 14.0 / 12.5 |
| wave_large | 60 | deviations | 88 | 1781 (1074) | 27.8 / 2.0 / 0.9 | 12.8 / 0.6 / 0.1 | 14.2 [7.27, 50.2] | 31 [16.5, 91.1] | 73/1 (6.35e-20) | 31.7 [21.8, 49.8] | 31.8 [22.3, 48.8] | 1.07 [0.867, 1.32] | 88.2 / 30.5 |
| json_large | 28 | deviations | 90 | 1556 (674) | 17.7 / 7.7 / 8.4 | 9.5 / 3.9 / 3.9 | 2.29 [1.85, 2.93] | 2.1 [1.66, 2.77] | 71/12 (1.2e-10) | 2.78 [2.4, 3.25] | 2.29 [1.91, 2.75] | 1.06 [0.873, 1.29] | 12.5 / 8.0 |
| xml_large | 73 | deviations | 90 | 1745 (1088) | 23.2 / 9.1 / 7.7 | 13.9 / 3.5 / 4.1 | 2.56 [2.05, 3.35] | 3 [2.59, 3.56] | 77/10 (3.55e-13) | 3.54 [3.08, 4.14] | 3.12 [2.67, 3.69] | 1.03 [0.861, 1.21] | 20.5 / 8.2 |
| all | - | deviations | 602 | 13432 (7844) | 15.2 / 5.1 / 5.2 | 7.9 / 2.4 / 2.4 | 2.97 [2.63, 3.38] | 2.91 [2.62, 3.25] | 448/63 (1.39e-72) | 3.83 [3.55, 4.12] | 3.56 [3.3, 3.86] | 1.06 [0.982, 1.15] | 22.4 / 10.3 |
| fandango | - | deviations | 153 | 2349 (1203) | 19.5 / 7.5 / 7.2 | 12.8 / 3.6 / 5.3 | 2.6 [2.12, 3.27] | 2.71 [2.26, 3.31] | 110/12 (5.47e-21) | 3.98 [3.45, 4.63] | 3.46 [2.97, 4.06] | 1.05 [0.886, 1.24] | 22.0 / 7.7 |
| tablao-nopartition | - | deviations | 209 | 3507 (1815) | 19.1 / 8.0 / 8.5 | 7.5 / 4.4 / 3.8 | 2.4 [2.02, 2.91] | 2.25 [1.92, 2.7] | 139/28 (6.84e-19) | 2.78 [2.46, 3.12] | 2.63 [2.31, 3.01] | 1.06 [0.933, 1.21] | 15.1 / 10.7 |
| tablao-noturns | - | deviations | 240 | 7576 (4826) | 12.1 / 3.1 / 3.1 | 6.8 / 1.3 / 1.1 | 3.91 [3.15, 4.91] | 3.86 [3.08, 4.94] | 199/23 (3.68e-36) | 5.15 [4.61, 5.76] | 4.91 [4.38, 5.5] | 1.07 [0.947, 1.22] | 29.3 / 11.8 |
| tablao (not identified) | - | deviations | 240 | 4532 (3088) | 11.2 / 10.5 / 8.8 | 3.4 / 1.5 / 2.3 | 1.06 [0.946, 1.21] | 1.27 [1.1, 1.48] | 70/50 (0.0824) | 1.95 [1.75, 2.2] | 2.03 [1.81, 2.28] | 1.78 [1.64, 1.93] | 19.4 / 16.8 |

- Deviations, averaged over 8 subjects: inputs of a new class reach 39.7% of the new outcomes after input 30 first, against 18.1% expected from their positions; above it in 7 subjects

#### Signatures only one arm exposes (readers)

Per signature that one main arm exposes within 300 inputs in some seed and no other main arm in any: the seeds that expose it, the declared class of the first exposing input (the most common over those seeds), each main arm's share of inputs in that class (RQ2's frequencies), and the median position and seconds after setup of the first exposing input.

| subject | signature | arm | seeds | class | tablao share | tablao-noturns share | tablao-nopartition share | fandango share | first at input | first after s |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| bmp_large | signature 126 | tablao-noturns | 1/30 | 124/4/rle4/bottom-up | 0.031 | 0.0337 | - | - | 259 | 236 |
| cbor_large | signature 001 | tablao | 1/30 | map/3/indefinite | 0.0202 | 0.00221 | 0.0256 | 0.029 | 264 | 2.52 |
| cbor_large | signature 051 | tablao | 2/30 | map/1/indefinite | 0.0811 | 0.0392 | 0.0686 | 0.0387 | 212 | 1.65 |
| cbor_large | signature 100 | tablao | 1/30 | map/4/indefinite | 0.00347 | 0.000451 | 0.0142 | 0.0157 | 152 | 1.23 |
| cbor_large | signature 127 | tablao | 3/30 | map/1/indefinite | 0.0811 | 0.0392 | 0.0686 | 0.0387 | 183 | 1.52 |
| cbor_large | signature 215 | tablao | 1/30 | array/4/indefinite | 0.00407 | 0.000416 | 0.0107 | 0.0178 | 196 | 1.59 |
| cbor_large | signature 312 | tablao | 1/30 | map/2/indefinite | 0.109 | 0.0157 | 0.0527 | 0.0433 | 246 | 1.71 |
| cbor_large | signature 159 | tablao-noturns | 1/30 | map/1/indefinite | 0.0811 | 0.0392 | 0.0686 | 0.0387 | 108 | 0.213 |
| cbor_large | signature 049 | tablao-nopartition | 1/30 | map/3/indefinite | 0.0202 | 0.00221 | 0.0256 | 0.029 | 184 | 0.426 |
| cbor_large | signature 098 | tablao-nopartition | 1/30 | map/3/indefinite | 0.0202 | 0.00221 | 0.0256 | 0.029 | 295 | 4.22 |
| cbor_large | signature 119 | tablao-nopartition | 1/30 | map/2/indefinite | 0.109 | 0.0157 | 0.0527 | 0.0433 | 162 | 0.7 |
| cbor_large | signature 171 | tablao-nopartition | 1/30 | map/2/indefinite | 0.109 | 0.0157 | 0.0527 | 0.0433 | 119 | 0.274 |
| cbor_large | signature 199 | tablao-nopartition | 1/30 | map/2/indefinite | 0.109 | 0.0157 | 0.0527 | 0.0433 | 204 | 0.54 |
| cbor_large | signature 265 | tablao-nopartition | 1/30 | map/3/indefinite | 0.0202 | 0.00221 | 0.0256 | 0.029 | 247 | 0.756 |
| cbor_large | signature 025 | fandango | 1/30 | map/4/indefinite | 0.00347 | 0.000451 | 0.0142 | 0.0157 | 194 | 0.249 |
| cbor_large | signature 131 | fandango | 1/30 | map/2/indefinite | 0.109 | 0.0157 | 0.0527 | 0.0433 | 264 | 0.363 |
| cbor_large | signature 148 | fandango | 1/30 | map/2/indefinite | 0.109 | 0.0157 | 0.0527 | 0.0433 | 161 | 0.179 |
| cbor_large | signature 236 | fandango | 1/30 | map/3/indefinite | 0.0202 | 0.00221 | 0.0256 | 0.029 | 130 | 0.141 |
| cbor_large | signature 247 | fandango | 1/30 | map/2/indefinite | 0.109 | 0.0157 | 0.0527 | 0.0433 | 83 | 0.0824 |
| cbor_large | signature 280 | fandango | 1/30 | map/4/indefinite | 0.00347 | 0.000451 | 0.0142 | 0.0157 | 251 | 0.291 |
| cbor_large | signature 310 | fandango | 1/30 | map/3/indefinite | 0.0202 | 0.00221 | 0.0256 | 0.029 | 75 | 0.0776 |
| json_large | signature 178 | tablao | 1/30 | object/2/escaped | 0.141 | 0.027 | 0.0683 | 0.0784 | 13 | 0.0618 |
| json_large | signature 225 | tablao | 3/30 | array/3/plain | 0.0199 | 0.00166 | 0.00725 | 0.00833 | 151 | 1.15 |
| json_large | signature 278 | tablao-nopartition | 1/30 | object/2/escaped | 0.141 | 0.027 | 0.0683 | 0.0784 | 197 | 0.23 |
| tar_large | signature 022 | tablao | 1/30 | pax/blockdev/short | 0.0363 | 0.0137 | 0.00364 | 0 | 240 | 91.7 |
| tar_large | signature 026 | tablao | 1/30 | pax/blockdev/short | 0.0363 | 0.0137 | 0.00364 | 0 | 240 | 91.7 |
| tar_large | signature 086 | tablao | 1/30 | v7/symlink/short | 0.0376 | 0.0543 | 0.0549 | 0.0614 | 37 | 11.1 |
| tar_large | signature 163 | tablao | 1/30 | pax/blockdev/short | 0.0363 | 0.0137 | 0.00364 | 0 | 240 | 91.7 |
| tar_large | signature 219 | tablao | 1/30 | pax/symlink/short | 0.0747 | 0.124 | 0.0446 | 0 | 72 | 34.2 |
| tar_large | signature 240 | tablao | 1/30 | pax/blockdev/short | 0.0363 | 0.0137 | 0.00364 | 0 | 240 | 91.7 |
| tar_large | signature 279 | tablao | 2/30 | v7/file/short | 0.0436 | 0.118 | 0.0901 | 0.132 | 250 | 103 |
| tar_large | signature 296 | tablao | 1/30 | pax/blockdev/short | 0.0363 | 0.0137 | 0.00364 | 0 | 240 | 91.7 |
| tar_large | signature 050 | tablao-noturns | 1/30 | v7/directory/short | 0.0446 | 0.0748 | 0.119 | 0.117 | 58 | 22 |
| tar_large | signature 066 | tablao-noturns | 1/30 | v7/directory/short | 0.0446 | 0.0748 | 0.119 | 0.117 | 47 | 17.1 |
| tar_large | signature 140 | tablao-noturns | 1/30 | v7/file/short | 0.0436 | 0.118 | 0.0901 | 0.132 | 283 | 104 |
| tar_large | signature 142 | tablao-nopartition | 1/30 | v7/symlink/short | 0.0376 | 0.0543 | 0.0549 | 0.0614 | 232 | 48.6 |
| tar_large | signature 164 | tablao-nopartition | 1/30 | v7/symlink/short | 0.0376 | 0.0543 | 0.0549 | 0.0614 | 79 | 14.2 |
| tar_large | signature 016 | fandango | 1/30 | v7/file/short | 0.0436 | 0.118 | 0.0901 | 0.132 | 132 | 5.13 |
| tar_large | signature 039 | fandango | 2/30 | v7/file/short | 0.0436 | 0.118 | 0.0901 | 0.132 | 186 | 7.2 |
| xml_large | signature 094 | tablao | 1/30 | utf8/subset/depth4/ns | 0.0858 | 0.000453 | 0.00161 | 0 | 275 | 11.4 |
| xml_large | signature 181 | tablao | 2/30 | latin1/doctype/depth1/ns | 0.0157 | 0.00526 | 0.013 | 0.00568 | 140 | 6.5 |
| xml_large | signature 258 | tablao | 2/30 | utf8/none/depth3/ns | 0.0318 | 0.00168 | 0.0152 | 0.00387 | 134 | 6.23 |
| xml_large | signature 252 | fandango | 1/30 | utf8/subset/depth1/plain | 0.0173 | 0.0662 | 0.147 | 0.175 | 38 | 0.0674 |

### Confirmed defects of the implementations

No triage file given (`--triage`).

## Checks

The coverage check compares per-input unions with stored batched LLVM summaries. LLVM summaries select the best-covered function instantiation; the union includes outcomes across instantiations, notably in Expat. Parser process state can also affect batch totals. A difference alone is not a failed measurement.

- Labels: 1680 units and arms checked against the records' class counts, all equal
- Branch sides of bmp_large: 0 of 240 run prefixes differ from the records' branches
- Branch sides of cbor_large: 0 of 480 run prefixes differ from the records' branches
- Branch sides of json_large: 0 of 480 run prefixes differ from the records' branches
- Branch sides of png_large: 0 of 209 run prefixes differ from the records' branches
- Branch sides of tar_large: 84 of 480 run prefixes differ from the records' branches
- Branch sides of tga_large: 0 of 378 run prefixes differ from the records' branches
- Branch sides of wave_large: 0 of 404 run prefixes differ from the records' branches
- Branch sides of xml_large: 480 of 480 run prefixes differ from the records' branches
