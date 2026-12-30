"""Lit une colonne d'un fichier Parquet, avec Python seul. Juste ce que demande tools/musique.py : des colonnes simples ou des listes, sans compression, en snappy,
en gzip ou en zstd (il faut alors l'outil du même nom). Le format : https://parquet.apache.org/docs/file-format/

    file = Parquet(octets)
    file.column("user_id")                    une valeur par ligne, None s'il n'y en a pas
    file.lists("artist_mbids.list.element")   une liste par ligne
"""
from __future__ import annotations

import struct
import subprocess
import zlib


class _Thrift:
    """L'écriture compacte des en-têtes : chaque champ porte un numéro, les valeurs sont rendues dans {numéro: valeur}."""

    def __init__(self, data: bytes, at: int = 0):
        self.data, self.at = data, at

    def byte(self) -> int:
        self.at += 1
        return self.data[self.at - 1]

    def number(self) -> int:
        out = shift = 0
        while True:
            x = self.byte()
            out |= (x & 127) << shift
            shift += 7
            if x < 128:
                return out

    def signed(self) -> int:
        n = self.number()
        return (n >> 1) ^ -(n & 1)

    def value(self, kind: int):
        if kind in (1, 2):
            return kind == 1
        if kind == 3:
            return self.byte()
        if kind in (4, 5, 6):
            return self.signed()
        if kind == 7:
            self.at += 8
            return struct.unpack_from("<d", self.data, self.at - 8)[0]
        if kind == 8:
            size = self.number()
            self.at += size
            return bytes(self.data[self.at - size:self.at])
        if kind in (9, 10):
            head = self.byte()
            size, inner = head >> 4, head & 15
            size = self.number() if size == 15 else size
            return [self.byte() == 1 if inner in (1, 2) else self.value(inner) for _ in range(size)]
        if kind == 11:
            size = self.number()
            kinds = self.byte() if size else 0
            return {str(self.value(kinds >> 4)): self.value(kinds & 15) for _ in range(size)}
        if kind == 12:
            return self.fields()
        raise ValueError("type %d" % kind)

    def fields(self) -> dict:
        out, last = {}, 0
        while True:
            head = self.byte()
            if not head:
                return out
            last = last + (head >> 4) if head >> 4 else self.signed()
            out[last] = self.value(head & 15)


def _snappy(data: bytes) -> bytes:
    size = shift = at = 0
    while True:
        x = data[at]
        at += 1
        size |= (x & 127) << shift
        shift += 7
        if x < 128:
            break
    out = bytearray()
    while at < len(data):
        tag, kind = data[at] >> 2, data[at] & 3
        at += 1
        if kind == 0:                                       # des octets tels quels
            if tag > 59:
                more = tag - 59
                tag = int.from_bytes(data[at:at + more], "little")
                at += more
            out += data[at:at + tag + 1]
            at += tag + 1
            continue
        if kind == 1:                                       # une copie de ce qui vient d'être écrit
            count, back = (tag & 7) + 4, tag >> 3 << 8 | data[at]
            at += 1
        else:
            wide = 2 if kind == 2 else 4
            count, back = tag + 1, int.from_bytes(data[at:at + wide], "little")
            at += wide
        start = len(out) - back
        out += (bytes(out[start:start + count]) * (count // back + 1))[:count]
    if len(out) != size:
        raise ValueError("snappy : taille inattendue")
    return bytes(out)


def _open(codec: int, data: bytes) -> bytes:
    if codec == 0 or not data:
        return data
    if codec == 1:
        return _snappy(data)
    if codec == 2:
        return zlib.decompress(data, 47)
    if codec == 6:
        return subprocess.run(["zstd", "-dcq"], input=data, stdout=subprocess.PIPE, check=True).stdout
    raise ValueError("compression %d" % codec)


def _levels(data: bytes, at: int, end: int, width: int, count: int) -> list:
    """Des petits nombres, écrits soit par répétitions, soit serrés les uns contre les autres."""
    out, size, mask = [], (width + 7) // 8, (1 << width) - 1
    while len(out) < count and at < end:
        head = _Thrift(data, at)
        n, at = head.number(), head.at
        if n & 1:
            for _ in range(n >> 1):
                block = int.from_bytes(data[at:at + width], "little")
                out += [block >> i * width & mask for i in range(8)]
                at += width
        else:
            out += [int.from_bytes(data[at:at + size], "little")] * (n >> 1)
            at += size
    return out[:count]


def _plain(kind: int, data: bytes, at: int, count: int, length: int) -> list:
    if kind == 0:
        return [bool(data[at + i // 8] >> i % 8 & 1) for i in range(count)]
    if kind in (1, 2, 4, 5):
        return list(struct.unpack_from("<%d%s" % (count, {1: "i", 2: "q", 4: "f", 5: "d"}[kind]), data, at))
    if kind in (3, 7):
        length = 12 if kind == 3 else length
        return [data[at + i * length:at + (i + 1) * length] for i in range(count)]
    out = []
    for _ in range(count):
        size = int.from_bytes(data[at:at + 4], "little")
        out.append(data[at + 4:at + 4 + size])
        at += 4 + size
    return out


class Parquet:
    def __init__(self, data: bytes):
        if data[:4] != b"PAR1" or data[-4:] != b"PAR1":
            raise ValueError("ce n'est pas un fichier Parquet")
        self.data = data
        self.meta = _Thrift(data, len(data) - 8 - int.from_bytes(data[-8:-4], "little")).fields()
        self.leaves, rows = {}, iter(self.meta[2])

        def walk(count, path, full, many):
            for _ in range(count):
                e = next(rows)
                name, full_, many_ = path + (e[4].decode(),), full + (e.get(3, 0) > 0), many + (e.get(3, 0) == 2)
                if e.get(5):
                    walk(e[5], name, full_, many_)
                else:
                    self.leaves[".".join(name)] = (e.get(1), e.get(2) or 0, full_, many_)
        walk(next(rows)[5], (), 0, 0)

    def _read(self, name: str) -> tuple:
        """(les valeurs présentes, pour chaque place si une valeur s'y trouve, pour chaque place si elle continue la ligne d'avant)."""
        kind, length, full, many = self.leaves[name]
        values, there, follows = [], [], []
        for group in self.meta[4]:
            chunk = next(c[3] for c in group[1] if ".".join(p.decode() for p in c[3][3]) == name)
            at, left, words = min(chunk[9], chunk.get(11) or chunk[9]), chunk[5], []
            while left > 0:
                head = _Thrift(self.data, at)
                page = head.fields()
                body, at = self.data[head.at:head.at + page[3]], head.at + page[3]
                if page[1] == 2:                            # le dictionnaire de la colonne
                    words = _plain(kind, _open(chunk[4], body), 0, page[7][1], length)
                    continue
                if page[1] == 3:                            # deuxième version des pages : les niveaux ne sont pas comprimés
                    info = page[8]
                    count, how, a, b = info[1], info[4], info[6], info[6] + info[5]
                    reps = _levels(body, 0, a, many.bit_length(), count) if many else [0] * count
                    defs = _levels(body, a, b, full.bit_length(), count) if full else [0] * count
                    body, a = _open(chunk[4], body[b:]) if info.get(7, True) else body[b:], 0
                else:
                    info, body, a = page[5], _open(chunk[4], body), 0
                    count, how, found = info[1], info[2], []
                    for top in (many, full):
                        size = int.from_bytes(body[a:a + 4], "little") if top else 0
                        found.append(_levels(body, a + 4, a + 4 + size, top.bit_length(), count) if top else [0] * count)
                        a += 4 + size if top else 0
                    reps, defs = found
                left -= count
                here = [d == full for d in defs]
                if how in (2, 8):
                    values += [words[i] for i in _levels(body, a + 1, len(body), body[a], sum(here))] if any(here) else []
                elif how == 0:
                    values += _plain(kind, body, a, sum(here), length)
                else:
                    raise ValueError("encodage %d" % how)
                there += here
                follows += [r > 0 for r in reps]
        return values, there, follows

    def column(self, name: str) -> list:
        values, there, _ = self._read(name)
        values = iter(values)
        return [next(values) if x else None for x in there]

    def lists(self, name: str) -> list:
        values, there, follows = self._read(name)
        values, out = iter(values), []
        for x, more in zip(there, follows):
            if not more:
                out.append([])
            if x:
                out[-1].append(next(values))
        return out
