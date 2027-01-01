"""Rebuilds a world from the seed and settings in its truth file, and compares every byte.

The generator is a pure function of seed and settings, so a truth file that names both can
be checked against what they really give. This catches what consistency checks cannot:
settings that fit the packet but were not the ones used, another seed, another canary, a
different hidden rule that happens to fit as well.

What it cannot do:

  * Tell apart two settings that give the very same world. Then the truth files differ
    only in the settings they name, and only a hash kept elsewhere shows which is original.
  * Show that the seed was fixed before anyone saw results. Again, only a commitment can.
  * Run for free. It costs one generation, a few seconds for the published profiles. The
    search for each law stops where the truth file says the original search stopped, so a
    false record cannot send the evaluator further than MAX_DESIGNS tries per law, which is
    the generator's own limit.
"""

import functools

from ..contract.codec import dumps, loads
from ..generator.world import GenerationError, generate
from ..private.truth import IntegrityError, refusing


@functools.lru_cache(maxsize=4)
def _rebuilt(seed, config_bytes, stops):
    """(packet bytes, truth bytes), or (None, why not). Cached: scoring may ask repeatedly."""
    try:
        packet, truth = generate(seed, loads(config_bytes), dict(stops))
    except GenerationError as exc:
        return None, str(exc)
    return dumps(packet), dumps(truth)


def check_regeneration(packet_bytes, truth_bytes, truth):
    """Raise IntegrityError unless seed and settings give exactly these two files.

    truth must have passed check_truth, which bounds every value that is used here.
    """
    with refusing():
        stops = tuple(sorted((law_id, hidden["designs"]) for law_id, hidden in truth["hidden_laws"].items()))
        packet_again, truth_again = _rebuilt(truth["seed"], dumps(truth["config"]), stops)
        if packet_again is None:
            raise IntegrityError(f"the world cannot be rebuilt from its seed and settings: {truth_again}")
        if packet_again != packet_bytes:
            raise IntegrityError("rebuilding the world from its seed and settings gives another packet")
        if truth_again != truth_bytes:
            raise IntegrityError("rebuilding the world from its seed and settings gives another truth file")
