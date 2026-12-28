"""Read a raw BUND or a DCP payload wrapped in IMG4/IM4P."""
import ctypes
from pathlib import Path


def field(data, offset, limit):
    if offset + 2 > limit:
        raise ValueError("truncated DER field")
    tag, size = data[offset:offset + 2]
    start = offset + 2
    if size & 128:
        width = size & 127
        if not 1 <= width <= 4 or start + width > limit:
            raise ValueError("invalid DER length")
        size = int.from_bytes(data[start:start + width], "big")
        start += width
    if start + size > limit:
        raise ValueError("DER field exceeds its container")
    return tag, start, start + size


def unwrap(data):
    tag, start, end = field(data, 0, len(data))
    if tag != 0x30 or end != len(data):
        raise ValueError("expected one DER sequence")
    tag, a, b = field(data, start, end)
    if tag == 22 and data[a:b] == b"IMG4":
        tag, start, end = field(data, b, end)
        if tag != 0x30:
            raise ValueError("expected IMG4 payload sequence")
        tag, a, b = field(data, start, end)
    if tag != 22 or data[a:b] != b"IM4P":
        raise ValueError("expected IM4P")
    for _ in range(2):
        tag, a, b = field(data, b, end)
        if tag != 22:
            raise ValueError("invalid IM4P metadata")
    tag, a, b = field(data, b, end)
    if tag != 4:
        raise ValueError("expected IM4P octet string")
    return data[a:b]


def read_bundle(path: Path):
    data = path.read_bytes()
    if data[8:12] == b"DNUB":
        return data
    payload = unwrap(data)
    if payload[8:12] == b"DNUB":
        return payload
    if payload[:4] not in (b"bvx2", b"bvx1", b"bvxn", b"bvx-"):
        raise ValueError("unsupported DCP payload format")
    try:
        library = ctypes.CDLL("/usr/lib/libcompression.dylib")
    except OSError as error:
        raise ValueError("LZFSE input requires macOS libcompression") from error
    decode = library.compression_decode_buffer
    decode.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p,
                       ctypes.c_size_t, ctypes.c_void_p, ctypes.c_int]
    decode.restype = ctypes.c_size_t
    output = ctypes.create_string_buffer(64 * 1024 * 1024)
    length = decode(output, len(output), payload, len(payload), None, 0x801)
    if not 0 < length < len(output):
        raise ValueError("invalid LZFSE stream or decoded payload exceeds the 64 MiB limit")
    return output[:length]
