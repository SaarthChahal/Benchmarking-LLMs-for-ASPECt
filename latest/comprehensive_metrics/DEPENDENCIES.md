# Bundled study dependencies

`prm_parser.py` and `novel.py` were copied from the original local study's
`aspect_eval/` directory so a clean clone does not need a sibling checkout.
The parser is preserved without changes; the PPS implementation only changes
its parser import to support both package and direct-script invocation.
No PPS formulas or weights were changed during the publication cleanup.

The modules use the Python standard library. Their existing docstrings describe
the implementation and its heuristic assumptions. They are project code, not
an installed package named `novel` or `prm_parser`.
