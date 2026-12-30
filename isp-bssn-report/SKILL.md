---
name: isp-bssn-report
description: Susun draf email laporan kerentanan atau insiden siber dari ISP ke BSSN (dit.ksstikmt@bssn.go.id), lengkap dengan cara mengatasinya dan usulan advisory tanpa identitas ISP. Gunakan saat operator ISP meminta lapor ke BSSN, membuat email laporan keamanan, menindaklanjuti notifikasi BSSN, menyusun laporan awal atau akhir insiden, atau menulis usulan advisory keamanan.
---

# ISP BSSN Report

Mengubah hasil pemeriksaan jaringan menjadi draf email untuk BSSN. Agent
menyusun, **operator yang meninjau dan mengirim**.

## Tujuan email

| Jenis | Kepada | Tembusan |
| --- | --- | --- |
| Kerentanan, tindak lanjut notifikasi | dit.ksstikmt@bssn.go.id | |
| Insiden atau indikasi penyusupan | dit.ksstikmt@bssn.go.id | bantuanlayanan70@bssn.go.id, ict-csirt@komdigi.go.id |

Alamat pertama diberikan operator; dua lainnya disalin dari paparan BSSN 30
Desember 2026. Ketiganya belum diverifikasi ke dokumen resmi. Minta operator
memastikannya sebelum pengiriman pertama. Untuk insiden mendesak, operator juga
menelepon Bantuan70: +62 811 1065 2018.

## Aturan

1. **Jangan mengirim.** Serahkan draf ke operator, walaupun agent punya akses
   email. Kirim hanya bila operator menyetujui isi dan penerima draf final itu.
2. **Jangan mengarang.** Waktu, dampak, dan tindakan yang tidak diketahui
   dibiarkan `[ISI]` dan ditanyakan ke operator.
3. **Pisahkan fakta dan dugaan.** Hasil skrip adalah indikasi.
4. **Jangan menyertakan** kata sandi, kunci, community SNMP, data pelanggan,
   export mentah, atau sampel malware.
5. **Nama dan IP perangkat memakai alias.** Kirim rinciannya hanya lewat kanal
   yang ditentukan BSSN.
6. **Usulan advisory bukan terbitan BSSN.** BSSN yang memutuskan apakah
   dimuat. Jangan memakai logo, nomor advisory, atau nama BSSN sebagai penerbit.
7. **Jangan menunda laporan insiden** demi melengkapi analisis.

## Alur kerja

1. Siapkan `rekap.json` dari skill `isp-threat-mitigation`:
   `rekap_jaringan.py ... --json rekap.json`. Tanpa rekap, isi
   `templates/laporan-manual.md`.
2. Tentukan jenisnya. Ada `INDIKASI DISUSUPI` atau layanan terganggu: `insiden`.
3. Buat draf:

   ```
   python3 scripts/buat_laporan_bssn.py --rekap rekap.json --jenis kerentanan \
       --penyelenggara "PT Contoh Net" --asn 64500 \
       --kontak "Nama PIC, +62..., noc@contoh.id" --out laporan-bssn
   ```

4. Tanyakan operator semua bagian `[ISI]`, lalu lengkapi `laporan.md`.
5. Cocokkan cara mengatasi dengan advisory vendor terbaru dan perangkat yang
   dipakai. Isi `data/mitigasi.json` umum dan bisa basi.
6. Operator membuka `laporan.eml`, mengganti lampiran `laporan.md` dengan versi
   lengkap, memeriksa penerima, lalu mengirim.
7. Catat waktu kirim dan nomor tiket atau balasan BSSN.
8. Setelah selesai, kirim laporan akhir: penyebab, perbaikan, status layanan.

## Usulan advisory

`usulan-advisory.md` hanya memuat kelemahan, risiko, cara mengatasi, verifikasi,
dan referensi. Sebelum dikirim, pastikan:

- tidak ada nama ISP, IP, nama perangkat, atau jumlah perangkat;
- celah yang belum ada perbaikannya tidak dijelaskan cara mengeksploitasinya,
  dan vendornya sudah diberi tahu;
- langkahnya sudah diuji, atau ditulis jelas bila belum.

Terbitan resmi ada di <https://idsirtii.bssn.go.id/publications/advisories>.
Cek dulu apakah topiknya sudah dimuat di sana.
