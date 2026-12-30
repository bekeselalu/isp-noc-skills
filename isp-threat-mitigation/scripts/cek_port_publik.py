#!/usr/bin/env python3
"""Cek port TCP yang terbuka pada IP milik SENDIRI (tanpa nmap, tanpa root).

Jalankan dari luar jaringan untuk melihat paparan ke internet:
  python3 cek_port_publik.py --target-file target.txt --saya-pemilik-target \\
      --izin izin.txt --out hasil.json

target.txt : satu IP atau CIDR per baris (IPv4 atau IPv6).
izin.txt   : port yang memang harus publik, format IP:PORT ([IPv6]:PORT).
Kode keluar: 0 sesuai izin, 1 ada port tak diizinkan, 2 salah pemakaian.
"""
import argparse
import asyncio
import ipaddress
import json
import sys
from datetime import datetime, timezone

PORTS = {
    21: "FTP", 22: "SSH", 23: "Telnet", 80: "HTTP", 179: "BGP", 443: "HTTPS",
    1080: "SOCKS", 2000: "Bandwidth test", 2323: "Telnet-alt",
    3128: "Proxy", 3306: "MySQL", 3389: "RDP", 4145: "SOCKS-alt",
    5432: "PostgreSQL", 5900: "VNC", 6379: "Redis", 7547: "TR-069",
    8080: "HTTP-alt", 8291: "Winbox", 8443: "HTTPS-alt",
    8728: "API RouterOS", 8729: "API-SSL RouterOS", 9200: "Elasticsearch",
    27017: "MongoDB",
}
MAX_HOST = 1024


def gagal(pesan):
    print(pesan, file=sys.stderr)
    sys.exit(2)


def baris(path):
    try:
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                isi = raw.split("#", 1)[0].strip()
                if isi:
                    yield isi
    except OSError as err:
        gagal(f"Tidak bisa membaca {path}: {err}")


def baca_target(path, izinkan_privat):
    hosts = {}
    for isi in baris(path):
        try:
            net = ipaddress.ip_network(isi, strict=False)
        except ValueError:
            gagal(f"Target tidak valid: {isi}")
        if net.num_addresses > MAX_HOST:
            gagal(f"{isi} terlalu besar (maksimum {MAX_HOST} alamat).")
        if not izinkan_privat and not net.is_global:
            gagal(f"Bukan alamat publik: {isi} (pakai --izinkan-privat dari dalam)")
        for ip in net:
            hosts[str(ip)] = None
        if len(hosts) > MAX_HOST:
            gagal(f"Total target lebih dari {MAX_HOST} alamat; pecah berkasnya.")
    if not hosts:
        gagal("Berkas target kosong.")
    return list(hosts)


def baca_izin(path):
    izin = set()
    for isi in baris(path):
        host, _, port = isi.rpartition(":")
        try:
            izin.add((str(ipaddress.ip_address(host.strip("[]"))), int(port)))
        except ValueError:
            gagal(f"Baris izin tidak valid: {isi} (format IP:PORT)")
    return izin


def baca_port(teks):
    try:
        ports = sorted({int(p) for p in teks.split(",")})
    except ValueError:
        gagal("--port harus angka dipisah koma.")
    if not all(0 < p < 65536 for p in ports):
        gagal("Nomor port harus 1-65535.")
    return ports


async def cek(ip, port, timeout):
    try:
        _, writer = await asyncio.wait_for(asyncio.open_connection(ip, port), timeout)
    except ConnectionRefusedError:
        return "tertutup"
    except (asyncio.TimeoutError, OSError):
        return "tanpa_jawaban"
    writer.close()
    try:
        await asyncio.wait_for(writer.wait_closed(), 1)
    except (asyncio.TimeoutError, OSError):
        pass
    return "terbuka"


async def pindai(hosts, ports, timeout, paralel):
    antrean = iter([(h, p) for p in ports for h in hosts])
    hasil = []

    async def pekerja():
        for ip, port in antrean:
            hasil.append((ip, port, await cek(ip, port, timeout)))

    await asyncio.gather(*(pekerja() for _ in range(paralel)))
    return hasil


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target-file", required=True)
    ap.add_argument("--saya-pemilik-target", action="store_true",
                    help="wajib: pernyataan bahwa semua target milik operator")
    ap.add_argument("--izin", help="berkas IP:PORT yang memang harus publik")
    ap.add_argument("--port", help="ganti daftar port, dipisah koma")
    ap.add_argument("--izinkan-privat", action="store_true")
    ap.add_argument("--timeout", type=float, default=2.0)
    ap.add_argument("--paralel", type=int, default=50, help="1-200, bawaan 50")
    ap.add_argument("--out", help="simpan hasil JSON")
    a = ap.parse_args()

    if not a.saya_pemilik_target:
        gagal("Ditolak: tambahkan --saya-pemilik-target. Memindai jaringan pihak "
              "lain tanpa izin dilarang.")
    if not 1 <= a.paralel <= 200 or a.timeout <= 0:
        gagal("--paralel harus 1-200 dan --timeout lebih dari 0.")
    hosts = baca_target(a.target_file, a.izinkan_privat)
    izin = baca_izin(a.izin) if a.izin else set()
    ports = baca_port(a.port) if a.port else sorted(PORTS)

    hasil = asyncio.run(pindai(hosts, ports, a.timeout, a.paralel))
    buka = sorted((ipaddress.ip_address(i).version, int(ipaddress.ip_address(i)), i, p)
                  for i, p, s in hasil if s == "terbuka")
    temuan = [{"ip": i, "port": p, "layanan": PORTS.get(p, "?"),
               "diizinkan": (i, p) in izin} for _, _, i, p in buka]
    langgar = [t for t in temuan if not t["diizinkan"]]
    menjawab = len({i for i, _, s in hasil if s != "tanpa_jawaban"})
    laporan = {
        "waktu_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "jumlah_target": len(hosts), "target": hosts, "target_menjawab": menjawab,
        "port_dicek": ports, "terbuka": temuan, "tak_diizinkan": len(langgar),
    }
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(laporan, fh, indent=2, ensure_ascii=False)
            fh.write("\n")

    for t in temuan:
        print(f"{'IZIN ' if t['diizinkan'] else 'TUTUP'}  {t['ip']}  "
              f"tcp/{t['port']}  {t['layanan']}")
    print(f"{len(hosts)} target, {menjawab} menjawab, {len(temuan)} port terbuka, "
          f"{len(langgar)} di luar izin.")
    if menjawab == 0:
        print("PERINGATAN: tidak ada target yang menjawab. Bisa karena firewall, "
              "bisa juga koneksi pemindai bermasalah. Uji satu port yang pasti terbuka.")
    sys.exit(1 if langgar else 0)


if __name__ == "__main__":
    main()
