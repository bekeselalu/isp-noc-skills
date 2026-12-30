#!/usr/bin/env python3
"""Rencanakan dan jalankan pembaruan RouterOS, satu perangkat per langkah.

1. Buat rencana (tidak mengubah konfigurasi):
   python3 patch_mikrotik.py rencana --inventaris inventaris.csv --user patch \\
       --bukti bukti --mgmt 10.0.0.0/24 --billing 10.0.5.10 --out rencana

2. OPERATOR mengisi kolom setuju=ya dan disetujui_oleh di rencana/rencana.csv.

3. Jalankan di jendela pemeliharaan:
   python3 patch_mikrotik.py jalankan --rencana rencana/rencana.csv --user patch \\
       --bukti bukti --jendela 01:00-04:00

Jalur: PATCH, KOMPENSASI (tidak bisa dipatch), INSIDEN (ada indikasi disusupi),
PULIHKAN (tidak bisa diakses), PERIKSA, SUDAH. Hanya PATCH yang dieksekusi.
Berhenti pada kegagalan pertama. Kode keluar: 0 baik, 1 berhenti, 2 salah pakai.
"""
import argparse
import csv
import ipaddress
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_export_mikrotik as audit  # noqa: E402
from kumpulkan_bukti import baca_inventaris, gagal, ssh  # noqa: E402

KOLOM = ["urutan", "nama", "ip_manajemen", "port_ssh", "versi", "versi_target", "jalur",
         "alasan", "setuju", "disetujui_oleh"]
VERSI = r"\d+(?:\.\d+)+"
HITUNG = {
    "pppoe": "/ppp active print count-only",
    "antarmuka": "/interface print count-only where running",
}
BGP = {"6": "/routing bgp peer print count-only where state=established",
       "7": "/routing bgp session print count-only where established"}


def nilai(teks, kunci):
    m = re.search(rf"^\s*{kunci}:\s*(\S+)", teks or "", re.M)
    return m.group(1) if m else ""


def memenuhi(versi):
    if not re.fullmatch(VERSI, versi or ""):
        return False
    data = json.loads(audit.DATA.read_text(encoding="utf-8"))
    v = audit.angka(versi)
    m = data["minimum_per_cabang"].get(".".join(versi.split(".")[:2]))
    return v >= audit.angka(m) if m else v[:2] > audit.angka(data["cabang_lebih_baru_dari"])


def bukti_perangkat(akar, nama):
    """Kembalikan (alasan bukti kurang, daftar temuan KRITIS)."""
    f = Path(akar) / nama
    berkas = {"export": "export.rsc", "log": "log.txt", "user": "user.txt", "perangkat": "perangkat.txt"}
    kurang = [b for b in berkas.values() if not (f / b).is_file()]
    if kurang:
        return "bukti kurang: " + ", ".join(kurang), []
    temuan = audit.periksa(**{k: audit.baca(f / b) for k, b in berkas.items()})
    return "", [t["temuan"] for t in temuan if t["tingkat"] == "KRITIS"]


def tentukan(r, user, akar):
    """Kembalikan (versi, target, jalur, alasan)."""
    if r.get("vendor", "").lower() != "mikrotik":
        if r.get("bisa_patch", "").lower() == "tidak":
            return r.get("versi", ""), "", "KOMPENSASI", r.get("alasan_tidak_patch") or "alasan belum diisi"
        return r.get("versi", ""), "", "PERIKSA", "bukan MikroTik; ikuti prosedur vendor"
    kurang, kritis = bukti_perangkat(akar, r["nama"])
    if kritis:
        return "", "", "INSIDEN", "ada indikasi penyusupan; jangan dipatch dulu"
    ip, port = r["ip_manajemen"], int(r.get("port_ssh") or 22)
    teks, err = ssh(ip, port, user, "/system resource print", 60)
    if teks is None:
        return "", "", "PULIHKAN", f"tidak bisa diakses: {err}"
    versi = nilai(teks, "version")
    if memenuhi(versi):
        return versi, "", "SUDAH", "sudah memenuhi versi minimum"
    if r.get("bisa_patch", "").lower() == "tidak":
        return versi, "", "KOMPENSASI", r.get("alasan_tidak_patch") or "alasan belum diisi"
    if kurang:
        return versi, "", "PERIKSA", kurang
    cek, err = ssh(ip, port, user, "/system package update check-for-updates once", 90)
    target = nilai(cek, "latest-version")
    if not target:
        return versi, "", "PERIKSA", f"versi terbaru tidak terbaca: {err or nilai(cek, 'status') or 'cek akses internet dan DNS router'}"
    if not memenuhi(target):
        return versi, target, "PERIKSA", f"channel {nilai(cek, 'channel') or '?'} hanya menyediakan {target}; belum cukup"
    ruang = f"ruang {nilai(teks, 'free-hdd-space') or '?'} dari {nilai(teks, 'total-hdd-space') or '?'}"
    return versi, target, "PATCH", f"{nilai(teks, 'architecture-name') or '?'}, {ruang}"


def rsc_kompensasi(nama, mgmt, billing):
    o = [f"# USULAN parameter pengganti patch untuk {nama}. Belum diterapkan.",
         "# Baca references/tanpa-patch.md dan firewall-mikrotik.md. Pasang penjaga rollback dulu.",
         "/ip firewall address-list"]
    o += [f"add list=MIT-MGMT address={x} comment=MIT-K" for x in mgmt + billing]
    o += ["/ip service", "disable telnet,ftp,www,www-ssl",
          f"set ssh address={','.join(mgmt)}", f"set winbox address={','.join(mgmt)}",
          f"set api,api-ssl address={','.join(billing)}" if billing else "disable api,api-ssl",
          "/tool bandwidth-server set enabled=no", "/ip firewall filter",
          "# Mode hitung. Pindahkan ke atas accept yang longgar, amati, baru ubah ke drop.",
          "add chain=input protocol=tcp dst-port=21,22,23,80,443,2000,8291,8728,8729 "
          "src-address-list=!MIT-MGMT action=passthrough comment=\"MIT-A1 pengganti patch\"",
          "add chain=input protocol=udp dst-port=161 src-address-list=!MIT-MGMT "
          "action=passthrough comment=\"MIT-A2 pengganti patch\"",
          "# Bila router punya IPv6, buat aturan setara di /ipv6 firewall filter."]
    return "\n".join(o) + "\n"


def rencana(a):
    def jaringan(teks):
        try:
            return [str(ipaddress.IPv4Network(x.strip())) for x in teks.split(",") if x.strip()]
        except ValueError as err:
            gagal(f"Alamat tidak valid: {err}")

    mgmt, billing = jaringan(a.mgmt), jaringan(a.billing or "")
    if not mgmt or "0.0.0.0/0" in mgmt + billing:
        gagal("--mgmt wajib dan tidak boleh 0.0.0.0/0.")
    baris = baca_inventaris(a.inventaris)
    # Yang tidak melayani banyak pelanggan dikerjakan lebih dulu sebagai uji awal.
    baris.sort(key=lambda r: (r.get("inti_atau_banyak_pelanggan", "").lower() != "tidak", r["nama"]))
    os.umask(0o077)
    out = Path(a.out)
    try:
        out.mkdir(parents=True)
    except FileExistsError:
        gagal(f"Folder {out} sudah ada.")
    hasil = []
    for i, r in enumerate(baris, 1):
        versi, target, jalur, alasan = tentukan(r, a.user, a.bukti)
        hasil.append(dict(zip(KOLOM, (i, r["nama"], r.get("ip_manajemen", ""), r.get("port_ssh") or 22,
                                      versi, target, jalur, alasan, "", ""))))
        if jalur == "KOMPENSASI" and r.get("vendor", "").lower() == "mikrotik":
            (out / f"kompensasi-{r['nama']}.rsc").write_text(
                rsc_kompensasi(r["nama"], mgmt, billing), encoding="utf-8")
        print(f"{jalur:<11} {r['nama']}  {versi or '?'} -> {target or '-'}  {alasan}")
    with open(out / "rencana.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, KOLOM)
        w.writeheader()
        w.writerows(hasil)
    print(f"Rencana: {out / 'rencana.csv'}. Operator mengisi setuju dan disetujui_oleh.")
    return 0


def hitung(ip, port, user, versi):
    h = {}
    for k, p in {**HITUNG, "bgp": BGP[versi[0]]}.items():
        teks, _ = ssh(ip, port, user, p, 60)
        teks = (teks or "").strip()
        h[k] = int(teks) if teks.isdigit() else None
    return h


def di_jendela(jendela):
    m = re.fullmatch(r"([01]\d|2[0-3]):([0-5]\d)-([01]\d|2[0-3]):([0-5]\d)", jendela)
    if not m:
        gagal("--jendela harus berformat JJ:MM-JJ:MM.")
    b = [int(x) for x in m.groups()]
    awal, akhir, kini = b[0] * 60 + b[1], b[2] * 60 + b[3], datetime.now().hour * 60 + datetime.now().minute
    return awal <= kini < akhir if awal <= akhir else kini >= awal or kini < akhir


def patch(r, a):
    """Kembalikan (berhasil, keterangan)."""
    ip, port = r["ip_manajemen"], int(r["port_ssh"])
    kurang, kritis = bukti_perangkat(a.bukti, r["nama"])
    if kurang or kritis:
        return False, kurang or "ada indikasi penyusupan; tidak dipatch"
    teks, err = ssh(ip, port, a.user, "/system resource print", 60)
    if teks is None or nilai(teks, "version") != r["versi"]:
        return False, f"kondisi berubah sejak rencana dibuat: {err or nilai(teks, 'version')}"
    cek, err = ssh(ip, port, a.user, "/system package update check-for-updates once", 90)
    if nilai(cek, "latest-version") != r["versi_target"]:
        return False, f"versi target berubah: {err or nilai(cek, 'latest-version')}; buat rencana baru"
    awal = hitung(ip, port, a.user, r["versi"])
    if any(v is None for v in awal.values()):
        return False, f"kondisi awal tidak terbaca: {awal}"
    _, err = ssh(ip, port, a.user, "/system backup save name=MIT-prapatch dont-encrypt=yes", 60)
    if err:
        return False, f"backup gagal: {err}"
    if not di_jendela(a.jendela):
        return False, "jendela pemeliharaan sudah berakhir; perangkat ini belum diubah"
    print(f"  kondisi awal {awal}; memasang {r['versi_target']}, router akan reboot", flush=True)
    jawab, _ = ssh(ip, port, a.user, "/system package update install", 300)

    batas, versi = time.monotonic() + a.tunggu, ""
    while time.monotonic() < batas:
        time.sleep(a.jeda)
        teks, _ = ssh(ip, port, a.user, "/system resource print", 30)
        versi = nilai(teks, "version")
        if versi == r["versi_target"]:
            break
    if not versi:
        return False, "TIDAK KEMBALI setelah reboot. Jangan diulang; ikuti jalur PULIHKAN di tanpa-patch.md"
    if versi != r["versi_target"]:
        return False, f"versi masih {versi}: {nilai(jawab, 'status') or 'lihat log router'}; pakai jalur KOMPENSASI"
    batas = time.monotonic() + a.tunggu
    while True:
        akhir = hitung(ip, port, a.user, versi)
        turun = [k for k, v in awal.items()
                 if akhir[k] is None or akhir[k] < (v * 0.9 if k == "pppoe" else v)]
        if not turun:
            return True, f"{versi}, layanan pulih {akhir}"
        if time.monotonic() >= batas:
            return False, f"versi sudah {versi} tetapi layanan belum pulih ({', '.join(turun)}): {awal} -> {akhir}"
        time.sleep(a.jeda)


def jalankan(a):
    if not di_jendela(a.jendela):
        gagal("Di luar jendela pemeliharaan. Tidak ada yang dijalankan.")
    try:
        with open(a.rencana, encoding="utf-8-sig", newline="") as fh:
            semua = list(csv.DictReader(fh))
        baris = sorted((r for r in semua if r["setuju"].strip().lower() == "ya"), key=lambda r: int(r["urutan"]))
        for r in baris:
            ipaddress.ip_address(r["ip_manajemen"])
            int(r["port_ssh"])
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", r["nama"]):
                raise ValueError(r["nama"])
            if r["jalur"] != "PATCH" or not r["disetujui_oleh"].strip() \
                    or not re.fullmatch(VERSI, r["versi"]) or r["versi"][0] not in BGP \
                    or not memenuhi(r["versi_target"]):
                gagal(f"{r['nama']}: hanya jalur PATCH dengan disetujui_oleh terisi yang bisa dijalankan.")
    except (OSError, KeyError, ValueError, AttributeError) as err:
        gagal(f"Rencana tidak valid: {err!r}")
    if not baris:
        gagal("Belum ada baris yang disetujui.")
    catatan = Path(a.rencana).with_name("hasil-patch.csv")
    baru = not catatan.exists()
    with open(catatan, "a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        if baru:
            w.writerow(["waktu", "nama", "dari", "ke", "disetujui_oleh", "hasil", "keterangan"])
        for n, r in enumerate(baris):
            if not di_jendela(a.jendela):
                print("Jendela pemeliharaan berakhir. Sisanya tidak dijalankan.")
                return 1
            print(f"[{n + 1}/{len(baris)}] {r['nama']}", flush=True)
            ok, ket = patch(r, a)
            w.writerow([f"{datetime.now():%Y-%m-%d %H:%M:%S}", r["nama"], r["versi"], r["versi_target"],
                        r["disetujui_oleh"], "BERHASIL" if ok else "BERHENTI", ket])
            fh.flush()
            print(f"  {'BERHASIL' if ok else 'BERHENTI'}: {ket}", flush=True)
            if not ok:
                print(f"{len(baris) - n - 1} perangkat berikutnya tidak dijalankan. Hubungi operator.")
                return 1
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    p = sub.add_parser("rencana")
    p.add_argument("--inventaris", required=True)
    p.add_argument("--mgmt", required=True, help="blok manajemen IPv4, dipisah koma")
    p.add_argument("--billing", help="IP billing/NMS yang memakai API")
    p.add_argument("--out", default="rencana")
    p.set_defaults(fungsi=rencana)
    j = sub.add_parser("jalankan")
    j.add_argument("--rencana", required=True)
    j.add_argument("--jendela", required=True, help="JJ:MM-JJ:MM waktu lokal")
    j.add_argument("--tunggu", type=int, default=900, help="detik menunggu router dan layanan")
    j.add_argument("--jeda", type=int, default=15)
    j.set_defaults(fungsi=jalankan)
    for x in (p, j):
        x.add_argument("--user", required=True)
        x.add_argument("--bukti", required=True, help="folder dari kumpulkan_bukti.py")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.+-]*", a.user):
        gagal("Nama user tidak valid.")
    sys.exit(a.fungsi(a))


if __name__ == "__main__":
    main()
