# The paper's claims

51 of 51 claims hold in this campaign.
Written by `scripts/claims.py`; `k` is a format's number of labeled classes.

## RQ1

| Claim | Holds | Measured |
|---|---|---|
| Tablao infers a partition from every specification. | yes | PNG 30, BMP 32, TGA 28, WAVE 20, TAR 32, CBOR 32, JSON 32, XML 32 classes |
| On PNG, the 30 inferred classes coincide with the 30 labeled ones. | yes | 30 and 30 |
| Every rewrite infers as many classes as the original specification. | yes | 32 rewrites, 15 with the same partition |
| A rewrite changes the median classes reached by at most two. | yes | BMP 2, CBOR 1, JSON 1, PNG 0, TAR 2, TGA 1, WAVE 0, XML 1 |
| Inferred and labeled classes agree far more than by chance on every format. | yes | median adjusted Rand index PNG 1, BMP 0.7, TGA 0.8, WAVE 0.69, TAR 0.38, CBOR 0.4, JSON 0.57, XML 0.42 |
| On PNG, BMP, TGA and WAVE, all inputs of a labeled class fall into one inferred class in every run. | yes | PNG, BMP, TGA, WAVE |
| Every input that Tablao generates in ten minutes passes the independent validity checks. | yes | 4,919,699 of 4,919,699 |

## RQ2

| Claim | Holds | Measured |
|---|---|---|
| Within k valid inputs, Tablao reaches more classes than Fandango on all eight formats. | yes | 8 wins, 0 losses |
| Within k valid inputs, Tablao reaches more parser branches than Fandango on all eight formats. | yes | 8 wins, 0 losses |
| It also reaches more classes and branches than Peach on all eight. | yes | 16 wins of 16 |
| Tablao reaches several times the baselines' share of the classes at k. | yes | Tablao 68.8%, Fandango 16.5%, Peach 7.9% |
| It covers more parser branches than the stronger baseline on every format. | yes | mean 59.8%, most 158%: PNG 141.3, BMP 33.8, TGA 35, CBOR 2.2, TAR 158.1, WAVE 91.1, JSON 2.5, XML 14.7 |
| Within 120 valid inputs, Tablao covers more grammar paths of up to three nonterminals than Fandango on all eight formats. | yes | PNG 593 against 0, BMP 214 against 0, TGA 67 against 0, WAVE 208 against 140, TAR 1025 against 624, CBOR 645 against 534, JSON 232 against 194, XML 1046 against 716 |
| Fandango's median ten-minute run has no valid PNG, BMP or TGA input. | yes | PNG 0, BMP 0, TGA 0 |
| Fandango reaches every class sooner than Tablao on CBOR only. | yes | CBOR: 5621 against 31552 inputs |
| On WAVE, Fandango reaches fewer classes than independent draws would. | yes | 8.3% observed, 59.2% predicted |
| All of Peach's valid WAVE inputs are PCM. | yes | pcm |
| Covered branches predict an input's class better than its size or chance. | yes | 76.7% against 21.4% (size) and 10.2% (permuted labels) |
| Inputs from new classes reach new parser behavior more often. | yes | 1.55 times as often, 95% interval 1.52 to 1.57 |

## RQ3

| Claim | Holds | Measured |
|---|---|---|
| Partitioning raises class coverage at k, and turns raise it further. | yes | NoPart 28.3%, NoTurns 48%, Tablao 68.8% |
| Partitioning increases parser branch coverage on five formats. | yes | PNG, BMP, TGA, WAVE, TAR |
| On CBOR, JSON and XML, NoTurns reaches fewer classes than NoPart. | yes | CBOR 13 against 19, JSON 14 against 17, XML 14 against 20 |
| Turns reach more classes at k on every format. | yes | PNG 30 against 19.5, BMP 46 against 40, TGA 37 against 32, WAVE 60 against 31, TAR 23 against 20, CBOR 20 against 13, JSON 19 against 14, XML 28 against 14 |
| Turns cover more parser branches on some formats and fewer on none. | yes | 4 wins, 4 ties |
| After 30 inputs, Tablao has the highest median side-bucket coverage of the three configurations on every format. | yes | ahead of NoTurns on 8 formats and of NoPart on 7; NoPart has no valid BMP input |
| Turns cost throughput on fast formats. | yes | 300 JSON inputs in 2.13 s against 0.47 s |
| The limit of 32 classes is never worse than 16. | yes | 7 wins |
| The limit of 32 classes is never worse than 64. | yes | 4 wins |
| Without adaptive random testing, Tablao reaches as many classes at k and as many parser branches at 300 inputs on every format. | yes | 8 ties in classes, 8 ties in branches |
| After ten minutes, Tablao still reaches the most classes. | yes | Tablao 371, NoTurns 356.5, NoPart 207 |
| After ten minutes, it still covers more PNG, BMP and TGA branches than NoPart, and one fewer on XML. | yes | PNG 200.5, BMP 210, TGA 47, WAVE 0, TAR 0, CBOR 0, JSON 0, XML -1 |
| After ten minutes, NoTurns has caught up with Tablao in parser branches. | yes | ties on all eight formats; the medians sum to 5982 for Tablao and 5983 for NoTurns |
| In ten minutes, NoPart builds few valid PNG inputs and no BMP input. | yes | PNG 12, BMP 0 |
| At 300 inputs, the three configurations cover the same CBOR branches. | yes | 143 |
| At 300 inputs, the three configurations cover the same JSON branches. | yes | 245 |

## RQ4

| Claim | Holds | Measured |
|---|---|---|
| Tablao exposes every bug and vulnerability of the catalog. | yes | 93 bugs and 14 vulnerabilities |
| Partitioned generation finds the most bugs and vulnerabilities. | yes | Tablao 107, NoTurns 104, NoPart 94, Fandango 86, Peach 33 |
| Some defects are exposed only with a partition. | yes | bugs: 5, vulnerabilities: 1, against all other generators |
| Of the defects that neither NoPart nor Fandango exposes, one is on TGA, nine are on BMP, and the other two are on TAR and XML. | yes | BMP 9, TGA 1, TAR 1, XML 1 |
| Within 30 inputs, Tablao exposes the most deviations in implementations, with no losses. | yes | NoTurns: 4 wins, 4 ties, 0 losses; NoPart: 6 wins, 2 ties, 0 losses; Fandango: 8 wins, 0 ties, 0 losses |
| The lead in implementations remains at 300 inputs. | yes | Tablao 108, NoTurns 97, NoPart 78, Fandango 43.5 |
| Inputs from new classes expose new deviations in implementations more often. | yes | 3.19 times as often |
| Tablao exposes more deviations in implementations than Peach on every format within 30 inputs. | yes | PNG 4 against 0, BMP 15 against 0, TGA 4 against 2, WAVE 9 against 1, TAR 6 against 0, CBOR 5.5 against 2, JSON 5 against 0, XML 30 against 0 |
| Tablao exposes more deviations in implementations than Peach on every format within 300 inputs. | yes | PNG 4 against 0, BMP 17 against 1, TGA 4 against 3, WAVE 10 against 1, TAR 7 against 0, CBOR 12 against 2, JSON 9 against 0, XML 45.5 against 1 |
| Within 30 inputs, Tablao exposes the most deviations in readers, with no losses. | yes | NoTurns: 5 wins, 3 ties, 0 losses; NoPart: 6 wins, 2 ties, 0 losses; Fandango: 8 wins, 0 ties, 0 losses |
| The lead in readers remains at 300 inputs. | yes | Tablao 217, NoTurns 204, NoPart 190, Fandango 132 |
| Inputs from new classes expose new deviations in readers more often. | yes | 3.12 times as often |
| Tablao exposes more deviations in readers than Peach on every format within 30 inputs. | yes | PNG 4 against 1, BMP 13 against 3, TGA 6 against 2, WAVE 34 against 5.5, TAR 16 against 9, CBOR 27 against 9, JSON 25 against 0, XML 41 against 0 |
| Tablao exposes more deviations in readers than Peach on every format within 300 inputs. | yes | PNG 4 against 2, BMP 14 against 4, TGA 6 against 3, WAVE 39 against 7, TAR 21 against 9, CBOR 43 against 9, JSON 32 against 1, XML 58 against 1 |
| A narrow interlaced PNG exposes one defect in every run with the partition and in few without. | yes | Tablao 30 runs, NoTurns 30 runs, NoPart 3 runs |
| The bugs that NoTurns misses are wrong file types, exposed in at most three of Tablao's runs. | yes | B27 3, B29 1, B76 2 runs |
