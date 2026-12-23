#!/usr/bin/env python3
"""Pindai prefix SENDIRI untuk layanan amplifier dan port manajemen terbuka.

Pembungkus nmap. Jalankan dari host di luar jaringan operator supaya hasilnya
mencerminkan apa yang terlihat dari internet. Pemindaian UDP butuh hak root.

Contoh:
  sudo python3 scan_amplifiers.py --prefix-file prefix.txt \
      --saya-pemilik-prefix --out hasil.json

prefix.txt: satu prefix CIDR per baris, hanya prefix milik operator.
"""
import argparse
import ipaddress
import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

UDP_PORTS = "19,53,69,111,123,137,161,389,1900,3702,5353,11211"
TCP_PORTS = "21,22,23,80,443,2323,7547,8080,8291,8728,8729"
NSE = "dns-recursion,ntp-monlist,snmp-info,memcached-info,upnp-info"
MIN_PREFIXLEN_V4 = 16  # tolak prefix lebih besar dari /16 agar tidak salah sasaran

LABEL = {
    ("udp", 19): "Chargen", ("udp", 53): "DNS", ("udp", 69): "TFTP",
    ("udp", 111): "Portmapper", ("udp", 123): "NTP", ("udp", 137): "NetBIOS",
    ("udp", 161): "SNMP", ("udp", 389): "CLDAP", ("udp", 1900): "SSDP",
    ("udp", 3702): "WS-Discovery", ("udp", 5353): "mDNS",
    ("udp", 11211): "Memcached", ("tcp", 21): "FTP", ("tcp", 22): "SSH",
    ("tcp", 23): "Telnet", ("tcp", 80): "HTTP", ("tcp", 443): "HTTPS",
    ("tcp", 2323): "Telnet-alt", ("tcp", 7547): "TR-069",
    ("tcp", 8080): "HTTP-alt", ("tcp", 8291): "Winbox",
    ("tcp", 8728): "API RouterOS", ("tcp", 8729): "API-SSL RouterOS",
}


def load_prefixes(path, allow_private):
    prefixes = []
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            net = ipaddress.ip_network(line, strict=False)
            if net.version != 4:
                sys.exit(f"Hanya IPv4 yang didukung saat ini: {line}")
            if net.prefixlen < MIN_PREFIXLEN_V4:
                sys.exit(f"Prefix terlalu besar (< /{MIN_PREFIXLEN_V4}): {line}")
            if not allow_private and not net.is_global:
                sys.exit(f"Bukan alamat publik: {line} (pakai --izinkan-privat untuk uji lab)")
            prefixes.append(str(net))
    if not prefixes:
        sys.exit("Berkas prefix kosong.")
    return prefixes


def run_nmap(prefixes, max_rate, skip_udp):
    scan = ["-sS"] if skip_udp else ["-sS", "-sU"]
    ports = f"T:{TCP_PORTS}" if skip_udp else f"U:{UDP_PORTS},T:{TCP_PORTS}"
    cmd = ["nmap", "-n", "-Pn", *scan, "-p", ports, "--open",
           "--max-rate", str(max_rate), "-oX", "-"]
    if not skip_udp:
        cmd += ["--script", NSE]
    cmd += prefixes
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        sys.exit(f"nmap gagal:\n{proc.stderr.strip()}")
    return proc.stdout


def parse(xml_text):
    findings = []
    root = ET.fromstring(xml_text)
    for host in root.findall("host"):
        addr_el = host.find("address[@addrtype='ipv4']")
        if addr_el is None:
            continue
        addr = addr_el.get("addr")
        for port in host.findall("ports/port"):
            state = port.find("state")
            # "open|filtered" pada UDP tidak membuktikan layanan menjawab.
            if state is None or state.get("state") != "open":
                continue
            proto = port.get("protocol")
            num = int(port.get("portid"))
            scripts = {s.get("id"): (s.get("output") or "").strip()[:300]
                       for s in port.findall("script")}
            findings.append({
                "ip": addr, "proto": proto, "port": num,
                "layanan": LABEL.get((proto, num), "?"),
                "kode": "P4" if proto == "udp" else "P1",
                "bukti_nse": scripts,
            })
    return findings


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prefix-file", required=True,
                    help="berkas berisi prefix milik operator, satu per baris")
    ap.add_argument("--saya-pemilik-prefix", action="store_true",
                    help="wajib: pernyataan bahwa semua prefix adalah milik operator")
    ap.add_argument("--izinkan-privat", action="store_true",
                    help="izinkan alamat non-publik (hanya untuk uji lab)")
    ap.add_argument("--tanpa-udp", action="store_true",
                    help="hanya pindai TCP (tidak butuh skrip NSE)")
    ap.add_argument("--max-rate", type=int, default=300,
                    help="paket per detik maksimum (bawaan 300)")
    ap.add_argument("--out", help="simpan hasil JSON ke berkas ini")
    args = ap.parse_args()

    if not args.saya_pemilik_prefix:
        sys.exit("Ditolak: tambahkan --saya-pemilik-prefix. Memindai jaringan "
                 "pihak lain tanpa izin dilarang.")
    if shutil.which("nmap") is None:
        sys.exit("nmap tidak ditemukan. Pasang nmap terlebih dulu.")

    prefixes = load_prefixes(args.prefix_file, args.izinkan_privat)
    findings = parse(run_nmap(prefixes, args.max_rate, args.tanpa_udp))
    result = {"prefix": prefixes, "jumlah_temuan": len(findings), "temuan": findings}

    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)

    ringkas = {}
    for f in findings:
        key = f"{f['proto']}/{f['port']} {f['layanan']}"
        ringkas[key] = ringkas.get(key, 0) + 1
    print("\nRingkasan:", file=sys.stderr)
    for key, n in sorted(ringkas.items(), key=lambda kv: -kv[1]):
        print(f"  {key}: {n} host", file=sys.stderr)
    if not findings:
        print("  tidak ada port terbuka yang terdeteksi", file=sys.stderr)


if __name__ == "__main__":
    main()
