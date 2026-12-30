# Patching oleh agent NOC

Agent mempercepat pemeriksaan, urutan, eksekusi, dan verifikasi. Operator tetap
memutuskan perangkat mana yang boleh diubah dan kapan. Satu persetujuan boleh
mencakup banyak perangkat, asalkan tertulis per baris di rencana.

**Skrip ini baru diuji dengan router simulasi.** Pakai di lab, lalu di satu
perangkat tidak kritis, sebelum dipakai untuk banyak perangkat.

## 1. Rencana

```
python3 scripts/patch_mikrotik.py rencana --inventaris inventaris.csv \
    --user patch --bukti bukti --mgmt 10.0.0.0/24 --billing 10.0.5.10 --out rencana
```

| Jalur | Arti | Tindakan |
| --- | --- | --- |
| PATCH | Siap diperbarui | Minta persetujuan |
| KOMPENSASI | Tidak bisa dipatch | `tanpa-patch.md` |
| INSIDEN | Ada indikasi penyusupan | `deteksi-kompromi.md`; jangan dipatch dulu |
| PULIHKAN | Tidak bisa diakses | `tanpa-patch.md` bagian perangkat tidak jalan |
| PERIKSA | Data kurang, channel tidak cocok, atau bukan MikroTik | Lengkapi dulu |
| SUDAH | Memenuhi versi minimum | Tidak ada |

## 2. Persetujuan

Operator mengisi `setuju=ya` dan `disetujui_oleh` pada `rencana.csv`. **Agent
tidak boleh mengisi kedua kolom itu sendiri**, kecuali menyalin persetujuan
eksplisit operator di chat yang menyebut nama perangkatnya.

Sampaikan sebelum meminta persetujuan: router akan reboot, jumlah pelanggan yang
terputus, perkiraan lama, dan siapa yang siap ke lokasi.

## 3. Eksekusi

Batasi akses manajemen dulu. Aktifkan akun `patch` hanya selama jendela
pemeliharaan, lalu nonaktifkan lagi.

```
python3 scripts/patch_mikrotik.py jalankan --rencana rencana/rencana.csv \
    --user patch --bukti bukti --jendela 01:00-04:00
```

Per perangkat, skrip memeriksa ulang bukti dan versi, mencatat jumlah PPPoE,
BGP, dan antarmuka aktif, menyimpan backup di router, memasang pembaruan,
menunggu router kembali, lalu membandingkan layanan. Skrip **berhenti pada
kegagalan pertama** supaya masalah yang sama tidak menyebar.

Perangkat yang tidak melayani banyak pelanggan dikerjakan lebih dulu. Untuk
router inti, jalankan di malam terpisah setelah perangkat uji stabil minimal
satu hari. Jangan memperbarui dua router yang saling menjadi cadangan pada
malam yang sama.

## 4. Sesudahnya

- Ulangi `kumpulkan_bukti.py`, `cek_port_publik.py`, dan `rekap_jaringan.py`.
- Hapus `MIT-prapatch.backup` dari router setelah disalin ke tempat aman; isinya
  sensitif.
- Firmware RouterBOARD diperbarui terpisah (`/system routerboard upgrade`) dan
  butuh reboot lagi.
- Pindah dari v6 ke v7 adalah migrasi, bukan patch. Rencanakan tersendiri.

## Perangkat lain

Server Linux: snapshot, `apt-get -s upgrade` atau `dnf check-update --security`,
persetujuan, pasang, restart layanan yang terkait, uji, lalu catat. OLT, switch,
dan firewall mengikuti prosedur vendor dengan gerbang yang sama: bukti,
persetujuan, satu perangkat dulu, verifikasi, berhenti bila gagal.
