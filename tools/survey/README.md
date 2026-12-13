# Survey scripts

Quick static checks used to size up a target's 32-bit native libraries before translation.
They need `pip install capstone pyelftools`. Run them with `python3 -I`, from outside the
extracted APK directory.

- `so_survey.py LIB.so` lists DT_NEEDED, exports (Thumb vs ARM by symbol low bit), every
  undefined import, and rough instruction class counts under both ARM and Thumb decoding.
  The decoding with far fewer undecodable words is the library's real mode.
- `insn_features.py LIB.so a|t` counts the features that matter for translation: raw
  syscalls, TLS register reads, cache maintenance, exclusive load/store, switch tables,
  indirect branches, NEON.
- `mnemonic_coverage.py LIB.so...` reports how many distinct mnemonics cover the code, as a
  guide for which instructions the lifter must handle first.

These are linear sweeps over `.text`, so literal pools show up as noise. Treat counts as
estimates.
