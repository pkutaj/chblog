"""Upload plaintext to public pastila.nl (port of its JS: sipHash128 + fingerprint)."""
import re, json, urllib.request
M = (1 << 64) - 1
CH_URL = "https://uzg8q0g12h.eu-central-1.aws.clickhouse.cloud/?user=paste"
def _rotl(x, b): return ((x << b) | (x >> (64 - b))) & M
def _comp(v):
    v[0] = (v[0] + v[1]) & M; v[2] = (v[2] + v[3]) & M
    v[1] = _rotl(v[1], 13); v[3] = _rotl(v[3], 16)
    v[1] ^= v[0]; v[3] ^= v[2]; v[0] = _rotl(v[0], 32)
    v[2] = (v[2] + v[1]) & M; v[0] = (v[0] + v[3]) & M
    v[1] = _rotl(v[1], 17); v[3] = _rotl(v[3], 21)
    v[1] ^= v[2]; v[3] ^= v[0]; v[2] = _rotl(v[2], 32)
def siphash128(m: bytes) -> str:
    v = [0x736f6d6570736575, 0x646f72616e646f6d, 0x6c7967656e657261, 0x7465646279746573]
    off = 0
    while off < len(m) - 7:
        w = int.from_bytes(m[off:off+8], "little"); v[3] ^= w; _comp(v); _comp(v); v[0] ^= w; off += 8
    buf = bytearray(8); rest = m[off:]; buf[:len(rest)] = rest; buf[7] = len(m) & 255
    w = int.from_bytes(buf, "little"); v[3] ^= w; _comp(v); _comp(v); v[0] ^= w
    v[2] ^= 0xFF
    for _ in range(4): _comp(v)
    n = ((v[0] ^ v[1]) + ((v[2] ^ v[3]) << 64)) & ((1 << 128) - 1)
    return bytes.fromhex(format(n, "032x"))[::-1].hex()
def fingerprint(t: str) -> str:
    w = re.findall(r"[^\W\d_]{4,100}", t)
    tri = list(dict.fromkeys(",".join(w[i:i+3]) for i in range(len(w) - 2)))
    return min([siphash128(x.encode())[:8] for x in tri] + ["ffffffff"])
def upload(text: str) -> str:
    h, f = siphash128(text.encode()), fingerprint(text)
    body = "INSERT INTO data (fingerprint_hex, hash_hex, prev_fingerprint_hex, prev_hash_hex, content, is_encrypted) FORMAT JSONEachRow " + json.dumps(
        {"fingerprint_hex": f, "hash_hex": h, "prev_fingerprint_hex": "ffffffff", "prev_hash_hex": "0"*32, "content": text, "is_encrypted": False})
    urllib.request.urlopen(urllib.request.Request(CH_URL, data=body.encode(), method="POST"), timeout=60).read()
    return f"https://pastila.nl/?{f}/{h}.html"
