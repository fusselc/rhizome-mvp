"""World settings and the predetermined difficulty profiles.

Shared by the generator and the evaluator. Never staged for investigators, who learn only
what the packet itself says.
"""

from ..contract.codec import ContractError
from ..contract.families import FAMILIES
from ..contract.packet import _int, _keys, _list

# Fixed for every world, whatever its settings. The evaluator holds truth files to both.
LAWS = 8
MAX_DESIGNS = 200_000  # a safety stop; the number actually needed is recorded in the truth

BASELINE = {
    "families": sorted(FAMILIES),  # hidden rules and candidate rules both come from these
    "records": [8, 18],  # records per law, drawn uniformly
    "inputs": [3, 10],  # distinct inputs per law, drawn uniformly
    "noisy_percent": 50,  # share of records with tolerance 1 instead of 0
    "fault_percent": [20, 60],  # chance for each of the two possible faults, drawn per world
    "open_percent": [20, 80],  # chance that a law is underdetermined, drawn per world
    "layers": [24, 12, 6],  # claims in each layer above the readings
    "fan_in": [2, 3],  # parents per claim
    "inference_percent": 100,  # share of the full allowance, see contract.packet.full_limits
    "traversal_percent": 100,
}

# Each profile changes one thing from the baseline. Fixed before any system was run on them,
# using generation cost alone: sparser or noisier worlds than these cannot balance some rule
# families, so they would fail on some seeds.
DIFFICULTY = {
    "hypothesis space": {
        "rules-few": {"families": ["affine", "gated", "modular"]},
    },
    "observation sparsity": {
        "records-few": {"records": [9, 12], "inputs": [3, 6]},
        "records-many": {"records": [16, 22]},
    },
    "noise": {
        "noise-none": {"noisy_percent": 0},
        "noise-most": {"noisy_percent": 75},
    },
    "contradiction": {
        "faults-none": {"fault_percent": [0, 0]},
        "faults-max": {"fault_percent": [100, 100]},
    },
    "ambiguity": {
        "open-rare": {"open_percent": [0, 20]},
        "open-common": {"open_percent": [80, 100]},
    },
    "evidence chains": {
        "chains-flat": {"layers": [42]},
        "chains-deep": {"layers": [12, 8, 6, 6, 5, 5]},
        "chains-wide": {"fan_in": [4, 6]},
    },
    "inference allowance": {
        "inference-10": {"inference_percent": 10},
        "inference-5": {"inference_percent": 5},
        "inference-2": {"inference_percent": 2},
        "inference-1": {"inference_percent": 1},
    },
    "traversal allowance": {
        "traversal-20": {"traversal_percent": 20},
        "traversal-10": {"traversal_percent": 10},
        "traversal-5": {"traversal_percent": 5},
        "traversal-2": {"traversal_percent": 2},
    },
    "no allowance": {
        "nothing": {"inference_percent": 0, "traversal_percent": 0},
    },
}

PROFILES = {"baseline": {}} | {name: change for group in DIFFICULTY.values() for name, change in group.items()}


def make_config(profile="baseline", **overrides):
    return validate_config({**BASELINE, **PROFILES[profile], **overrides})


def _range(value, where, lo, hi):
    if len(_list(value, where)) != 2:
        raise ContractError(f"{where}: expected [low, high]")
    _int(value[0], where, lo, hi)
    _int(value[1], where, value[0], hi)


def validate_config(config):
    _keys(config, BASELINE, "config")
    families = _list(config["families"], "families")
    # The type is checked first: asking whether a list or an object is a known name raises.
    known = bool(families) and all(isinstance(f, str) and f in FAMILIES for f in families)
    if not known or families != sorted(set(families)):
        raise ContractError("families: expected a sorted list of published families")
    _range(config["records"], "records", 3, 60)
    _range(config["inputs"], "inputs", 2, 10)
    _range(config["fault_percent"], "fault_percent", 0, 100)
    _range(config["open_percent"], "open_percent", 0, 100)
    _range(config["fan_in"], "fan_in", 2, 8)
    if not 1 <= len(_list(config["layers"], "layers")) <= 12:
        raise ContractError("layers: expected 1 to 12 layer sizes")
    for size in config["layers"]:
        _int(size, "layers", 1, 100)
    _int(config["noisy_percent"], "noisy_percent", 0, 100)
    for key in ("inference_percent", "traversal_percent"):
        _int(config[key], key, 0, 1000)
    return config
