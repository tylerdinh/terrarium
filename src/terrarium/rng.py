import hashlib
import random


def derive_seed(seed: int, *names: object) -> int:
    """Derives a 63-bit seed from a run seed and a path of names.

    Args:
        seed: The run seed.
        *names: Parts of the name path, such as an entity id and a purpose.

    Returns:
        A seed that depends only on the run seed and the name path.
    """
    key = "/".join(str(name) for name in names)
    digest = hashlib.sha256(f"{seed}:{key}".encode()).digest()
    return int.from_bytes(digest[:8], "big") >> 1


class Streams:

    def __init__(self, seed: int):
        """Creates the named random streams for one run.

        Args:
            seed: The run seed every stream is derived from.
        """
        self.seed = seed
        self._streams: dict[str, random.Random] = {}

    def get(self, *names: object) -> random.Random:
        """Returns the random stream for a name path, creating it on first use.

        Each stream is seeded only from the run seed and its name, so drawing from
        one stream never changes another.

        Args:
            *names: Parts of the name path, such as "personas" or an entity id.

        Returns:
            The stream's random number generator.
        """
        key = "/".join(str(name) for name in names)
        if key not in self._streams:
            self._streams[key] = random.Random(derive_seed(self.seed, key))
        return self._streams[key]

    def get_state(self) -> dict:
        """Returns the state of every stream created so far, for snapshots."""
        return {key: stream.getstate() for key, stream in self._streams.items()}

    def set_state(self, state: dict) -> None:
        """Restores streams from a state returned by get_state."""
        for key, stream_state in state.items():
            version, internal, gauss = stream_state
            stream = random.Random()
            stream.setstate((version, tuple(internal), gauss))
            self._streams[key] = stream
