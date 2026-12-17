"""Pure-Python ISO/IEC 18004 QR Code encoder and SVG renderer (stdlib only)."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache


# GF(256) with primitive polynomial 0x11D (x^8 + x^4 + x^3 + x^2 + 1)
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256


def _init_gf() -> None:
    x = 1
    for i in range(255):
        _GF_EXP[i] = x
        _GF_LOG[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
    for i in range(255, 512):
        _GF_EXP[i] = _GF_EXP[i - 255]


_init_gf()


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator_poly(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        root = _GF_EXP[i]
        nxt = [0] * (len(poly) + 1)
        for j, coef in enumerate(poly):
            nxt[j] ^= coef
            nxt[j + 1] ^= _gf_mul(coef, root)
        poly = nxt
    return poly


def _rs_encode(data: list[int], ec_count: int) -> list[int]:
    gen = _rs_generator_poly(ec_count)
    rem = list(data) + [0] * ec_count
    for i in range(len(data)):
        factor = rem[i]
        if factor != 0:
            for j in range(1, len(gen)):
                rem[i + j] ^= _gf_mul(gen[j], factor)
    return rem[len(data) :]


@dataclass(frozen=True)
class _VersionSpec:
    version: int
    ec_level: str  # "M" or "L"
    ec_format_bits: int  # M=0b00, L=0b01
    ec_per_block: int
    # Tuple of (num_blocks, data_codewords_per_block)
    groups: tuple[tuple[int, int], ...]

    @property
    def total_data_codewords(self) -> int:
        return sum(n * d for n, d in self.groups)


# ISO/IEC 18004 block tables for Versions 1..10 (EC Level M, plus V10-L fallback)
_SPECS: tuple[_VersionSpec, ...] = (
    _VersionSpec(1, "M", 0b00, 10, ((1, 16),)),
    _VersionSpec(2, "M", 0b00, 16, ((1, 28),)),
    _VersionSpec(3, "M", 0b00, 26, ((1, 44),)),
    _VersionSpec(4, "M", 0b00, 18, ((2, 32),)),
    _VersionSpec(5, "M", 0b00, 24, ((2, 43),)),
    _VersionSpec(6, "M", 0b00, 16, ((4, 27),)),
    _VersionSpec(7, "M", 0b00, 18, ((4, 31),)),
    _VersionSpec(8, "M", 0b00, 22, ((2, 38), (2, 39))),
    _VersionSpec(9, "M", 0b00, 22, ((3, 36), (2, 37))),
    _VersionSpec(10, "M", 0b00, 26, ((4, 43), (1, 44))),
    _VersionSpec(10, "L", 0b01, 18, ((2, 68), (2, 69))),
)

_ALIGNMENT_CENTERS: dict[int, tuple[int, ...]] = {
    1: (),
    2: (6, 18),
    3: (6, 22),
    4: (6, 26),
    5: (6, 30),
    6: (6, 34),
    7: (6, 22, 38),
    8: (6, 24, 42),
    9: (6, 26, 46),
    10: (6, 28, 50),
}

_MASK_FUNCS = (
    lambda r, c: (r + c) % 2 == 0,
    lambda r, c: r % 2 == 0,
    lambda r, c: c % 3 == 0,
    lambda r, c: (r + c) % 3 == 0,
    lambda r, c: ((r // 2) + (c // 3)) % 2 == 0,
    lambda r, c: ((r * c) % 2) + ((r * c) % 3) == 0,
    lambda r, c: (((r * c) % 2) + ((r * c) % 3)) % 2 == 0,
    lambda r, c: (((r + c) % 2) + ((r * c) % 3)) % 2 == 0,
)


def _select_spec(byte_len: int) -> _VersionSpec:
    for spec in _SPECS:
        count_bits = 8 if spec.version <= 9 else 16
        needed_bits = 4 + count_bits + byte_len * 8
        if needed_bits <= spec.total_data_codewords * 8:
            return spec
    raise ValueError(f"Payload too large for QR encoder ({byte_len} bytes)")


def _encode_data_codewords(payload: bytes, spec: _VersionSpec) -> list[int]:
    bits: list[int] = []

    def push(val: int, width: int) -> None:
        for shift in range(width - 1, -1, -1):
            bits.append((val >> shift) & 1)

    count_bits = 8 if spec.version <= 9 else 16
    push(0b0100, 4)  # Byte mode indicator
    push(len(payload), count_bits)
    for b in payload:
        push(b, 8)

    capacity_bits = spec.total_data_codewords * 8
    terminator = min(4, capacity_bits - len(bits))
    bits.extend([0] * terminator)

    while len(bits) % 8 != 0:
        bits.append(0)

    codewords: list[int] = []
    for i in range(0, len(bits), 8):
        byte_val = 0
        for bit in bits[i : i + 8]:
            byte_val = (byte_val << 1) | bit
        codewords.append(byte_val)

    pad_bytes = (0xEC, 0x11)
    idx = 0
    while len(codewords) < spec.total_data_codewords:
        codewords.append(pad_bytes[idx % 2])
        idx += 1

    return codewords


def _interleave_codewords(data_codewords: list[int], spec: _VersionSpec) -> list[int]:
    data_blocks: list[list[int]] = []
    ec_blocks: list[list[int]] = []
    offset = 0
    for num_blocks, block_len in spec.groups:
        for _ in range(num_blocks):
            block = data_codewords[offset : offset + block_len]
            offset += block_len
            data_blocks.append(block)
            ec_blocks.append(_rs_encode(block, spec.ec_per_block))

    result: list[int] = []
    max_data_len = max(len(b) for b in data_blocks)
    for i in range(max_data_len):
        for block in data_blocks:
            if i < len(block):
                result.append(block[i])

    for i in range(spec.ec_per_block):
        for ec in ec_blocks:
            result.append(ec[i])

    return result


def _bch_format(ec_format_bits: int, mask_id: int) -> int:
    data = (ec_format_bits << 3) | mask_id
    rem = data << 10
    gen = 0x537
    for shift in range(14, 9, -1):
        if rem & (1 << shift):
            rem ^= gen << (shift - 10)
    return ((data << 10) | rem) ^ 0x5412


def _bch_version(version: int) -> int:
    rem = version << 12
    gen = 0x1F25
    for shift in range(17, 11, -1):
        if rem & (1 << shift):
            rem ^= gen << (shift - 12)
    return (version << 12) | rem


def _build_base_matrix(version: int) -> tuple[list[list[bool]], list[list[bool]]]:
    size = 17 + 4 * version
    modules = [[False] * size for _ in range(size)]
    is_function = [[False] * size for _ in range(size)]

    def set_fn(r: int, c: int, val: bool) -> None:
        modules[r][c] = val
        is_function[r][c] = True

    def place_finder(top: int, left: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = top + dr, left + dc
                if not (0 <= r < size and 0 <= c < size):
                    continue
                if 0 <= dr <= 6 and 0 <= dc <= 6:
                    dark = (
                        dr in (0, 6)
                        or dc in (0, 6)
                        or (2 <= dr <= 4 and 2 <= dc <= 4)
                    )
                    set_fn(r, c, dark)
                else:
                    set_fn(r, c, False)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    centers = _ALIGNMENT_CENTERS[version]
    for cr in centers:
        for cc in centers:
            if is_function[cr][cc]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = max(abs(dr), abs(dc)) != 1
                    set_fn(cr + dr, cc + dc, dark)

    for i in range(8, size - 8):
        val = i % 2 == 0
        if not is_function[6][i]:
            set_fn(6, i, val)
        if not is_function[i][6]:
            set_fn(i, 6, val)

    set_fn(4 * version + 9, 8, True)

    for i in range(9):
        if i != 6:
            is_function[8][i] = True
            is_function[i][8] = True
    for i in range(1, 9):
        is_function[8][size - i] = True
    for i in range(1, 8):
        is_function[size - i][8] = True

    if version >= 7:
        ver_bits = _bch_version(version)
        for i in range(18):
            bit = bool((ver_bits >> i) & 1)
            a = size - 11 + (i % 3)
            b = i // 3
            set_fn(a, b, bit)
            set_fn(b, a, bit)

    return modules, is_function


def _place_codewords(
    modules: list[list[bool]],
    is_function: list[list[bool]],
    codewords: list[int],
) -> None:
    size = len(modules)
    bit_stream: list[bool] = []
    for cw in codewords:
        for shift in range(7, -1, -1):
            bit_stream.append(bool((cw >> shift) & 1))

    bit_idx = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for row in rows:
            for dc in (0, -1):
                c = col + dc
                if not is_function[row][c]:
                    if bit_idx < len(bit_stream):
                        modules[row][c] = bit_stream[bit_idx]
                        bit_idx += 1
                    else:
                        modules[row][c] = False
        upward = not upward
        col -= 2


def _apply_format_info(
    modules: list[list[bool]],
    ec_format_bits: int,
    mask_id: int,
) -> None:
    size = len(modules)
    fmt = _bch_format(ec_format_bits, mask_id)

    for i in range(6):
        modules[8][i] = bool((fmt >> (14 - i)) & 1)
    modules[8][7] = bool((fmt >> 8) & 1)
    modules[8][8] = bool((fmt >> 7) & 1)
    modules[7][8] = bool((fmt >> 6) & 1)
    for i in range(6):
        modules[5 - i][8] = bool((fmt >> (5 - i)) & 1)

    for i in range(7):
        modules[size - 1 - i][8] = bool((fmt >> (14 - i)) & 1)
    for i in range(8):
        modules[8][size - 8 + i] = bool((fmt >> (7 - i)) & 1)


def _penalty_score(modules: list[list[bool]]) -> int:
    size = len(modules)
    score = 0

    for r in range(size):
        run = 1
        for c in range(1, size):
            if modules[r][c] == modules[r][c - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)

    for c in range(size):
        run = 1
        for r in range(1, size):
            if modules[r][c] == modules[r - 1][c]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)

    for r in range(size - 1):
        for c in range(size - 1):
            v = modules[r][c]
            if (
                modules[r][c + 1] == v
                and modules[r + 1][c] == v
                and modules[r + 1][c + 1] == v
            ):
                score += 3

    p1 = (True, False, True, True, True, False, True, False, False, False, False)
    p2 = (False, False, False, False, True, False, True, True, True, False, True)
    for r in range(size):
        row = modules[r]
        for c in range(size - 10):
            seg = tuple(row[c : c + 11])
            if seg == p1 or seg == p2:
                score += 40
    for c in range(size):
        for r in range(size - 10):
            seg = tuple(modules[r + k][c] for k in range(11))
            if seg == p1 or seg == p2:
                score += 40

    dark = sum(1 for row in modules for cell in row if cell)
    total = size * size
    pct = (dark * 100) // total
    prev5 = abs(pct - 50) // 5
    next5 = abs(pct + 1 - 50) // 5
    score += min(prev5, next5) * 10

    return score


def encode_qr_matrix(text: str) -> list[list[bool]]:
    """Encode a UTF-8 string into an ISO/IEC 18004 QR boolean matrix."""
    payload = text.encode("utf-8")
    spec = _select_spec(len(payload))
    data_cw = _encode_data_codewords(payload, spec)
    final_cw = _interleave_codewords(data_cw, spec)

    base_modules, is_function = _build_base_matrix(spec.version)
    _place_codewords(base_modules, is_function, final_cw)

    size = len(base_modules)
    best_matrix: list[list[bool]] | None = None
    best_penalty: int | None = None

    for mask_id, mask_fn in enumerate(_MASK_FUNCS):
        cand = [row[:] for row in base_modules]
        for r in range(size):
            for c in range(size):
                if not is_function[r][c] and mask_fn(r, c):
                    cand[r][c] = not cand[r][c]
        _apply_format_info(cand, spec.ec_format_bits, mask_id)
        pen = _penalty_score(cand)
        if best_penalty is None or pen < best_penalty:
            best_penalty = pen
            best_matrix = cand

    assert best_matrix is not None
    return best_matrix


@lru_cache(maxsize=128)
def render_qr_svg(text: str, quiet_zone: int = 4) -> str:
    """Render a crisp, scannable QR code SVG for the given text."""
    matrix = encode_qr_matrix(text)
    n = len(matrix)
    total = n + quiet_zone * 2

    paths: list[str] = []
    for r, row in enumerate(matrix):
        c = 0
        while c < n:
            if row[c]:
                start = c
                while c < n and row[c]:
                    c += 1
                width = c - start
                paths.append(
                    f"M{start + quiet_zone},{r + quiet_zone}h{width}v1h-{width}z"
                )
            else:
                c += 1

    path_d = "".join(paths)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" '
        f'width="100%" height="100%" shape-rendering="crispEdges" '
        f'role="img" aria-label="QR code">'
        f'<rect width="{total}" height="{total}" fill="#ffffff"/>'
        f'<path d="{path_d}" fill="#0b0d10"/>'
        f"</svg>"
    )
