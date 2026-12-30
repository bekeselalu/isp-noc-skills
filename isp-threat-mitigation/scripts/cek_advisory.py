#!/usr/bin/env python3
"""Cek kerentanan baru di KEV CISA dan halaman keamanan MikroTik.

  python3 cek_advisory.py --status status-advisory.json [--inventaris inventaris.csv]

Hanya melaporkan yang belum pernah dilihat, lalu mencatatnya di berkas status.
Pertama kali dijalankan, semua yang ada dicatat dan hanya KEV 30 hari terakhir
yang ditampilkan. Ini penyaring nama produk: hasilnya tetap harus dicocokkan
dengan versi perangkat. Tidak memperbarui data/routeros-minimum.json.
Kode keluar: 0 tidak ada yang baru, 1 ada yang baru, 2 sumber gagal dibaca.
"""
import argparse
import csv
import json
import re
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

KEV = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
MIKROTIK = "https://mikrotik.com/supportsec"
# Produk dalam paparan BSSN 30 Desember 2026 dan perangkat yang lazim di ISP.
BAWAAN = ["mikrotik", "zte", "fiberhome", "huawei", "c-data", "bdcom", "v-sol", "cisco", "juniper",
          "citrix", "netscaler", "palo alto", "sonicwall", "fortinet", "f5", "veeam", "vmware",
          "solarwinds", "apache", "php", "openssh", "nginx", "linux", "ubiquiti", "tp-link",
          "d-link", "asus", "tenda", "totolink", "ruijie", "h3c"]


def ambil(sumber):
    if not sumber.startswith("https://"):
        return Path(sumber).read_text(encoding="utf-8")
    req = urllib.request.Request(sumber, headers={"User-Agent": "isp-noc-skills"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(50_000_000).decode("utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--status", required=True, help="berkas catatan yang sudah dilihat")
    ap.add_argument("--inventaris", help="tambahkan vendor dari inventaris ke penyaring")
    ap.add_argument("--kev", default=KEV, help="URL atau berkas lokal")
    ap.add_argument("--mikrotik", default=MIKROTIK, help="URL atau berkas lokal")
    a = ap.parse_args()

    kata = set(BAWAAN)
    status = Path(a.status)
    try:
        if a.inventaris:
            with open(a.inventaris, encoding="utf-8-sig", newline="") as fh:
                kata |= {v for r in csv.DictReader(fh)
                         if len(v := (r.get("vendor") or "").strip().lower()) > 2}
        lama = json.loads(status.read_text(encoding="utf-8")) if status.exists() else None
        kev = json.loads(ambil(a.kev))["vulnerabilities"]
        mt = set(re.findall(r"CVE-\d{4}-\d{4,}", ambil(a.mikrotik)))
        if not kev or not mt:
            raise ValueError("isi sumber kosong atau formatnya berubah")
        pola = re.compile(r"(?<![a-z0-9])(" + "|".join(map(re.escape, sorted(kata))) + r")(?![a-z0-9])")
        cocok = [v for v in kev if pola.search(f"{v['vendorProject']} {v['product']}".lower())]
        batas = (date.today() - timedelta(days=30)).isoformat()
        if lama is None:
            baru_kev, baru_mt = [v for v in cocok if v["dateAdded"] >= batas], []
            print(f"Pencatatan awal: {len(cocok)} KEV relevan dan {len(mt)} CVE MikroTik.")
        else:
            baru_kev = [v for v in cocok if v["cveID"] not in lama["kev"]]
            baru_mt = sorted(mt - set(lama["mikrotik"]))
        baris = [f"[KEV] {v['cveID']} {v['vendorProject']} {v['product']}: {v['vulnerabilityName']} "
                 f"(ditambahkan {v['dateAdded']}"
                 + (", terkait ransomware" if v.get("knownRansomwareCampaignUse") == "Known" else "") + ")"
                 for v in sorted(baru_kev, key=lambda v: v["dateAdded"], reverse=True)]
    except (OSError, ValueError, KeyError, TypeError) as err:
        print(f"GAGAL membaca sumber: {err!r}. Jangan anggap tidak ada kerentanan baru.")
        sys.exit(2)
    baris += [f"[MIKROTIK] {c} baru di {MIKROTIK}; perbarui data/routeros-minimum.json" for c in baru_mt]
    print("\n".join(baris) or "Tidak ada kerentanan baru yang relevan.")
    sementara = status.with_suffix(".tmp")
    sementara.write_text(json.dumps({"diperbarui": date.today().isoformat(),
                                     "kev": sorted({v["cveID"] for v in cocok} | set((lama or {}).get("kev", []))),
                                     "mikrotik": sorted(mt | set((lama or {}).get("mikrotik", [])))}) + "\n",
                         encoding="utf-8")
    sementara.replace(status)
    sys.exit(1 if baris else 0)


if __name__ == "__main__":
    main()
