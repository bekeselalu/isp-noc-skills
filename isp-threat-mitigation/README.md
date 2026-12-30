# isp-threat-mitigation

Skill untuk AI agent NOC milik ISP: cek port yang terbuka ke publik, tutup
celah dengan firewall, triase CVE, periksa tanda router disusupi, dan siapkan
laporan insiden. Alurnya mengikuti paparan BSSN untuk ISP, 30 Desember 2026.

## Cara pakai

1. Salin folder ini ke direktori skill agent Anda.
2. Isi `templates/inventaris.csv`.
3. Contoh permintaan ke agent:
   - "Cek port yang terbuka ke publik di IP kita."
   - "Tutup akses Winbox dan SSH dari internet di router border-2."
   - "Periksa apakah router ini sudah disusupi."
   - "Buat laporan awal insiden untuk BSSN."

Skrip hanya butuh Python 3:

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
