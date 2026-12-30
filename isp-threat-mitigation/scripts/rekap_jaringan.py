#!/usr/bin/env python3
"""Rekap seluruh jaringan: perangkat mana yang terdampak dan apa buktinya.

  python3 rekap_jaringan.py --inventaris inventaris.csv --bukti bukti-... \\
      [--port hasil.json] [--user-sah eka,audit,billing] [--out rekap.md] [--csv rekap.csv]
      [--json rekap.json]

--bukti : folder dari kumpulkan_bukti.py (satu subfolder per perangkat).
--user-sah : semua nama user yang sah; user lain ditandai per perangkat.
--port  : hasil JSON cek_port_publik.py yang dijalankan dari luar jaringan.
Offline, tidak menyentuh perangkat.
Kode keluar: 0 tanpa perangkat terdampak, 1 ada yang terdampak atau belum
diperiksa, 2 salah pemakaian.
"""
import argparse
import csv
import ipaddress
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_export_mikrotik as audit  # noqa: E402
import audit_olt  # noqa: E402
from kumpulkan_bukti import baca_inventaris, gagal  # noqa: E402

BERKAS = {"export": "export.rsc", "log": "log.txt", "user": "user.txt",
          "perangkat": "perangkat.txt"}
STATUS = ["INDIKASI DISUSUPI", "RENTAN DAN TERBUKA", "PERLU DIPERBAIKI",
          "BELUM DIPERIKSA", "PERLU DITINJAU", "TANPA TEMUAN"]
ARTI = {
    "INDIKASI DISUSUPI": "Hentikan perubahan, amankan bukti, putuskan isolasi",
    "RENTAN DAN TERBUKA": "Batasi akses sekarang, lalu periksa penyusupan dan patch",
    "PERLU DIPERBAIKI": "Jadwalkan perbaikan sesuai prioritas",
    "BELUM DIPERIKSA": "Belum bisa dinilai; lengkapi pemeriksaannya",
    "PERLU DITINJAU": "Pastikan pemilik tiap entri",
    "TANPA TEMUAN": "Tidak ada temuan pada yang diperiksa; bukan jaminan bersih",
}


def dieksploitasi(versi):
    """True bila versi RouterOS terkena celah yang sudah dieksploitasi."""
    if not re.fullmatch(r"\d+(\.\d+)+", versi or ""):
        return None
    batas = json.loads(audit.DATA.read_text(encoding="utf-8"))["dieksploitasi_sebelum"]["diperbaiki_di"]
    v = audit.angka(versi)
    cabang = {audit.angka(c): audit.angka(m) for c, m in batas.items()}
    if v[:2] in cabang:
        return v < cabang[v[:2]]
    return v[:2] < max(c for c in cabang if c[0] == v[0]) if v[0] in (6, 7) else None


def nilai(r, bukti, port, dipindai, sah):
    mikrotik = r.get("vendor", "").lower() == "mikrotik"
    folder = bukti / r["nama"]
    isi = {k: audit.baca(folder / f) if (folder / f).is_file() else None
           for k, f in BERKAS.items()} if mikrotik else {}
    temuan = audit.periksa(**isi) if mikrotik else []
    versi = r.get("versi", "")
    olt = None if mikrotik else audit_olt.cari_vendor(r.get("vendor", ""))
    berkas_olt = {}
    if olt:
        berkas_olt = {k: audit.baca(folder / f) if (folder / f).is_file() else None
                      for k, f in (("versi", "olt-versi.txt"), ("config", "olt-config.txt"))}
        temuan = audit_olt.periksa(olt, r.get("model", ""),
                                   (berkas_olt["versi"] or "") + "\n" + versi, berkas_olt["config"])
    for teks in (isi.get("export"), isi.get("perangkat")):
        m = re.search(r"(?:by RouterOS|version:)\s*(\d+(?:\.\d+)+\w*)", teks or "")
        if m:
            versi = m.group(1)
            break

    ip = set()
    for x in re.split(r"[;\s]+", r.get("ip_publik", "")):
        if x:
            try:
                ip.add(str(ipaddress.ip_address(x)))
            except ValueError:
                gagal(f"ip_publik tidak valid pada {r['nama']}: {x}")
    buka = [p for p in port if p["ip"] in ip and not p["diizinkan"]]
    for p in buka:
        temuan.insert(0, {"tingkat": "TINGGI",
                          "temuan": f"{p['ip']} tcp/{p['port']} {p['layanan']} terbuka ke publik"})
    user = set(re.findall(r'\bname="([^"]*)"', isi.get("user") or ""))
    if sah is not None:
        for u in sorted(user - sah):
            temuan.insert(0, {"tingkat": "TINGGI",
                              "temuan": f"User '{u}' tidak ada di daftar user sah; konfirmasi pemiliknya"})

    belum = [k for k in ("export", "log", "user", "perangkat") if isi.get(k) is None] if mikrotik \
        else [f"olt-{k}.txt" for k, t in berkas_olt.items() if not t] if olt \
        else ["konfigurasi dan versi (cek manual ke vendor)"]
    if ip and not ip <= dipindai:
        belum.append("port publik")
    if not ip:
        belum.append("ip_publik kosong di inventaris")

    manual = r.get("dieksploitasi", "").lower()
    eks = {"ya": True, "tidak": False}.get(manual)
    if mikrotik and dieksploitasi(versi) is not None:
        eks = dieksploitasi(versi) or eks is True
    if eks and mikrotik and dieksploitasi(versi):
        temuan.insert(0, {"tingkat": "TINGGI",
                          "temuan": f"RouterOS {versi} terkena celah SSH yang sudah dieksploitasi"})
    # Paparan yang belum dicek dianggap terbuka agar tidak salah menurunkan prioritas.
    terpapar = bool(buka) or (bool(ip) and not ip <= dipindai)
    inti = r.get("inti_atau_banyak_pelanggan", "").lower() == "ya"
    kritis = any(t["tingkat"] == "KRITIS" for t in temuan)
    if kritis or (eks and terpapar):
        prioritas = 1
    elif sum((bool(eks), terpapar, inti)) >= 2:
        prioritas = 2
    else:
        prioritas = 3

    tingkat = {t["tingkat"] for t in temuan}
    if kritis:
        status = STATUS[0]
    elif eks and buka:
        status = STATUS[1]
    elif tingkat & {"TINGGI", "SEDANG"} or eks:
        status = STATUS[2]
    elif belum and belum != ["ip_publik kosong di inventaris"]:
        status, prioritas = STATUS[3], "?"
    elif temuan:
        status = STATUS[4]
    else:
        status = STATUS[5]
    temuan.sort(key=lambda t: audit.URUT[t["tingkat"]])
    return {"nama": r["nama"], "peran": r.get("peran", ""), "versi": versi or "?",
            "status": status, "prioritas": prioritas, "pic": r.get("pic", ""),
            "temuan": temuan, "belum": belum, "ip": ip, "user": user}


def sel(teks):
    return str(teks).replace("|", "\\|").replace("\n", " ")


def markdown(hasil, asing):
    o = ["# Rekap perangkat terdampak", "",
         "Rahasia. Hanya untuk tim internal.", "", "| Status | Jumlah | Tindakan |", "| --- | --- | --- |"]
    for s in STATUS:
        n = sum(h["status"] == s for h in hasil)
        if n:
            o.append(f"| {s} | {n} | {ARTI[s]} |")
    o += ["", "| Perangkat | Peran | Versi | Status | Prioritas | Temuan utama | PIC |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for h in hasil:
        utama = h["temuan"][0]["temuan"] if h["temuan"] else "-"
        o.append("| " + " | ".join(sel(x) for x in (
            h["nama"], h["peran"], h["versi"], h["status"], h["prioritas"], utama, h["pic"] or "belum ada")) + " |")
    o += ["", "## Rincian"]
    for h in hasil:
        o += ["", f"### {h['nama']}: {h['status']}", ""]
        o += [f"- [{t['tingkat']}] {t['temuan']}" for t in h["temuan"]] or [
            "- Belum bisa dinilai" if h["status"] == STATUS[3] else "- Tidak ada temuan"]
        if h["user"]:
            o.append(f"- User di perangkat: {', '.join(sorted(h['user']))}")
        if h["belum"]:
            o.append(f"- Belum diperiksa: {', '.join(h['belum'])}")
    if asing:
        o += ["", "## Port terbuka di IP yang tidak ada di inventaris", "",
              "Bisa pelanggan, bisa perangkat yang terlupa. Cari pemiliknya.", ""]
        o += [f"- {p['ip']} tcp/{p['port']} {p['layanan']}" for p in asing]
    return "\n".join(o) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inventaris", required=True)
    ap.add_argument("--bukti", required=True)
    ap.add_argument("--port", help="hasil JSON cek_port_publik.py")
    ap.add_argument("--user-sah", help="nama user sah di semua router, dipisah koma")
    ap.add_argument("--out", help="simpan rekap Markdown")
    ap.add_argument("--csv", help="simpan ringkasan CSV")
    ap.add_argument("--json", help="simpan JSON untuk skill isp-bssn-report")
    a = ap.parse_args()
    bukti = Path(a.bukti)
    if not bukti.is_dir():
        gagal(f"Folder bukti tidak ditemukan: {bukti}")
    port, dipindai = [], set()
    if a.port:
        try:
            data = json.loads(Path(a.port).read_text(encoding="utf-8"))
            port, dipindai = data["terbuka"], set(data["target"])
        except (OSError, ValueError, KeyError) as err:
            gagal(f"Berkas port tidak bisa dipakai: {err!r}")
        if not data.get("target_menjawab"):
            print("PERINGATAN: tidak ada target yang menjawab saat cek port; "
                  "paparan dianggap belum diperiksa.", file=sys.stderr)
            dipindai = set()

    sah = {u.strip() for u in a.user_sah.split(",")} if a.user_sah else None
    hasil = [nilai(r, bukti, port, dipindai, sah) for r in baca_inventaris(a.inventaris)]
    hasil.sort(key=lambda h: (STATUS.index(h["status"]), h["prioritas"], h["nama"]))
    semua_ip = set().union(*(h["ip"] for h in hasil))
    asing = [p for p in port if p["ip"] not in semua_ip and not p["diizinkan"]]

    teks = markdown(hasil, asing)
    if a.out:
        Path(a.out).write_text(teks, encoding="utf-8")
    if a.csv:
        with open(a.csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["nama", "peran", "versi", "status", "prioritas", "temuan", "belum_diperiksa", "pic"])
            for h in hasil:
                w.writerow([h["nama"], h["peran"], h["versi"], h["status"], h["prioritas"],
                            "; ".join(t["temuan"] for t in h["temuan"]), "; ".join(h["belum"]), h["pic"]])
    if a.json:
        data = {"perangkat": [{k: h[k] for k in ("nama", "peran", "versi", "status", "prioritas",
                                                 "temuan", "belum")}
                              | {"user": sorted(h["user"])} for h in hasil],
                "port_asing": [f"{p['ip']} tcp/{p['port']}" for p in asing]}
        Path(a.json).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(teks)
    sys.exit(1 if asing or any(h["status"] in STATUS[:4] for h in hasil) else 0)


if __name__ == "__main__":
    main()
