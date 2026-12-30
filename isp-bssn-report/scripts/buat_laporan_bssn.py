#!/usr/bin/env python3
"""Buat DRAF email laporan ke BSSN dan usulan advisory dari rekap jaringan.

  python3 buat_laporan_bssn.py --rekap rekap.json --jenis kerentanan \\
      --penyelenggara "PT Contoh Net" --asn 64500 \\
      --kontak "Nama PIC, +62..., noc@contoh.id" [--out laporan-bssn]

Hasil:
  laporan.eml         draf email dengan lampiran, dibuka di aplikasi email
  laporan.md          isi laporan; nama perangkat diganti alias
  usulan-advisory.md  cara mengatasi tanpa identitas ISP, untuk ditinjau BSSN
  RAHASIA-alias.csv   pencocokan alias ke perangkat; JANGAN dikirim
Skrip ini tidak mengirim email.
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.policy import SMTP
from pathlib import Path

UTAMA = "dit.ksstikmt@bssn.go.id"
INSIDEN = ["bantuanlayanan70@bssn.go.id", "ict-csirt@komdigi.go.id"]
DATA = Path(__file__).resolve().parent.parent / "data" / "mitigasi.json"
WIB = timezone(timedelta(hours=7), "WIB")


def gagal(pesan):
    print(pesan, file=sys.stderr)
    sys.exit(2)


def satu_baris(teks):
    if not teks.strip() or re.search(r"[\r\n|]", teks):
        raise argparse.ArgumentTypeError("isi satu baris tanpa tanda |")
    return teks.strip()


def kelompok(perangkat, mitigasi):
    """Petakan perangkat ke kategori. Teks temuan asli tidak pernah disalin."""
    hasil = {}
    for p in perangkat:
        for t in p["temuan"]:
            for m in mitigasi:
                if re.search(m["pola"], t["temuan"], re.IGNORECASE):
                    hasil.setdefault(m["id"], set()).add(p["alias"])
                    break
    return [(m, sorted(hasil[m["id"]])) for m in mitigasi if m["id"] in hasil]


def langkah(m):
    o = [f"{i}. {x}" for i, x in enumerate(m["langkah"], 1)]
    return o + ["", f"Verifikasi: {m['verifikasi']}"]


def laporan(a, perangkat, kel, waktu):
    jumlah = Counter(p["status"] for p in perangkat)
    o = [f"# Laporan {a.jenis} keamanan siber", "",
         "Terbatas. Hanya untuk BSSN dan pihak yang berwenang.", "",
         f"- Penyelenggara: {a.penyelenggara}", f"- ASN: {a.asn}",
         f"- Kontak 24 jam: {a.kontak}", f"- Waktu laporan: {waktu:%d-%m-%Y %H:%M} WIB", ""]
    if a.jenis == "insiden":
        o += ["## Laporan awal", "",
              "1. Sistem dan pelanggan terdampak: [ISI: layanan dan jumlah pelanggan, tanpa data pribadi]",
              "2. Waktu diketahui dan indikasinya: [ISI]",
              "3. Layanan yang terganggu: [ISI, atau tidak ada]",
              "4. Tindakan yang sudah dilakukan: [ISI]",
              "5. Bantuan yang dibutuhkan: [ISI, atau tidak ada]", ""]
    o += ["## Ringkasan pemeriksaan", "",
          f"{len(perangkat)} perangkat ada di inventaris.", "", "| Status | Jumlah |", "| --- | --- |"]
    o += [f"| {s} | {n} |" for s, n in jumlah.items()]
    o += ["", "Status adalah hasil pemeriksaan otomatis dan perlu dikonfirmasi.", "",
          "## Perangkat terdampak", "", "| Alias | Peran | Versi | Status | Prioritas |",
          "| --- | --- | --- | --- | --- |"]
    o += [f"| {p['alias']} | {p['peran']} | {p['versi']} | {p['status']} | {p['prioritas']} |"
          for p in perangkat if p["temuan"]]
    o += ["", "Nama dan alamat IP perangkat disampaikan lewat kanal yang ditentukan BSSN.", "",
          "## Temuan dan cara mengatasinya"]
    for m, alias in kel:
        o += ["", f"### {m['judul']}", "", f"Perangkat: {', '.join(alias)}", "",
              f"Risiko: {m['risiko']}", "", *langkah(m), "",
              "Status penanganan: [ISI: selesai / berjalan / terkendala dan alasannya]"]
    o += ["", "## Permohonan", "",
          "Mohon arahan BSSN atas laporan ini. Terlampir usulan advisory tanpa identitas",
          "penyelenggara, yang dapat ditinjau bila dinilai bermanfaat untuk ISP lain."]
    return "\n".join(o) + "\n"


def advisory(kel, waktu):
    o = ["# Usulan advisory: pengamanan perangkat jaringan ISP", "",
         "Status: USULAN. Belum ditinjau dan bukan terbitan BSSN.", "",
         f"- Tanggal usulan: {waktu:%d-%m-%Y}", "- Sasaran: penyelenggara jasa internet dan pengelola alamat IP",
         "- Tingkat risiko: [ditentukan BSSN]", "", "## Ringkasan", "",
         "Usulan ini merangkum kelemahan yang ditemukan pada perangkat jaringan ISP dan",
         "cara mengatasinya. Uji setiap perubahan di perangkat yang tidak kritis lebih dulu.", ""]
    ref = []
    for i, (m, _) in enumerate(kel, 1):
        o += [f"## {i}. {m['judul']}", "", f"Risiko: {m['risiko']}", "", "Cara mengatasi:", "", *langkah(m), ""]
        ref += [r for r in m["referensi"] if r not in ref]
    o += ["## Pelaporan", "",
          "Bila ditemukan indikasi insiden, laporkan ke Nasional CSIRT BSSN",
          f"({INSIDEN[0]}) dan CSIRT Sektor TIK ({INSIDEN[1]}).", ""]
    if ref:
        o += ["## Referensi", "", *(f"- {r}" for r in ref), ""]
    return "\n".join(o)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rekap", required=True, help="JSON dari rekap_jaringan.py --json")
    ap.add_argument("--jenis", required=True, choices=["kerentanan", "insiden"])
    for n in ("penyelenggara", "asn", "kontak"):
        ap.add_argument(f"--{n}", required=True, type=satu_baris)
    ap.add_argument("--out", help="folder baru; bawaan laporan-bssn-<waktu>")
    a = ap.parse_args()
    try:
        perangkat = json.loads(Path(a.rekap).read_text(encoding="utf-8"))["perangkat"]
        disusupi = any(p["status"] == "INDIKASI DISUSUPI" for p in perangkat)
        for i, p in enumerate(perangkat, 1):
            p["alias"] = f"Perangkat-{i:02d}"
            for k in ("peran", "versi"):
                p[k] = re.sub(r"[|\r\n]", " ", str(p[k]))
        kel = kelompok(perangkat, json.loads(DATA.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError) as err:
        gagal(f"Rekap tidak bisa dibaca: {err!r}")
    if not kel:
        gagal("Tidak ada temuan yang bisa dilaporkan. Draf tidak dibuat.")

    waktu = datetime.now(WIB)
    out = Path(a.out or f"laporan-bssn-{waktu:%Y%m%d-%H%M%S}")
    try:
        out.mkdir(mode=0o700, parents=True)
    except FileExistsError:
        gagal(f"Folder {out} sudah ada; draf lama tidak ditimpa.")
    lap, adv = laporan(a, perangkat, kel, waktu), advisory(kel, waktu)

    msg = EmailMessage(policy=SMTP)
    msg["To"] = UTAMA
    if a.jenis == "insiden":
        msg["Cc"] = ", ".join(INSIDEN)
    msg["Subject"] = f"Laporan {a.jenis} keamanan siber - {a.penyelenggara} (AS{a.asn.upper().removeprefix('AS')})"
    msg["X-Unsent"] = "1"
    msg.set_content(
        "Yth. Direktorat Keamanan Siber dan Sandi TIK, Media, dan Transportasi BSSN,\n\n"
        f"Bersama ini kami, {a.penyelenggara} (AS{a.asn.upper().removeprefix('AS')}), menyampaikan laporan "
        f"{a.jenis} pada jaringan kami beserta langkah penanganannya. Rinciannya ada di lampiran.\n\n"
        "Kami juga melampirkan usulan advisory tanpa identitas penyelenggara, untuk ditinjau bila "
        "bermanfaat bagi ISP lain.\n\n"
        "Nama perangkat dan alamat IP tidak kami cantumkan. Mohon informasi kanal yang aman bila data "
        f"tersebut diperlukan.\n\nKontak 24 jam: {a.kontak}\n\nHormat kami,\n{a.penyelenggara}\n")
    for nama, teks in (("laporan.md", lap), ("usulan-advisory.md", adv)):
        (out / nama).write_text(teks, encoding="utf-8")
        msg.add_attachment(teks, subtype="markdown", filename=nama)
    (out / "laporan.eml").write_bytes(msg.as_bytes())
    with open(out / "RAHASIA-alias.csv", "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerows([("alias", "nama"), *((p["alias"], p["nama"]) for p in perangkat)])

    print(f"Draf dibuat di {out}. Belum dikirim.")
    if disusupi and a.jenis == "kerentanan":
        print("PERINGATAN: ada INDIKASI DISUSUPI. Pertimbangkan --jenis insiden agar CSIRT ikut menerima.")
    n = lap.count("[ISI")
    print(f"Lengkapi {n} bagian [ISI ...] di laporan.md, lalu ganti lampirannya di email.")
    print("Jangan mengirim RAHASIA-alias.csv.")


if __name__ == "__main__":
    main()
