#!/usr/bin/env python3
"""Audit offline OLT dari salinan sesi CLI. Tidak menyentuh perangkat.

  python3 audit_olt.py --vendor zte [--model C320] --versi olt-versi.txt \\
      --config olt-config.txt
  python3 audit_olt.py --daftar            # perintah baca per vendor

Berkas berisi salinan keluaran perintah versi dan konfigurasi. Hasil alat bantu,
bukan bukti OLT bersih. Kode keluar: 0 tanpa temuan, 1 ada temuan, 2 salah pakai.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_export_mikrotik as audit  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data" / "olt.json"
F = re.IGNORECASE | re.MULTILINE


def muat():
    return json.loads(DATA.read_text(encoding="utf-8"))["vendor"]


def cari_vendor(nama):
    """Kembalikan nama baku vendor OLT, atau None."""
    n = nama.strip().lower()
    for baku, v in muat().items():
        if n == baku or n in v["alias"]:
            return baku
    return None


def periksa(vendor, model="", versi=None, config=None):
    v, temuan = muat()[vendor], []

    def tambah(tingkat, pesan):
        temuan.append({"tingkat": tingkat, "temuan": f"OLT: {pesan}"})

    identitas = f"{model}\n{versi or ''}"
    for c in v["celah"]:
        if re.search(c["cari"], identitas, F) and (not c["versi"] or re.search(c["versi"], identitas, F)):
            tambah("TINGGI" if c["versi"] else "TINJAU", c["temuan"])
            if c["versi"]:
                break
    if config is not None:
        teks = re.sub(r"^[ \t]+", "", config, flags=re.M)
        snmp = re.search(r"^.*\bsnmp\b.*\bcommunity\b.*$|^snmp-server community.*$", teks, F)
        for baris in re.findall(r"^.*\bcommunity\b.*$", teks, F):
            if re.search(r"\b(public|private)\b", baris, F):
                tambah("TINGGI", "SNMP memakai community bawaan public/private")
                break
        if re.search(r"^.*\bcommunity\b.*\b(rw|write)\b.*$", teks, F):
            tambah("TINGGI", "SNMP memberi hak tulis (rw)")
        web = re.search(r"^ip http server", teks, F)
        for pola, jenis, pesan in v["wajib"]:
            relevan = {"LOGIN": True, "SNMP": bool(snmp), "HTTP": bool(web)}[jenis]
            if relevan and not re.search(pola, teks, F):
                tambah("TINGGI", pesan)
        if re.search(r"^login-access-list permit \S+ 0\.0\.0\.0 (0\.0\.0\.0|255\.255\.255\.255)", teks, F):
            tambah("TINGGI", "login-access-list mengizinkan semua alamat")
        if re.search(r"^(ip telnet server|telnet server enable|sysman service telnet enable)\b", teks, F):
            tambah("SEDANG", "Telnet aktif; kredensial terkirim tanpa enkripsi")
        elif vendor == "zte" and not re.search(v["telnet_mati"], teks, F):
            tambah("SEDANG", "'ssh server only' tidak ada; Telnet kemungkinan aktif")
        if not v["wajib"]:
            tambah("TINJAU", "Pembatasan akses login merek ini harus diperiksa manual")
    temuan.sort(key=lambda t: audit.URUT[t["tingkat"]])
    return temuan


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--daftar", action="store_true")
    ap.add_argument("--vendor")
    ap.add_argument("--model", default="")
    ap.add_argument("--versi")
    ap.add_argument("--config")
    a = ap.parse_args()
    if a.daftar:
        for n, v in muat().items():
            print(f"{n}: {', '.join(v['perintah']) or '-'}  [{v['keyakinan']}]")
        return
    vendor = cari_vendor(a.vendor or "")
    if not vendor:
        ap.error("vendor tidak dikenal; lihat --daftar")
    if not (a.versi or a.config or a.model):
        ap.error("beri --model, --versi, atau --config")
    temuan = periksa(vendor, a.model, *(audit.baca(p) if p else None for p in (a.versi, a.config)))
    for t in temuan:
        print(f"[{t['tingkat']}] {t['temuan']}")
    if not a.config or not a.versi:
        print("Belum lengkap: periksa versi dan konfigurasi.")
    if not temuan:
        print("Tidak ada temuan pada berkas ini. Ini bukan bukti OLT bersih.")
    sys.exit(1 if temuan else 0)


if __name__ == "__main__":
    main()
