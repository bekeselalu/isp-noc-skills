# Pelaporan insiden dan tindak lanjut

## Kontak

Disalin dari paparan BSSN 30 Desember 2026 yang merujuk surat Komdigi
1722/DJID.5/DT.01.13/12/2026. Operator perlu mencocokkannya dengan surat
aslinya dan mengujinya sebelum dibutuhkan.

| Tujuan | Kontak |
| --- | --- |
| Nasional CSIRT BSSN (Bantuan70) | +62 811 1065 2018, bantuanlayanan70@bssn.go.id |
| CSIRT Sektor TIK Komdigi | ict-csirt@komdigi.go.id |

Untuk menyusun email laporan beserta cara mengatasinya, pakai skill
`isp-bssn-report`.

## Alur

1. **Deteksi**: penyusupan, gangguan, atau kerentanan yang belum bisa diperbaiki.
2. **Laporan awal**: segera setelah diketahui. Paparan tidak menyebut batas jam;
   operator perlu menanyakannya.
3. **Koordinasi**: BSSN, Komdigi, dan pelanggan terdampak.
4. **Laporan akhir**: penyebab, perbaikan, status layanan.

Agent mengisi `templates/laporan-insiden.md`; operator meninjau dan mengirim.
Pisahkan fakta dari dugaan. Jangan mengirim kata sandi, data pribadi, atau
sampel malware lewat aplikasi pesan.

Bila data pribadi pelanggan mungkin bocor, sarankan operator menghubungi
penasihat hukum soal kewajiban pemberitahuan. Itu di luar cakupan skill ini.

## Delapan langkah imbauan Komdigi

Status dan bukti dicatat di `templates/tindak-lanjut-8-langkah.md`.

## Kesiapan NOC

- Piket utama dan cadangan, nomornya sudah dicoba.
- Kontak NOC upstream dan IX, prosedur DDoS tertulis.
- Perubahan tercatat dan disetujui; saat libur hanya perbaikan keamanan.
- Akses vendor yang tidak dipakai dimatikan, sisanya dibatasi waktu dan alamat.
- Salinan offline konfigurasi, kontak, dan templat laporan, plus koneksi
  internet cadangan untuk mengirimnya.
