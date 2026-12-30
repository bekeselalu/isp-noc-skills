#!/usr/bin/env python3
"""Bandingkan dua sapuan dan tampilkan hanya yang berubah.

  python3 bandingkan_sapuan.py --lama kemarin/ --baru hari-ini/

Tiap folder berisi rekap.json dan bukti/. Isi konfigurasi yang berubah tidak
ditampilkan, hanya jumlah barisnya, supaya rahasia tidak ikut ke notifikasi.
IP disamarkan. Kode keluar: 0 tanpa perubahan, 1 ada perubahan, 2 gagal.
"""
import argparse
import difflib
import json
import re
import sys
from pathlib import Path


def muat(folder):
    data = json.loads((folder / "rekap.json").read_text(encoding="utf-8"))
    return {p["nama"]: p for p in data["perangkat"]}, set(data["port_asing"])


def konfigurasi(folder, nama):
    for f in ("export.rsc", "olt-config.txt"):
        p = folder / "bukti" / nama / f
        if p.is_file():
            teks = p.read_text(encoding="utf-8", errors="replace")
            return [b for b in teks.splitlines() if not b.startswith("#")]
    return None


def samarkan(teks):
    return re.sub(r"\b\d{1,3}\.\d{1,3}\.(\d{1,3}\.\d{1,3})\b", r"x.x.\1", teks)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lama", required=True, type=Path)
    ap.add_argument("--baru", required=True, type=Path)
    a = ap.parse_args()
    o = []
    try:
        (lama, asing_l), (baru, asing_b) = muat(a.lama), muat(a.baru)
        for nama in sorted(set(lama) | set(baru)):
            x, y = lama.get(nama), baru.get(nama)
            if x is None or y is None:
                o.append(f"{nama}: {'perangkat baru di' if x is None else 'hilang dari'} inventaris")
                continue
            if x["status"] != y["status"]:
                o.append(f"{nama}: status {x['status']} -> {y['status']}")
            # Bandingkan user hanya bila kedua sapuan berhasil membacanya.
            if x["user"] and y["user"]:
                o += [f"{nama}: USER BARU '{u}'" for u in sorted(set(y["user"]) - set(x["user"]))]
                o += [f"{nama}: user hilang '{u}'" for u in sorted(set(x["user"]) - set(y["user"]))]
            t = {i["temuan"] for i in x["temuan"]}
            o += [f"{nama}: [{i['tingkat']}] {i['temuan']}" for i in y["temuan"] if i["temuan"] not in t]
            ka, kb = konfigurasi(a.lama, nama), konfigurasi(a.baru, nama)
            if ka is not None and kb is None:
                o.append(f"{nama}: konfigurasi tidak terbaca pada sapuan ini")
            elif ka is not None and ka != kb:
                n = sum(b[:1] in "+-" and b[:3] not in ("+++", "---")
                        for b in difflib.unified_diff(ka, kb, lineterm="", n=0))
                o.append(f"{nama}: konfigurasi berubah ({n} baris); cocokkan dengan catatan perubahan")
        o += [f"Port baru terbuka di luar inventaris: {p}" for p in sorted(asing_b - asing_l)]
    except (OSError, ValueError, KeyError, TypeError) as err:
        print(f"Sapuan tidak bisa dibandingkan: {err!r}")
        sys.exit(2)
    print(samarkan("\n".join(o)) or "Tidak ada perubahan.")
    sys.exit(1 if o else 0)


if __name__ == "__main__":
    main()
