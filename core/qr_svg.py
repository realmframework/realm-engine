"""Pure-Python scannable QR Code (Version 5-L, up to 106 bytes) -> crisp monochrome SVG (0 deps)."""

from __future__ import annotations

_SIZE = 37  # Version 5 QR (37x37 modules, 108 data codewords, 26 EC codewords, Level L)
_DATA_CW, _EC_CW = 108, 26


def _gf_mul(a: int, b: int) -> int:
    res = 0
    for _ in range(8):
        if b & 1:
            res ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1D
        b >>= 1
    return res


def _rs_gen(degree: int) -> list[int]:
    poly = [1]
    root = 1
    for _ in range(degree):
        nxt = [0] * (len(poly) + 1)
        for i, p in enumerate(poly):
            nxt[i] ^= p
            nxt[i + 1] ^= _gf_mul(p, root)
        poly = nxt
        root = _gf_mul(root, 2)
    return poly


def _rs_ec(data: list[int], ec_len: int) -> list[int]:
    gen = _rs_gen(ec_len)
    rem = [0] * ec_len
    for b in data:
        factor = b ^ rem[0]
        rem = rem[1:] + [0]
        if factor:
            for i in range(ec_len):
                rem[i] ^= _gf_mul(gen[i + 1], factor)
    return rem


def _encode_data(raw: bytes) -> list[int]:
    payload = raw[:106]
    bits: list[int] = [0, 1, 0, 0]  # Byte mode indicator
    for b in (len(payload), *payload):
        bits.extend((b >> i) & 1 for i in range(7, -1, -1))
    cap = _DATA_CW * 8
    bits.extend([0] * min(4, max(0, cap - len(bits))))
    while len(bits) % 8:
        bits.append(0)
    cws = [sum(bits[i + k] << (7 - k) for k in range(8)) for i in range(0, len(bits), 8)]
    pad = (0xEC, 0x11)
    while len(cws) < _DATA_CW:
        cws.append(pad[len(cws) % 2])
    return cws + _rs_ec(cws, _EC_CW)


def _place_finder(grid: list[list[int]], used: list[list[bool]], r0: int, c0: int) -> None:
    for dr in range(-1, 8):
        for dc in range(-1, 8):
            r, c = r0 + dr, c0 + dc
            if 0 <= r < _SIZE and 0 <= c < _SIZE:
                in_b = 0 <= dr <= 6 and 0 <= dc <= 6
                val = 1 if (in_b and (dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4))) else 0
                grid[r][c], used[r][c] = val, True


def _place_align(grid: list[list[int]], used: list[list[bool]], r0: int, c0: int) -> None:
    for dr in range(-2, 3):
        for dc in range(-2, 3):
            val = 1 if (max(abs(dr), abs(dc)) in (0, 2)) else 0
            grid[r0 + dr][c0 + dc], used[r0 + dr][c0 + dc] = val, True


def _build_matrix(text: str) -> list[list[int]]:
    grid = [[0] * _SIZE for _ in range(_SIZE)]
    used = [[False] * _SIZE for _ in range(_SIZE)]
    for r0, c0 in ((0, 0), (0, _SIZE - 7), (_SIZE - 7, 0)):
        _place_finder(grid, used, r0, c0)
    _place_align(grid, used, 30, 30)  # Version 5 alignment center (30, 30)
    for i in range(8, _SIZE - 8):
        grid[6][i], used[6][i] = (1 - i % 2), True
        grid[i][6], used[i][6] = (1 - i % 2), True
    grid[_SIZE - 8][8], used[_SIZE - 8][8] = 1, True  # Dark module
    # Reserve format info strips (filled after data)
    for i in range(9):
        used[8][i] = used[i][8] = True
    for i in range(8):
        used[8][_SIZE - 1 - i] = used[_SIZE - 1 - i][8] = True
    # Fill data bits zigzag upward/downward with mask 0 ((r + c) % 2 == 0)
    all_bits = [(cw >> k) & 1 for cw in _encode_data(text.encode("utf-8")) for k in range(7, -1, -1)]
    bit_i, col, up = 0, _SIZE - 1, True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(_SIZE - 1, -1, -1) if up else range(_SIZE)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not used[r][c]:
                    b = all_bits[bit_i] if bit_i < len(all_bits) else 0
                    bit_i += 1
                    grid[r][c] = b ^ (1 if (r + c) % 2 == 0 else 0)
        col -= 2
        up = not up
    # Format info for EC Level L (01) + Mask 0 (000) -> 15-bit BCH + XOR 0x5412 = 0x77C4
    fmt = 0x77C4
    f_bits = [(fmt >> i) & 1 for i in range(14, -1, -1)]
    tl_r = [0, 1, 2, 3, 4, 5, 7, 8, 8, 8, 8, 8, 8, 8, 8]
    tl_c = [8, 8, 8, 8, 8, 8, 8, 8, 7, 5, 4, 3, 2, 1, 0]
    for i in range(15):
        grid[tl_r[i]][tl_c[i]] = f_bits[i]
        if i < 7:
            grid[_SIZE - 1 - i][8] = f_bits[i]
        else:
            grid[8][_SIZE - 15 + i] = f_bits[i]
    return grid


def render_qr_svg(text: str, *, px: int = 164) -> str:
    """Render a crisp, scannable inline SVG QR code with 4-module quiet zone."""
    mat = _build_matrix(text)
    q = 4
    vb = _SIZE + 2 * q
    rects = "".join(f'<rect x="{c + q}" y="{r + q}" width="1" height="1"/>' for r in range(_SIZE) for c in range(_SIZE) if mat[r][c])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb} {vb}" width="{px}" height="{px}" '
        f'role="img" aria-label="Companion pairing QR code" shape-rendering="crispEdges">'
        f'<rect width="{vb}" height="{vb}" fill="#FFFFFF" rx="2"/>'
        f'<g fill="#0B1020">{rects}</g></svg>'
    )
