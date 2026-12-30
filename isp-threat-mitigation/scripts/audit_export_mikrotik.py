#!/usr/bin/env python3
"""Audit offline berkas MikroTik: /export, log, dan daftar user.

  python3 audit_export_mikrotik.py --export router.rsc \\
      [--log log.txt] [--user user.txt] [--json]

Tidak terhubung ke router. /export hanya memuat nilai yang berbeda dari bawaan,
jadi layanan yang tidak tercantum dianggap memakai nilai bawaan dan perlu
dikonfirmasi di perangkat. Hasil ini alat bantu, bukan bukti perangkat bersih.
Kode keluar: 0 tanpa temuan, 1 ada temuan, 2 salah pemakaian.
"""
import argparse
import json
import re
import shlex
import sys
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "routeros-minimum.json"
LAYANAN = ["telnet", "ftp", "www", "ssh", "api", "winbox", "api-ssl"]
IOC_LOG = [
    (r"login failure for user -2 from \S+ via ssh", "pola MikroTrick (CERT Polska)"),
    (r"user \S+ added by ssh:-2@", "user dibuat lewat pola MikroTrick (CERT Polska)"),
    (r"(?<![\d.])(82\.192\.72\.4|103\.102\.31\.18)(?![\d.])", "IP penyerang menurut CERT Polska"),
    (r"\bflagged\b", "penanda Flagged RouterOS"),
]
URUT = {"KRITIS": 0, "TINGGI": 1, "SEDANG": 2, "TINJAU": 3}


def baca(path):
    try:
        raw = Path(path).read_bytes()
    except OSError as err:
        print(f"Tidak bisa membaca {path}: {err}", file=sys.stderr)
        sys.exit(2)
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    return raw.decode("utf-8-sig", errors="replace")


def urai(teks):
    """Kembalikan daftar (menu, perintah, properti, baris asli)."""
    teks = re.sub(r"\\\r?\n[ \t]*", "", teks)
    menu, hasil = "", []
    for baris in teks.splitlines():
        baris = baris.strip()
        if not baris or baris.startswith("#"):
            continue
        if baris.startswith("/"):
            cocok = re.match(r"(/.*?)(?:\s+((?:add|set|remove)\b.*))?$", baris)
            menu, baris = cocok.group(1).strip(), cocok.group(2)
            if not baris:
                continue
        try:
            kata = shlex.split(baris, posix=True)
        except ValueError:
            kata = baris.split()
        prop = dict(k.split("=", 1) for k in kata[1:] if "=" in k)
        prop["_arg"] = [k for k in kata[1:] if "=" not in k]
        hasil.append((menu, kata[0], prop, baris))
    return hasil


def angka(versi):
    return tuple(int(x) for x in versi.split("."))


def cek_versi(teks, tambah):
    data = json.loads(DATA.read_text(encoding="utf-8"))
    umur = (date.today() - date.fromisoformat(data["diperbarui"])).days
    if umur > data["basi_setelah_hari"]:
        tambah("TINJAU", f"Data versi berumur {umur} hari; cek {data['sumber'][0]}")
    cocok = re.search(r"by RouterOS (\d+(?:\.\d+)+)(\S*)", teks)
    if not cocok:
        tambah("TINJAU", "Versi RouterOS tidak ditemukan di berkas export")
        return
    versi, akhiran = cocok.groups()
    if akhiran:
        tambah("TINJAU", f"RouterOS {versi}{akhiran} versi uji; cek perbaikannya manual")
        return
    v = angka(versi)
    minimum = data["minimum_per_cabang"].get(".".join(versi.split(".")[:2]))
    if minimum:
        aman = v >= angka(minimum)
    else:
        aman = v[:2] > angka(data["cabang_lebih_baru_dari"])
    if not aman:
        saran = "6.49.x" if v[0] == 6 else "7.x"
        batas = ", ".join(m for c, m in data["minimum_per_cabang"].items()
                          if c.startswith(saran[0]))
        tambah("TINGGI", f"RouterOS {versi} di bawah versi minimum ({batas})")


def cek_export(teks, tambah):
    cek_versi(teks, tambah)
    isi = urai(teks)

    def menu(nama):
        return [(c, p, b) for m, c, p, b in isi if m == nama]

    def nilai(nama, kunci, bawaan):
        for _, p, _ in menu(nama):
            bawaan = p.get(kunci, bawaan)
        return bawaan

    svc = {n: {} for n in LAYANAN}
    for _, p, _ in menu("/ip service"):
        for arg in p["_arg"]:
            for nama in arg.split(","):
                if nama in svc:
                    svc[nama].update(p)
    for nama, p in svc.items():
        if p.get("disabled") == "yes":
            continue
        ket = "" if p else " (tidak tercantum di export, konfirmasi di perangkat)"
        alamat = p.get("address", "")
        if nama in ("telnet", "ftp"):
            tambah("TINGGI" if p else "TINJAU", f"Layanan {nama} aktif{ket}")
        elif not alamat or re.search(r"(?:^|,)(?:0\.0\.0\.0|::)/0", alamat):
            tambah("TINGGI", f"Layanan {nama} tanpa batas alamat sumber{ket}")

    for nama in ("/ip socks", "/ip proxy"):
        if nilai(nama, "enabled", "no") == "yes":
            tambah("TINGGI", f"{nama} aktif; pastikan ada pemiliknya, bila tidak curigai penyusupan")
    if nilai("/tool bandwidth-server", "enabled", "yes") == "yes":
        tambah("SEDANG", "Bandwidth-server aktif (bawaan); matikan bila tidak dipakai")
    if nilai("/ip dns", "allow-remote-requests", "no") == "yes":
        tambah("SEDANG", "DNS menerima permintaan jarak jauh; pastikan tertutup dari eksternal")
    if nilai("/snmp", "enabled", "no") == "yes":
        tambah("SEDANG", "SNMP aktif; pastikan community bukan public dan dibatasi ke NMS")

    for keluarga in ("ip", "ipv6"):
        aturan = [p for c, p, _ in menu(f"/{keluarga} firewall filter")
                  if c == "add" and p.get("chain") == "input" and p.get("disabled") != "yes"]
        if any(p.get("action") in ("drop", "reject", "tarpit", "jump") for p in aturan):
            continue
        if keluarga == "ip":
            tambah("TINGGI", "Firewall input IPv4 tidak punya aturan drop")
        elif menu("/ipv6 address"):
            tambah("TINGGI", "Router punya alamat IPv6 tetapi firewall input IPv6 tidak punya drop")

    for nama, label in (("/system script", "Script"), ("/system scheduler", "Scheduler"),
                        ("/tool netwatch", "Netwatch")):
        for c, p, b in menu(nama):
            if c != "add":
                continue
            curiga = re.search(r"\bfetch\b|\bimport\b|https?://", b)
            judul = p.get("name") or p.get("host") or "?"
            tambah("TINGGI" if curiga else "TINJAU",
                   f"{label} '{judul}'" + (" memakai fetch/import/URL" if curiga else "")
                   + "; konfirmasi pemiliknya")
    for c, p, _ in menu("/ip firewall nat"):
        if c == "add" and p.get("chain") == "dstnat" and p.get("disabled") != "yes":
            tujuan = p.get("to-addresses", "router")
            port = p.get("dst-port", "semua")
            tambah("TINJAU", f"dstnat port {port} ke {tujuan}; pastikan memang perlu publik")
    for m, c, p, _ in isi:
        if c == "add" and re.fullmatch(
                r"/interface (?:(?:l2tp|pptp|sstp|ovpn)-client|gre|ipip|eoip|wireguard)", m):
            tambah("TINJAU", f"Tunnel {m.split()[-1]} '{p.get('name', '?')}'; konfirmasi pemiliknya")


def periksa(export=None, log=None, user=None, perangkat=None):
    """Periksa isi berkas (teks) dan kembalikan daftar temuan terurut."""
    temuan = []

    def tambah(tingkat, pesan):
        temuan.append({"tingkat": tingkat, "temuan": pesan})

    if export is not None:
        cek_export(export, tambah)
    if log is not None:
        if not log.strip():
            tambah("TINGGI", "Berkas log kosong; cari tahu alasannya")
        for pola, arti in IOC_LOG:
            n = len(re.findall(pola, log, re.IGNORECASE))
            if n:
                tambah("KRITIS", f"Log memuat {arti}: {n} kali")
    if user is not None and re.search(r"(?<![\w.-])ops(?![\w.-])", user):
        tambah("KRITIS", "User 'ops' ditemukan (indikator CERT Polska); konfirmasi pemiliknya")
    if perangkat is not None and re.search(r"flagged:\s*yes", perangkat, re.IGNORECASE):
        tambah("KRITIS", "device-mode berstatus flagged: yes")
    temuan.sort(key=lambda t: URUT[t["tingkat"]])
    return temuan


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--export")
    ap.add_argument("--log")
    ap.add_argument("--user", help="keluaran /user print")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not (a.export or a.log or a.user):
        ap.error("beri minimal satu berkas")

    temuan = periksa(*(baca(p) if p else None for p in (a.export, a.log, a.user)))
    if a.json:
        print(json.dumps(temuan, indent=2, ensure_ascii=False))
    else:
        for t in temuan:
            print(f"[{t['tingkat']}] {t['temuan']}")
        if any(t["tingkat"] == "KRITIS" for t in temuan):
            print("\nAda indikasi penyusupan. Hentikan perubahan, amankan bukti, "
                  "dan ikuti references/deteksi-kompromi.md.")
        belum = [n for n, v in (("export", a.export), ("log", a.log), ("user", a.user)) if not v]
        if belum:
            print(f"\nBelum diperiksa: {', '.join(belum)}.")
        if not temuan:
            print("Tidak ada temuan pada berkas ini. Ini bukan bukti perangkat bersih.")
    sys.exit(1 if temuan else 0)


if __name__ == "__main__":
    main()
