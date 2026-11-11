"""Call FL API functions live to learn their real signatures and return values.

Usage: uv run python scripts/probe_api.py "mixer.getTrackVolume(0,1)" ...
"""

import ast
import sys

from flowstate.client import FLBridgeError, FLClient

c = FLClient(timeout=5)
for expr in sys.argv[1:]:
    mod_fn, _, rest = expr.partition("(")
    mod, fn = mod_fn.split(".")
    inner = rest.rstrip().removesuffix(")")
    args = list(ast.literal_eval("(" + inner + ",)")) if inner.strip() else []
    try:
        r = c.call("api.call", module=mod, function=fn, args=args)
        print(f"{expr:45} -> {r!r}")
    except FLBridgeError as e:
        print(f"{expr:45} !! {e}")
