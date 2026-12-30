#!/usr/bin/env python3
"""Ambil bukti baca-saja dari semua MikroTik di inventaris lewat SSH.

  python3 kumpulkan_bukti.py --inventaris inventaris.csv --user audit \\
      --saya-pemilik-perangkat [--out bukti] [--hanya nama1,nama2]

Memakai program ssh dan kunci SSH yang sudah terpasang; password tidak
didukung. Kunci host harus sudah dikenal di known_hosts. Tidak ada konfigurasi
yang diubah. Hasil: <out>/<nama>/{export.rsc,log.txt,user.txt,perangkat.txt}
beserta SHA256SUMS. Isinya sensitif: simpan terbatas, jangan masuk repo.
Kode keluar: 0 semua lengkap, 1 ada yang gagal, 2 salah pemakaian.
"""
import argparse
import csv
import hashlib
import ipaddress
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

GALAT = re.compile(r"^(?:bad command name|expected end of command|syntax error|"
                   r"input does not match|not enough permissions)", re.I | re.M)


def gagal(pesan):
    print(pesan, file=sys.stderr)
    sys.exit(2)


def baca_inventaris(path):
    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            baris = [{k: (v or "").strip() for k, v in r.items() if k}
                     for r in csv.DictReader(fh)]
    except OSError as err:
        gagal(f"Tidak bisa membaca {path}: {err}")
    nama = [r.get("nama", "") for r in baris]
    if not baris or len(set(nama)) != len(nama):
        gagal("Inventaris kosong atau ada nama perangkat yang ganda.")
    for n in nama:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", n):
            gagal(f"Nama perangkat tidak valid: {n!r} (huruf, angka, _ . -)")
    return baris


def ssh(ip, port, user, perintah, batas):
    cmd = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
           "-o", "ConnectTimeout=10", "-p", str(port), "-l", user, "--", ip, perintah]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=batas, check=False,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, "waktu habis"
    teks = p.stdout.decode("utf-8", errors="replace")
    if p.returncode == 255:
        pesan = p.stderr.decode("utf-8", errors="replace").strip().splitlines()
        return None, pesan[-1] if pesan else "SSH gagal"
    if GALAT.search(teks[:500]):
        return None, teks.strip().splitlines()[0]
    return teks, None


def ambil(r, user, akar, batas):
    ip, port = r["ip_manajemen"], int(r.get("port_ssh") or 22)
    sumber, err = ssh(ip, port, user, "/system resource print", batas)
    if sumber is None:
        return r["nama"], [f"tidak bisa diakses: {err}"]
    versi = re.search(r"version:\s*(\d+)", sumber)
    # v6 menampilkan rahasia di export kecuali diminta; v7 sudah menyembunyikannya.
    v6 = bool(versi) and versi.group(1) == "6"
    perintah = {
        "export.rsc": "/export hide-sensitive" if v6 else "/export",
        "log.txt": "/log print without-paging",
        "user.txt": "/user print detail without-paging",
    }
    folder = akar / r["nama"]
    folder.mkdir(mode=0o700)
    isi, masalah = {}, []
    for berkas, p in perintah.items():
        teks, err = ssh(ip, port, user, p, batas)
        if teks is None or (berkas != "log.txt" and not teks.strip()):
            masalah.append(f"{berkas}: {err or 'kosong'}")
        else:
            isi[berkas] = teks
    mode, err = ssh(ip, port, user, "/system device-mode print", batas)
    if mode is None and not v6:
        masalah.append(f"device-mode: {err}")
    isi["perangkat.txt"] = sumber + "\n" + (mode or "")
    jumlah = []
    for berkas, teks in isi.items():
        data = teks.encode("utf-8")
        (folder / berkas).write_bytes(data)
        jumlah.append(f"{hashlib.sha256(data).hexdigest()}  {berkas}")
    (folder / "SHA256SUMS").write_text("\n".join(jumlah) + "\n", encoding="utf-8")
    return r["nama"], masalah


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inventaris", required=True)
    ap.add_argument("--user", required=True, help="akun RouterOS grup read")
    ap.add_argument("--saya-pemilik-perangkat", action="store_true",
                    help="wajib: pernyataan bahwa semua perangkat milik operator")
    ap.add_argument("--out", help="folder baru; bawaan bukti-<waktu>")
    ap.add_argument("--hanya", help="nama perangkat dipisah koma")
    ap.add_argument("--paralel", type=int, default=4, help="1-16, bawaan 4")
    ap.add_argument("--timeout", type=int, default=120, help="detik per perintah")
    a = ap.parse_args()
    if not a.saya_pemilik_perangkat:
        gagal("Ditolak: tambahkan --saya-pemilik-perangkat.")
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.+-]*", a.user):
        gagal("Nama user tidak valid.")
    if not 1 <= a.paralel <= 16:
        gagal("--paralel harus 1-16.")

    baris = baca_inventaris(a.inventaris)
    if a.hanya:
        pilih = set(a.hanya.split(","))
        asing = pilih - {r["nama"] for r in baris}
        if asing:
            gagal(f"Tidak ada di inventaris: {', '.join(sorted(asing))}")
        baris = [r for r in baris if r["nama"] in pilih]
    target = [r for r in baris if r.get("vendor", "").lower() == "mikrotik"]
    lewati = [r["nama"] for r in baris if r not in target]
    for r in target:
        try:
            ipaddress.ip_address(r.get("ip_manajemen", ""))
            if not 0 < int(r.get("port_ssh") or 22) < 65536:
                raise ValueError
        except ValueError:
            gagal(f"ip_manajemen atau port_ssh tidak valid: {r['nama']}")

    os.umask(0o077)
    akar = Path(a.out or f"bukti-{datetime.now():%Y%m%d-%H%M%S}")
    try:
        akar.mkdir(mode=0o700, parents=True)
    except FileExistsError:
        gagal(f"Folder {akar} sudah ada; bukti lama tidak ditimpa.")
    ada_gagal = False
    with ThreadPoolExecutor(a.paralel) as kolam:
        for nama, masalah in kolam.map(lambda r: ambil(r, a.user, akar, a.timeout), target):
            ada_gagal |= bool(masalah)
            print(f"{'GAGAL ' if masalah else 'OK    '} {nama}"
                  + (f"  {'; '.join(masalah)}" if masalah else ""))
    if lewati:
        print(f"Bukan MikroTik, periksa manual: {', '.join(lewati)}")
    print(f"Bukti tersimpan di {akar}")
    sys.exit(1 if ada_gagal else 0)


if __name__ == "__main__":
    main()
