"""Turns the coach's sound format into the microphone's. Only the tests need it."""


def to_16k(audio: bytes) -> bytes:
    """24 kHz to 16 kHz by averaging. Good enough for a test."""
    samples = memoryview(audio).cast("h")
    out = bytearray()
    for i in range(0, len(samples) - 2, 3):
        a, b, c = samples[i], samples[i + 1], samples[i + 2]
        out += ((2 * a + b) // 3).to_bytes(2, "little", signed=True)
        out += ((b + 2 * c) // 3).to_bytes(2, "little", signed=True)
    return bytes(out)
