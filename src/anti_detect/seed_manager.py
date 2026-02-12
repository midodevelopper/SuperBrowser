"""
Seed Manager

Provides deterministic random number generation for consistent fingerprinting.
The same seed will always produce the same sequence of random values.
M3 milestone implementation.
"""

import hashlib
import struct
from dataclasses import dataclass
from typing import Any


@dataclass
class SeededRNG:
    """
    Deterministic random number generator based on a seed.

    Uses a simple but effective xorshift128+ algorithm seeded from
    a SHA-256 hash of the input seed string.
    """

    seed: str
    _state: list[int] = None

    def __post_init__(self):
        """Initialize the RNG state from the seed."""
        # Hash the seed to get 256 bits of state
        hash_bytes = hashlib.sha256(self.seed.encode()).digest()
        # Split into two 64-bit integers for xorshift128+
        self._state = [
            struct.unpack('<Q', hash_bytes[:8])[0],
            struct.unpack('<Q', hash_bytes[8:16])[0],
        ]
        # Ensure non-zero state
        if self._state[0] == 0:
            self._state[0] = 0x853c49e6748fea9b
        if self._state[1] == 0:
            self._state[1] = 0xda3e39cb94b95bdb

    def _next_u64(self) -> int:
        """Generate next 64-bit unsigned integer using xorshift128+."""
        s0 = self._state[0]
        s1 = self._state[1]
        result = (s0 + s1) & 0xFFFFFFFFFFFFFFFF

        s1 ^= s0
        self._state[0] = (((s0 << 55) | (s0 >> 9)) ^ s1 ^ (s1 << 14)) & 0xFFFFFFFFFFFFFFFF
        self._state[1] = ((s1 << 36) | (s1 >> 28)) & 0xFFFFFFFFFFFFFFFF

        return result

    def random(self) -> float:
        """Return a random float in [0, 1)."""
        return (self._next_u64() >> 11) / (1 << 53)

    def random_int(self, min_val: int, max_val: int) -> int:
        """Return a random integer in [min_val, max_val]."""
        range_size = max_val - min_val + 1
        return min_val + (self._next_u64() % range_size)

    def random_float(self, min_val: float, max_val: float) -> float:
        """Return a random float in [min_val, max_val)."""
        return min_val + self.random() * (max_val - min_val)

    def random_bytes(self, length: int) -> bytes:
        """Return random bytes of the specified length."""
        result = bytearray()
        while len(result) < length:
            val = self._next_u64()
            result.extend(struct.pack('<Q', val))
        return bytes(result[:length])

    def random_hex(self, length: int) -> str:
        """Return a random hex string of the specified length."""
        return self.random_bytes((length + 1) // 2).hex()[:length]

    def shuffle(self, items: list) -> list:
        """Return a shuffled copy of the list."""
        result = items.copy()
        for i in range(len(result) - 1, 0, -1):
            j = self.random_int(0, i)
            result[i], result[j] = result[j], result[i]
        return result

    def choice(self, items: list) -> Any:
        """Return a random element from the list."""
        if not items:
            raise ValueError("Cannot choose from empty list")
        return items[self.random_int(0, len(items) - 1)]

    def derive_seed(self, context: str) -> "SeededRNG":
        """Create a new RNG with a derived seed for a specific context."""
        derived = f"{self.seed}:{context}"
        return SeededRNG(seed=derived)


def generate_seed() -> str:
    """Generate a new random seed for fingerprint consistency."""
    import secrets
    return secrets.token_hex(16)


def create_rng(seed: str | None = None) -> SeededRNG:
    """Create a SeededRNG instance, generating a seed if not provided."""
    if seed is None:
        seed = generate_seed()
    return SeededRNG(seed=seed)


# Generate JS code for the seed manager
def generate_seed_manager_js(seed: str) -> str:
    """
    Generate JavaScript code for the browser-side seed manager.

    Args:
        seed: The seed string to use for RNG initialization

    Returns:
        JavaScript code as a string
    """
    return f'''
// Seed Manager - Deterministic RNG for fingerprint consistency
// Seed: {seed}
(function() {{
    'use strict';

    const SEED = '{seed}';

    // Simple hash function to convert string to numbers
    function hashString(str) {{
        let h1 = 0xdeadbeef;
        let h2 = 0x41c6ce57;
        for (let i = 0; i < str.length; i++) {{
            const ch = str.charCodeAt(i);
            h1 = Math.imul(h1 ^ ch, 2654435761);
            h2 = Math.imul(h2 ^ ch, 1597334677);
        }}
        h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
        h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
        return [h1 >>> 0, h2 >>> 0];
    }}

    // xorshift128+ state
    let state = hashString(SEED);

    // xorshift128+ implementation
    function xorshift128plus() {{
        let s1 = state[0];
        let s0 = state[1];
        const result = (s0 + s1) >>> 0;
        state[0] = s0;
        s1 ^= s1 << 23;
        state[1] = s1 ^ s0 ^ (s1 >>> 17) ^ (s0 >>> 26);
        return result;
    }}

    // Create the SeededRNG object
    const SeededRNG = {{
        seed: SEED,

        // Random float in [0, 1)
        random: function() {{
            return xorshift128plus() / 4294967296;
        }},

        // Random integer in [min, max]
        randomInt: function(min, max) {{
            return min + (xorshift128plus() % (max - min + 1));
        }},

        // Random float in [min, max)
        randomFloat: function(min, max) {{
            return min + this.random() * (max - min);
        }},

        // Derive a new RNG for a specific context
        derive: function(context) {{
            const derivedSeed = SEED + ':' + context;
            const oldState = state.slice();
            state = hashString(derivedSeed);
            const derived = {{
                seed: derivedSeed,
                random: this.random.bind(this),
                randomInt: this.randomInt.bind(this),
                randomFloat: this.randomFloat.bind(this)
            }};
            // Restore original state
            state = oldState;
            return derived;
        }},

        // Shuffle array (Fisher-Yates)
        shuffle: function(arr) {{
            const result = arr.slice();
            for (let i = result.length - 1; i > 0; i--) {{
                const j = this.randomInt(0, i);
                [result[i], result[j]] = [result[j], result[i]];
            }}
            return result;
        }},

        // Random choice from array
        choice: function(arr) {{
            return arr[this.randomInt(0, arr.length - 1)];
        }}
    }};

    // Expose globally for other scripts
    window.__sb_rng = SeededRNG;
    window.__sb_seed = SEED;
}})();
'''
