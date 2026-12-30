# Triase CVE dan patch

## Prioritas

Tiga pertanyaan dari paparan BSSN:

1. Sudah dieksploitasi? (katalog KEV CISA, imbauan BSSN, info vendor)
2. Terjangkau dari internet atau jaringan pelanggan?
3. Perangkat inti atau melayani banyak pelanggan?

| Prioritas | Syarat | Tindakan |
| --- | --- | --- |
| 1 Segera | Ketiganya, **atau 1 dan 2** | Patch atau batasi akses sekarang, periksa penyusupan |
| 2 Berikutnya | Dua kriteria lain | Patch lewat perubahan darurat, tingkatkan pemantauan |
| 3 Terjadwal | Kurang dari dua | Pemeliharaan rutin, tinjau berkala |

"Atau 1 dan 2" adalah **pengetatan dari skill ini**, bukan isi paparan BSSN.
Alasannya: router kecil yang terbuka dan sudah dieksploitasi bisa menjadi pintu
masuk ke jaringan inti.

Tidak ada di KEV bukan berarti aman.

## RouterOS

Versi minimum dan sumbernya ada di `data/routeros-minimum.json`. Per 30
Desember 2026: **7.25.1** (stable), **7.24.6** (long-term), **6.49.23** (v6).

| CVE | Layanan | Catatan |
| --- | --- | --- |
| CVE-2026-67279, CVE-2026-86060 | SSH | Rantai "MikroTrick": kendali penuh tanpa login. Dieksploitasi |
| CVE-2026-67277 | Bandwidth test | Bocor memori atau crash |
| CVE-2026-67278 | Sertifikat, kunci host SSH | Perbaikan di 7.24.2 dan 7.23.4 tidak lengkap |
| CVE-2026-84411 | WebFig (www, www-ssl) | Kritis, tanpa login |
| CVE-2026-88464 | SNMP | Crash; hanya v7 |
| CVE-2026-98432 | TCP IPv4 (kernel) | v6 tidak terdampak |

Daftar ini tidak lengkap dan cepat basi. Selalu buka
<https://mikrotik.com/supportsec> saat audit.

Untuk banyak router sekaligus pakai `sapuan-jaringan.md`. Audit satu router
offline: `python3 scripts/audit_export_mikrotik.py --export router.rsc`

## Produk lain yang disebut dalam paparan BSSN

Cocokkan dengan inventaris, lalu cek halaman vendor:

- edge: Cisco SD-WAN Manager;
- firewall/VPN: Cisco ASA/FTD, Citrix NetScaler, Palo Alto PAN-OS, SonicWall
  SSL VPN, FortiManager/FortiAnalyzer, F5 BIG-IP APM;
- server: Apache, PHP, OpenSSH di Alpine, NGINX dengan HTTP/2, kernel Linux,
  ASP.NET di IIS, Veeam Service Provider Console;
- pengelolaan: VMware vCenter, SolarWinds ARM, pengendali pendingin Danfoss
  dan Copeland;
- CPE: D-Link R32, ASUS Router, Acer Connect M6E 5G, H3C Magic NX15.

OLT tidak disebut, tetapi tetap harus dicek ke vendornya.

## Urutan patch

Eksekusi oleh agent: `patching-agent.md`. Tidak bisa dipatch: `tanpa-patch.md`.

1. Salin bukti dan backup ke luar perangkat.
2. Batasi akses manajemen.
3. Pastikan ruang disk, arsitektur paket, dan jalur kembali ke versi lama.
4. Upgrade satu perangkat paling tidak kritis, amati, lalu lanjutkan.
5. Periksa penyusupan **setelah** patch juga. Patch tidak mengusir penyusup.

Hindari upgrade router inti saat libur tanpa orang yang bisa ke lokasi.
Batasi aksesnya dulu.

## Pantauan rutin

KEV dan MikroTik bisa dicek otomatis: `pemantauan-rutin.md`.

Minimal mingguan: imbauan BSSN (`idsirtii.bssn.go.id/publications/advisories`),
KEV CISA, MikroTik, dan vendor OLT. Catat hasil pencocokan, termasuk "tidak
terdampak".
