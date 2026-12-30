# isp-threat-mitigation

Skill untuk AI agent NOC milik ISP: sapu seluruh perangkat untuk menemukan mana
yang terdampak, cek port yang terbuka ke publik, tutup
celah dengan firewall, triase CVE, periksa tanda router disusupi, dan siapkan
laporan insiden. Alurnya mengikuti paparan BSSN untuk ISP, 30 Desember 2026.

## Cara pakai

1. Salin folder ini ke direktori skill agent Anda.
2. Isi `templates/inventaris.csv` dengan semua perangkat.
3. Contoh permintaan ke agent:
   - "Sapu seluruh jaringan, perangkat mana saja yang terdampak?"
   - "Cek port yang terbuka ke publik di IP kita."
   - "Tutup akses Winbox dan SSH dari internet di router border-2."
   - "Periksa apakah router ini sudah disusupi."
   - "Buat laporan awal insiden untuk BSSN."

## Mencari perangkat yang terdampak

```
python3 scripts/kumpulkan_bukti.py --inventaris inventaris.csv --user audit \
    --saya-pemilik-perangkat --out bukti
python3 scripts/cek_port_publik.py --target-file target.txt \
    --saya-pemilik-target --out hasil-port.json
python3 scripts/rekap_jaringan.py --inventaris inventaris.csv --bukti bukti \
    --port hasil-port.json --user-sah eka,audit,billing --out rekap.md
```

Hasilnya satu tabel: perangkat, status, prioritas, bukti, dan PIC. Panduan
lengkap ada di `references/sapuan-jaringan.md`. Pengumpulan otomatis baru
mendukung MikroTik. OLT dinilai dari salinan CLI (`references/olt.md`). Perangkat
lain tampil sebagai `BELUM DIPERIKSA`.

## Sapuan harian

`scripts/sapuan_harian.sh` mengulang sapuan lewat cron dan melapor hanya bila ada
user baru, konfigurasi berubah, port baru, atau CVE baru. Panduan:
`references/pemantauan-rutin.md`.

## Patching

Agent bisa membuat rencana, mengeksekusi baris yang disetujui operator, dan
memverifikasi layanan sesudahnya. Panduan: `references/patching-agent.md`.
Perangkat yang tidak bisa dipatch atau mati setelah pembaruan ditangani lewat
`references/tanpa-patch.md`.

## Skrip satuan

Hanya butuh Python 3:

```
python3 scripts/cek_port_publik.py --target-file target.txt --saya-pemilik-target
python3 scripts/audit_export_mikrotik.py --export router.rsc --log log.txt --user user.txt
```

## Peringatan

- Hanya untuk perangkat dan IP milik sendiri.
- Perintah router belum diuji di setiap versi. Uji di lab lebih dulu; aturan
  firewall yang keliru bisa mengunci akses.
- Versi minimum di `data/` cepat basi. Cek ulang ke situs vendor.
- Karya komunitas, bukan dokumen resmi BSSN, Komdigi, atau asosiasi mana pun.
