
## bmp_large: k = 64 observed classes, ceiling 506.7 s; Peach on 30 seeds

Peach run: 600 s; primary generators' long view: 600 s.

| generator | top share | evenness | valid in 300 | missed in 300 | never in 300 | valid by run end | missed by run end | never by run end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| peach | 0.85 | 0.172 | 156 | 56 | 47 | 183 | 56 | 47 |
| tablao | 0.0311 | 0.984 | 300 | 1 | 0 | 690 | 0 | 0 |
| tablao-noturns | 0.0359 | 0.979 | 300 | 2 | 0 | 605 | 0 | 0 |
| tablao-nopartition | - | - | 0 | 64 | 64 | 0 | 64 | 64 |
| fandango | - | - | 0 | 64 | 64 | 0 | 64 | 64 |

Classes among the first n valid inputs (Peach: median over its seeds; the others: the paper's observed curves):

| n | peach | tablao | tablao-noturns | tablao-nopartition | fandango |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 1 | 0 | 0 |
| 2 | 1 | 2 | 2 | - | - |
| 3 | 1 | 3 | 3 | - | - |
| 5 | 2 | 5 | 5 | - | - |
| 8 | 2 | 8 | 8 | - | - |
| 12 | 3 | 12 | 11 | - | - |
| 16 | 3 | 16 | 15 | - | - |
| 20 | 3 | 20 | 17 | - | - |
| 25 | 3.5 | 25 | 21 | - | - |
| 30 | 4 | 30 | 24 | - | - |
| 40 | 5 | 36 | 29.5 | - | - |
| 50 | 5 | 41 | 35 | - | - |
| 60 | 6 | 43.5 | 38 | - | - |
| 80 | 6 | 50 | 44.5 | - | - |
| 100 | 7 | 54 | 50 | - | - |
| 120 | 7 | 56 | 53.5 | - | - |

Peach: 2068.5 inputs in 600 s (median), validity 0.0889; most common classes over all seeds: 40/1/rgb/bottom-up 4723, 40/1/rgb/top-down 160, 40/8/rgb/bottom-up 143, 40/32/rgb/bottom-up 131, 40/24/rgb/bottom-up 129

## cbor_large: k = 32 observed classes, ceiling 120.0 s; Peach on 30 seeds

Peach run: 600 s; primary generators' long view: 600 s.

| generator | top share | evenness | valid in 300 | missed in 300 | never in 300 | valid by run end | missed by run end | never by run end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| peach | 0.914 | 0.11 | 6 | 31 | 28 | 29.5 | 29 | 25 |
| tablao | 0.127 | 0.857 | 300 | 4 | 2 | 74888 | 0 | 0 |
| tablao-noturns | 0.154 | 0.75 | 300 | 9 | 3 | 202118 | 1 | 0 |
| tablao-nopartition | 0.0822 | 0.899 | 300 | 4 | 1 | 207132 | 0 | 0 |
| fandango | 0.103 | 0.908 | 300 | 5 | 1 | 239368 | 0 | 0 |

Classes among the first n valid inputs (Peach: median over its seeds; the others: the paper's observed curves):

| n | peach | tablao | tablao-noturns | tablao-nopartition | fandango |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 1 | 1 | 1 |
| 2 | 1 | 2 | 2 | 2 | 2 |
| 3 | 1 | 3 | 3 | 3 | 3 |
| 5 | 1 | 4 | 4 | 5 | 5 |
| 8 | 1 | 7 | 6 | 8 | 7 |
| 12 | 2 | 10 | 8 | 11 | 9 |
| 16 | 2 | 13 | 9.5 | 13 | 11 |
| 20 | 2 | 13 | 11 | 15 | 12 |

Peach: 347.5 inputs in 600 s (median), validity 0.0844; most common classes over all seeds: uint 815, nint 40, simple 31, bytes/definite 2, map/1/definite 2

## json_large: k = 28 observed classes, ceiling 120.0 s; Peach on 30 seeds

Peach run: 600 s; primary generators' long view: 600 s.

| generator | top share | evenness | valid in 300 | missed in 300 | never in 300 | valid by run end | missed by run end | never by run end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| peach | 0.994 | 0.0105 | 76 | 27 | 25 | 383 | 26 | 25 |
| tablao | 0.141 | 0.868 | 300 | 2 | 0 | 75117.5 | 0 | 0 |
| tablao-noturns | 0.175 | 0.816 | 300 | 5 | 0 | 216500 | 0 | 0 |
| tablao-nopartition | 0.112 | 0.89 | 300 | 3 | 1 | 437781 | 0 | 0 |
| fandango | 0.103 | 0.89 | 300 | 5 | 1 | 468877 | 0 | 0 |

Classes among the first n valid inputs (Peach: median over its seeds; the others: the paper's observed curves):

| n | peach | tablao | tablao-noturns | tablao-nopartition | fandango |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 1 | 1 | 1 |
| 2 | 1 | 2 | 2 | 2 | 2 |
| 3 | 1 | 3 | 3 | 3 | 3 |
| 5 | 1 | 5 | 5 | 5 | 5 |
| 8 | 1 | 8 | 7 | 8 | 7 |
| 12 | 1 | 12 | 9 | 10.5 | 9 |
| 16 | 1 | 14 | 11 | 12 | 11 |
| 20 | 1 | 15 | 12 | 15 | 13 |
| 25 | 1 | 17 | 13.5 | 16.5 | 14 |
| 30 | 1 | 20 | 15 | 18 | 16 |
| 40 | 1 | 22 | 16 | 20 | 17.5 |
| 50 | 1 | 23 | 17 | 21 | 18.5 |
| 60 | 1 | 23 | 18 | 22 | 19.5 |
| 80 | 1 | 24 | 19 | 23 | 21 |
| 100 | 1 | 24 | 20 | 24 | 21.5 |
| 120 | 1 | 24.5 | 20.5 | 24 | 22 |
| 160 | 2 | 25 | 21 | 24 | 22 |
| 200 | 2 | 25 | 22 | 24 | 23 |
| 250 | 2 | 25 | 22.5 | 24 | 23 |
| 300 | 2 | 26 | 23 | 25 | 23 |

Peach: 4493 inputs in 600 s (median), validity 0.0851; most common classes over all seeds: object/1/plain 11545, object/2/plain 64, array/1/plain 1

## png_large: k = 30 observed classes, ceiling 182.6 s; Peach on 30 seeds

Peach run: 600 s; primary generators' long view: 600 s.

| generator | top share | evenness | valid in 300 | missed in 300 | never in 300 | valid by run end | missed by run end | never by run end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| peach | 0.534 | 0.477 | 65 | 21 | 9 | 216 | 17 | 6 |
| tablao | 0.0336 | 1 | 300 | 0 | 0 | 1535.5 | 0 | 0 |
| tablao-noturns | 0.0349 | 1 | 300 | 0 | 0 | 1495.5 | 0 | 0 |
| tablao-nopartition | 0.389 | 0.663 | 3.5 | 27 | 14 | 12 | 24 | 2 |
| fandango | 1 | -0 | 0 | 30 | 30 | 0 | 30 | 29 |

Classes among the first n valid inputs (Peach: median over its seeds; the others: the paper's observed curves):

| n | peach | tablao | tablao-noturns | tablao-nopartition | fandango |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 1 | 1 | 0 |
| 2 | 2 | 2 | 2 | 2 | 0 |
| 3 | 2 | 3 | 3 | 3 | 0 |
| 5 | 3 | 5 | 5 | 4 | - |
| 8 | 4 | 8 | 7 | 5 | - |
| 12 | 4 | 12 | 10 | 6 | - |
| 16 | 5.5 | 16 | 13 | 6 | - |
| 20 | 6 | 20 | 15 | 6 | - |
| 25 | 6.5 | 25 | 18 | - | - |
| 30 | 7 | 30 | 19.5 | - | - |
| 40 | 7 | 30 | 23 | - | - |
| 50 | 8 | 30 | 25 | - | - |
| 60 | 8.5 | 30 | 26 | - | - |
| 80 | 9 | 30 | 28 | - | - |
| 100 | 10 | 30 | 29 | - | - |
| 120 | 11 | 30 | 30 | - | - |
| 160 | 12 | 30 | 30 | - | - |

Peach: 3351.5 inputs in 600 s (median), validity 0.0635; most common classes over all seeds: 0/1/0 3485, 0/1/1 1005, 0/16/0 441, 0/2/0 417, 0/8/0 411

## tar_large: k = 39 observed classes, ceiling 303.4 s; Peach on 30 seeds

Peach run: 600 s; primary generators' long view: 600 s.

| generator | top share | evenness | valid in 300 | missed in 300 | never in 300 | valid by run end | missed by run end | never by run end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| peach | 0.903 | 0.118 | 24.5 | 36 | 33 | 45 | 36 | 31 |
| tablao | 0.0913 | 0.915 | 300 | 2 | 0 | 1127 | 0 | 0 |
| tablao-noturns | 0.124 | 0.881 | 300 | 3 | 0 | 1057 | 0.5 | 0 |
| tablao-nopartition | 0.119 | 0.891 | 300 | 4 | 0 | 1613.5 | 1 | 0 |
| fandango | 0.132 | 0.847 | 300 | 12 | 12 | 5086.5 | 12 | 12 |

Classes among the first n valid inputs (Peach: median over its seeds; the others: the paper's observed curves):

| n | peach | tablao | tablao-noturns | tablao-nopartition | fandango |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 1 | 1 | 1 |
| 2 | 1 | 2 | 2 | 2 | 2 |
| 3 | 1 | 3 | 3 | 3 | 3 |
| 5 | 1 | 5 | 5 | 5 | 4 |
| 8 | 2 | 8 | 7 | 7 | 7 |
| 12 | 2 | 11 | 9 | 10 | 9 |
| 16 | 2 | 13.5 | 11.5 | 11.5 | 11 |
| 20 | 2.5 | 16 | 13 | 13 | 13 |
| 25 | 3 | 19 | 15 | 15.5 | 15 |
| 30 | 3 | 21 | 17 | 17.5 | 16 |

Peach: 506.5 inputs in 600 s (median), validity 0.0879; most common classes over all seeds: v7/file/short 1210, ustar/file/short 65, gnu/file/short 46, v7/directory/short 11, ustar/file/long 4

## tga_large: k = 56 observed classes, ceiling 600.0 s; Peach on 30 seeds

Peach run: 600 s; primary generators' long view: 600 s.

| generator | top share | evenness | valid in 300 | missed in 300 | never in 300 | valid by run end | missed by run end | never by run end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| peach | 0.741 | 0.238 | 81 | 50 | 36 | 81 | 50 | 36 |
| tablao | 0.0338 | 0.948 | 300 | 2 | 0 | 593.5 | 0 | 0 |
| tablao-noturns | 0.0339 | 0.951 | 300 | 3.5 | 0 | 605 | 0 | 0 |
| tablao-nopartition | 0.202 | 0.585 | 300 | 38 | 32 | 519.5 | 37 | 29 |
| fandango | 0.385 | 0.343 | 0 | 56 | 49 | 0 | 56 | 48 |

Classes among the first n valid inputs (Peach: median over its seeds; the others: the paper's observed curves):

| n | peach | tablao | tablao-noturns | tablao-nopartition | fandango |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 1 | 1 | 0 |
| 2 | 1 | 2 | 2 | 2 | 0 |
| 3 | 2 | 3 | 3 | 3 | 0 |
| 5 | 2 | 5 | 5 | 4 | 0 |
| 8 | 3 | 8 | 7.5 | 5 | 0 |
| 12 | 3 | 12 | 11 | 6.5 | 0 |
| 16 | 4 | 16 | 13 | 8 | 0 |
| 20 | 4 | 20 | 16 | 9 | 0 |
| 25 | 4 | 25 | 19 | 9.5 | 0 |
| 30 | 4 | 28 | 22 | 10.5 | 0 |
| 40 | 4 | 31.5 | 25.5 | 12 | 0 |
| 50 | 5 | 35 | 29 | 12 | 0 |
| 60 | 5 | 38 | 33 | 13 | 0 |

Peach: 1186.5 inputs in 600 s (median), validity 0.0663; most common classes over all seeds: 1/cm16/bl/noid 1779, 1/cm24/bl/noid 233, 1/cm16/tl/noid 205, 9/cm16/bl/noid 126, 1/cm24/tl/noid 11

## wave_large: k = 60 observed classes, ceiling 145.1 s; Peach on 30 seeds

Peach run: 600 s; primary generators' long view: 600 s.

| generator | top share | evenness | valid in 300 | missed in 300 | never in 300 | valid by run end | missed by run end | never by run end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| peach | 0.922 | 0.0834 | 31.5 | 57 | 56 | 122 | 57 | 55 |
| tablao | 0.0372 | 0.915 | 300 | 0 | 0 | 1713 | 0 | 0 |
| tablao-noturns | 0.0565 | 0.897 | 300 | 6 | 0 | 2520.5 | 0 | 0 |
| tablao-nopartition | 0.298 | 0.666 | 37.5 | 45 | 13 | 133 | 34 | 5 |
| fandango | 0.162 | 0.718 | 300 | 58 | 28 | 1831 | 55 | 23 |

Classes among the first n valid inputs (Peach: median over its seeds; the others: the paper's observed curves):

| n | peach | tablao | tablao-noturns | tablao-nopartition | fandango |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 1 | 1 | 1 |
| 2 | 1 | 2 | 2 | 2 | 1 |
| 3 | 1 | 3 | 3 | 3 | 1 |
| 5 | 1 | 5 | 5 | 4 | 1 |
| 8 | 1.5 | 8 | 7 | 5.5 | 1 |
| 12 | 2 | 12 | 10 | 7 | 1.5 |
| 16 | 2 | 16 | 13 | 9 | 2 |
| 20 | 2 | 20 | 16 | 10 | 2 |
| 25 | 2 | 25 | 18.5 | 11 | 2 |
| 30 | 2 | 30 | 21 | 13 | 2 |
| 40 | 3 | 40 | 25 | 15.5 | 2 |
| 50 | 3 | 50 | 29 | 16 | 2 |
| 60 | 3 | 60 | 31 | 18 | 2 |
| 80 | 3 | 60 | 36 | 20 | 2 |

Peach: 1361 inputs in 600 s (median), validity 0.0904; most common classes over all seeds: pcm8/waveformat/mono 3438, pcm8/waveformat/multichannel 174, pcm24/waveformat/mono 103, pcm8/waveformatex/mono 12, pcm24/waveformat/multichannel 3

## xml_large: k = 73 observed classes, ceiling 120.0 s; Peach on 30 seeds

Peach run: 600 s; primary generators' long view: 600 s.

| generator | top share | evenness | valid in 300 | missed in 300 | never in 300 | valid by run end | missed by run end | never by run end |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| peach | 0.747 | 0.141 | 120.5 | 70 | 67 | 615.5 | 69 | 67 |
| tablao | 0.0957 | 0.774 | 300 | 33 | 16 | 11224 | 11 | 1 |
| tablao-noturns | 0.163 | 0.564 | 300 | 53 | 27 | 42325 | 24 | 9 |
| tablao-nopartition | 0.167 | 0.677 | 300 | 41 | 21 | 53091 | 15 | 8 |
| fandango | 0.175 | 0.571 | 300 | 55 | 34 | 108411 | 23 | 13 |

Classes among the first n valid inputs (Peach: median over its seeds; the others: the paper's observed curves):

| n | peach | tablao | tablao-noturns | tablao-nopartition | fandango |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 1 | 1 | 1 |
| 2 | 1 | 2 | 2 | 2 | 2 |
| 3 | 2 | 3 | 3 | 3 | 3 |
| 5 | 2 | 4 | 4 | 5 | 4 |
| 8 | 2 | 7 | 6 | 7 | 5 |
| 12 | 2 | 10 | 7 | 9 | 6 |
| 16 | 2 | 13 | 8 | 10.5 | 6 |
| 20 | 2 | 15 | 9 | 12 | 7 |
| 25 | 2 | 18 | 10 | 13 | 8 |
| 30 | 2 | 20.5 | 10 | 14 | 8 |
| 40 | 2 | 22 | 11.5 | 16 | 9 |
| 50 | 2 | 25 | 12 | 18 | 10 |
| 60 | 2 | 27 | 13 | 19 | 11 |
| 80 | 2 | 30 | 15 | 20 | 12.5 |
| 100 | 2.5 | 32 | 16 | 23 | 13 |
| 120 | 3 | 33 | 16 | 25 | 14 |
| 160 | 3 | 35 | 18 | 27 | 15 |
| 200 | 3 | 36 | 19 | 28 | 16 |
| 250 | 3 | 39 | 19 | 31 | 17 |
| 300 | 3 | 40 | 20 | 32 | 18 |
| 400 | 4 | 41 | 22 | 33 | 19 |
| 500 | 4 | 42 | 23 | 36 | 19.5 |

Peach: 4936 inputs in 600 s (median), validity 0.124; most common classes over all seeds: utf8/none/depth1/plain 13731, utf8/none/depth2/plain 4520, utf8/doctype/depth1/plain 59, utf8/none/depth1/ns 45, utf8/none/depth2/ns 16
