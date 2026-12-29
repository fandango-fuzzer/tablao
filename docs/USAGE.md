# Using Tablao

Tablao reads the same `.fan` specifications as Fandango. The
[Fandango documentation](https://fandango-fuzzer.github.io/) explains the language; this guide
covers what is specific to Tablao. [Install it](../README.md#installation) first.

## Generate inputs

```bash
fandango fuzz -f examples/record.fan --algorithm tablao -n 100 -d out --random-seed 0
```

| Option | Meaning |
|---|---|
| `--algorithm tablao` | use Tablao rather than Fandango's own algorithm |
| `-n 100` | number of inputs |
| `-d out` | write each input to a file in `out/`; without it, inputs go to standard output |
| `--filename-extension .bin` | extension of these files |
| `--random-seed 0` | the same seed gives the same inputs |

The first inputs come from different classes. To test each class once, ask for as many inputs as
there are classes.

## See the classes

```python
from fandango import Fandango
from fandango.evolution.algorithm.tablao import PartitionSampler

with open("examples/record.fan") as spec:
    fan = Fandango(spec)

sampler = PartitionSampler(fan.grammar, fan.constraints, plain=True)
print(len(sampler.labels), "classes")
for tree in sampler.generate(10):
    print(sampler.labels[sampler.last_class], bytes(tree))
```

`plain=True` selects the algorithm of the paper, as `--algorithm tablao` does. A label names the
choices that define the class: `<kind>#0,<packed>#1` holds the records with the first alternative
of `<kind>` and the second of `<packed>`. `mode0`, `mode1`, ... are the cases of an `or` in the
constraints. `sampler.inference` reports how the classes were found.

## Write specifications that partition well

- **Write a choice as a choice.** Alternatives (`<kind> ::= b"\x00" | b"\x01"`), memberships
  (`bytes(<kind>) in [b"\x00", b"\x01"]`) and `or` all split the inputs. A range of bytes does not.
- **Name what matters.** Tablao splits on choices that the specification makes. If two variants
  should be tested separately, give each its own alternative.
- **Compute derived fields with an equation.** Tablao constructs a length, checksum or offset
  directly from `bytes(<checksum>) == zlib.crc32(bytes(<payload>)).to_bytes(4, "big")`.
- **State conditions on the source, not on the computed field.** Write
  `len(bytes(<payload>)) == 0`, not a condition on `<length>`. Tablao must search for inputs that
  meet the second form, which can take seconds instead of milliseconds per input.

## Limits and options

- By default Tablao forms up to 32 classes, or more if one choice alone has more alternatives. Further
  choices take turns within the classes. `PartitionSampler(..., max_classes=64)` changes the limit.
- The classes are inferred once at the start. This takes under a second for small specifications
  and some seconds for large ones.
- A class with few members can repeat an input before Tablao stops visiting it.
- The [engine's documentation](../fandango/src/fandango/evolution/algorithm/tablao/README.md)
  describes the design and all options.
