"""Uji skrip dengan router simulasi. Tidak menyentuh jaringan."""
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
S = AKAR / "isp-threat-mitigation" / "scripts"
SSH = r'''#!/bin/bash
ip="${@: -2:1}"; c="${@: -1}"; echo "$ip $c" >> "$SIM/log"
[ -e "$SIM/$ip.mati" ] && exit 255
v=$(cat "$SIM/$ip" 2>/dev/null) || { echo "No route to host" >&2; exit 255; }
case "$c" in
"/system resource print") printf " version: $v (stable)\n architecture-name: arm64\n";;
"/export"*) printf "# x by RouterOS $v\n/ip firewall filter\nadd action=drop chain=input\n/ip service\nset telnet,ftp,www,api,api-ssl disabled=yes\nset ssh address=10.0.0.0/8\nset winbox address=10.0.0.0/8\n/tool bandwidth-server\nset enabled=no\n";;
"/log print"*) cat "$SIM/$ip.log" 2>/dev/null || echo mulai;;
"/user print"*) cat "$SIM/$ip.user" 2>/dev/null || echo 'name="eka"';;
"/system device-mode print") echo "flagged: no";;
*check-for-updates*) printf " channel: stable\n latest-version: 7.25.2\n";;
*count-only*) echo 5;;
*"backup save"*) echo saved;;
*install) if [ -e "$SIM/$ip.rusak" ]; then touch "$SIM/$ip.mati"; else echo 7.25.2 > "$SIM/$ip"; fi; exit 255;;
esac
'''
KOLOM = ["nama", "peran", "vendor", "model", "ip_manajemen", "ip_publik", "inti_atau_banyak_pelanggan", "bisa_patch"]


class Dasar(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.d = Path(self._t.name)
        (self.d / "bin").mkdir()
        (self.d / "bin" / "ssh").write_text(SSH)
        (self.d / "bin" / "ssh").chmod(0o755)
        self.env = {**os.environ, "SIM": str(self.d), "PYTHONDONTWRITEBYTECODE": "1",
                    "PATH": f"{self.d / 'bin'}:{os.environ['PATH']}"}

    def jalan(self, skrip, *arg, kode=None, env=None):
        p = subprocess.run([sys.executable, str(skrip if isinstance(skrip, Path) else S / skrip), *map(str, arg)],
                           cwd=self.d, env=env or self.env, capture_output=True, text=True)
        if kode is not None:
            self.assertEqual(p.returncode, kode, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def inventaris(self, *baris):
        with open(self.d / "inv.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerows([KOLOM, *baris])

    def router(self, ip, versi):
        (self.d / ip).write_text(versi)

    def kumpul(self, out="bukti", kode=0):
        return self.jalan("kumpulkan_bukti.py", "--inventaris", "inv.csv", "--user", "audit",
                          "--saya-pemilik-perangkat", "--out", out, kode=kode)


class UjiAudit(Dasar):
    def test_batas_versi(self):
        for versi, aman in {"6.49.22": False, "6.49.23": True, "7.23.8": False, "7.24.5": False,
                            "7.24.6": True, "7.25": False, "7.25.1": True, "7.26": True}.items():
            (self.d / "e.rsc").write_text(f"# x by RouterOS {versi}\n")
            hasil = self.jalan("audit_export_mikrotik.py", "--export", "e.rsc")
            self.assertEqual("di bawah versi minimum" not in hasil, aman, versi)

    def test_indikator(self):
        (self.d / "l").write_text("login failure for user -2 from 1.2.3.4 via ssh\n")
        self.assertIn("KRITIS", self.jalan("audit_export_mikrotik.py", "--log", "l", kode=1))

    def test_olt(self):
        (self.d / "c").write_text("snmp-server community public view allview rw\n")
        hasil = self.jalan("audit_olt.py", "--vendor", "ZTE", "--config", "c", kode=1)
        self.assertIn("community bawaan", hasil)
        self.assertIn("access-class", hasil)

    def test_port_wajib_kepemilikan(self):
        (self.d / "t").write_text("127.0.0.1\n")
        self.jalan("cek_port_publik.py", "--target-file", "t", kode=2)


class UjiSapuan(Dasar):
    def test_rekap_dan_laporan_tidak_bocor(self):
        self.router("10.0.0.1", "7.19.5")
        self.router("10.0.0.2", "7.25.2")
        (self.d / "10.0.0.1.user").write_text('name="ops"')
        self.inventaris(["inti-a", "border", "mikrotik", "", "10.0.0.1", "203.0.113.1", "ya", ""],
                        ["bersih-b", "akses", "mikrotik", "", "10.0.0.2", "", "tidak", ""],
                        ["hilang-c", "akses", "mikrotik", "", "10.0.0.3", "", "tidak", ""])
        self.kumpul(kode=1)
        self.assertNotRegex((self.d / "log").read_text(), r"install|backup|set |add |remove")
        self.jalan("rekap_jaringan.py", "--inventaris", "inv.csv", "--bukti", "bukti", "--json", "r.json", kode=1)
        status = {p["nama"]: p["status"] for p in json.loads((self.d / "r.json").read_text())["perangkat"]}
        self.assertEqual(status, {"inti-a": "INDIKASI DISUSUPI", "bersih-b": "TANPA TEMUAN",
                                  "hilang-c": "BELUM DIPERIKSA"})
        self.jalan(AKAR / "isp-bssn-report/scripts/buat_laporan_bssn.py", "--rekap", "r.json", "--jenis", "insiden",
                   "--penyelenggara", "PT Rahasia", "--asn", "64500", "--kontak", "x", "--out", "lap", kode=0)
        self.assertNotRegex((self.d / "lap/laporan.md").read_text(), r"inti-a|203\.0\.113")
        self.assertNotRegex((self.d / "lap/usulan-advisory.md").read_text(), r"inti-a|203\.0\.113|Rahasia|64500")

    def test_harian_hanya_melapor_perubahan(self):
        self.router("10.0.0.1", "7.25.2")
        self.inventaris(["r1", "akses", "mikrotik", "", "10.0.0.1", "", "tidak", ""])
        for lama, baru in (("s1", None), ("s2", "s1"), ("s3", "s2")):
            (self.d / lama).mkdir()
            if lama == "s3":
                (self.d / "10.0.0.1.user").write_text('name="eka"\nname="tamu"')
            self.kumpul(f"{lama}/bukti")
            self.jalan("rekap_jaringan.py", "--inventaris", "inv.csv", "--bukti", f"{lama}/bukti",
                       "--json", f"{lama}/rekap.json")
            if baru:
                hasil = self.jalan("bandingkan_sapuan.py", "--lama", baru, "--baru", lama,
                                   kode=1 if lama == "s3" else 0)
        self.assertIn("USER BARU 'tamu'", hasil)


class UjiAdvisory(Dasar):
    def test_hanya_yang_baru(self):
        def kev(*cve):
            (self.d / "k").write_text(json.dumps({"vulnerabilities": [
                {"cveID": c, "vendorProject": v, "product": "X", "vulnerabilityName": "n", "dateAdded": "2020-01-01"}
                for c, v in cve]}))
        arg = ("--status", "st.json", "--kev", "k", "--mikrotik", "m")
        (self.d / "m").write_text("CVE-2026-0001")
        kev(("CVE-2026-1000", "MikroTik"))
        self.jalan("cek_advisory.py", *arg, kode=0)
        kev(("CVE-2026-1000", "MikroTik"), ("CVE-2026-1001", "Fortinet"), ("CVE-2026-1002", "Lain"))
        hasil = self.jalan("cek_advisory.py", *arg, kode=1)
        self.assertEqual(re.findall(r"CVE-2026-\d+", hasil), ["CVE-2026-1001"])
        self.jalan("cek_advisory.py", *arg, kode=0)
        (self.d / "k").write_text("rusak")
        self.assertIn("GAGAL", self.jalan("cek_advisory.py", *arg, kode=2))


class UjiPatch(Dasar):
    def siapkan(self, setuju):
        for i in (1, 2):
            self.router(f"10.0.0.{i}", "7.19.5")
        self.inventaris(["a", "akses", "mikrotik", "", "10.0.0.1", "", "tidak", ""],
                        ["b", "akses", "mikrotik", "", "10.0.0.2", "", "tidak", ""],
                        ["c", "olt", "zte", "", "", "", "ya", "tidak"])
        self.kumpul()
        self.jalan("patch_mikrotik.py", "rencana", "--inventaris", "inv.csv", "--user", "p", "--bukti", "bukti",
                   "--mgmt", "10.0.0.0/24", kode=0)
        self.assertNotRegex((self.d / "log").read_text(), "install|backup")
        with open(self.d / "rencana/rencana.csv") as fh:
            baris = list(csv.DictReader(fh))
        for r in baris:
            if r["nama"] in setuju:
                r["setuju"], r["disetujui_oleh"] = "ya", "Penguji"
        with open(self.d / "rencana/rencana.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, baris[0])
            w.writeheader()
            w.writerows(baris)

    def patch(self, kode):
        return self.jalan("patch_mikrotik.py", "jalankan", "--rencana", "rencana/rencana.csv", "--user", "p",
                          "--bukti", "bukti", "--jendela", "00:00-23:59", "--tunggu", "2", "--jeda", "1", kode=kode)

    def test_tanpa_persetujuan(self):
        self.siapkan([])
        self.patch(2)
        self.assertNotIn("install", (self.d / "log").read_text())

    def test_hanya_yang_disetujui(self):
        self.siapkan(["a"])
        self.patch(0)
        self.assertEqual((self.d / "10.0.0.2").read_text().strip(), "7.19.5")

    def test_berhenti_saat_gagal(self):
        self.siapkan(["a", "b"])
        (self.d / "10.0.0.1.rusak").touch()
        self.assertIn("TIDAK KEMBALI", self.patch(1))
        self.assertNotIn("10.0.0.2 /system package update install", (self.d / "log").read_text())

    def test_jalur_kompensasi_ditolak(self):
        self.siapkan(["c"])
        self.patch(2)


if __name__ == "__main__":
    unittest.main()
