# Bila perangkat tidak bisa dipatch atau tidak jalan

## Tentukan penyebabnya

| Penyebab | Jalur |
| --- | --- |
| Vendor tidak lagi menyediakan pembaruan | Parameter pengganti + jadwal penggantian |
| Ruang disk atau RAM kurang | Hapus berkas tidak perlu, coba Netinstall di unit cadangan; bila gagal, parameter pengganti |
| Aplikasi atau konfigurasi tidak cocok dengan versi baru | Parameter pengganti sampai lolos uji lab |
| Tidak boleh reboot sekarang | Parameter pengganti sampai jendela berikutnya |
| Pembaruan gagal, router masih jalan di versi lama | Simpan log, parameter pengganti, cari penyebab; jangan mengulang terus |
| Router tidak kembali atau tidak bisa diakses | Bagian "Perangkat tidak jalan" |

## Parameter pengganti

Tujuannya membuat celah tidak terjangkau. Terapkan berlapis:

1. **Matikan layanan yang rentan.**

   | Kerentanan | Yang dimatikan atau ditutup |
   | --- | --- |
   | CVE-2026-67279, 86060, 67276 (SSH) | SSH; kelola lewat Winbox dari jaringan manajemen atau konsol |
   | CVE-2026-84411, 67281 (WebFig) | `www` dan `www-ssl` |
   | CVE-2026-67277 (bandwidth test) | `/tool bandwidth-server` |
   | CVE-2026-88464 (SNMP) | SNMP, atau batasi ke satu IP NMS |
   | CVE-2026-98432 (TCP kernel) | Semua TCP masuk ke router dari eksternal, kecuali peer BGP |

2. **Batasi alamat** pada layanan yang harus tetap hidup.
3. **Tutup dari perangkat lain.** Pasang ACL di router atau switch di depannya.
   Perangkat yang rentan tidak boleh menjadi satu-satunya pelindung dirinya.
4. **Pisahkan jaringannya.** Pindahkan manajemen ke VLAN atau VRF tersendiri,
   akses hanya lewat VPN dan jump host.
5. **Bedakan kredensialnya** dari perangkat lain.
6. **Pantau lebih ketat.** Log ke server terpisah, alarm login dan perubahan,
   dan periksa ulang tanda penyusupan tiap minggu.

Untuk MikroTik berjalur KOMPENSASI, `patch_mikrotik.py rencana` membuat
`kompensasi-<nama>.rsc`. Itu **usulan**: sesuaikan, minta persetujuan, pasang
penjaga rollback, dan ikuti `firewall-mikrotik.md`. Jangan diimpor mentah.
Bila kerentanannya di SSH dan SSH tidak benar-benar dibutuhkan, matikan.

Verifikasi dari luar, dari jaringan pelanggan, dan dari jaringan manajemen.
Lalu catat di `templates/pengecualian-patch.md`, dengan persetujuan dan tanggal
berakhir. Tinjau paling lama tiap 30 hari.

Bila celahnya sudah dieksploitasi dan paparannya tidak bisa ditutup, sarankan
perangkat dilepas atau diganti. Itu keputusan operator.

## Perangkat tidak jalan

1. **Jangan mengulang perintah atau reboot berkali-kali.** Hentikan patching
   perangkat lain.
2. Pastikan masalahnya di perangkat, bukan jalur aksesnya: cek dari tetangga,
   link, listrik, dan MAC-Winbox atau konsol.
3. Beri tahu operator: perangkat, waktu, layanan dan pelanggan terdampak.
4. Pulihkan layanan dulu: alihkan ke jalur atau unit cadangan.
5. Lewat konsol, catat pesan boot. Bila ada partisi cadangan, boot dari sana.
6. Bila tidak ada, Netinstall ke versi yang sudah diperbaiki, lalu susun
   konfigurasi dari `export.rsc` yang sudah diperiksa. Export menyembunyikan
   rahasia, jadi password dan secret dimasukkan ulang dari penyimpanan aman.
7. Bila perangkat ada indikasi disusupi, simpan unitnya sebagai bukti dan pakai
   unit pengganti.
8. Verifikasi, catat penyebab, dan perbaiki rencana sebelum melanjutkan
   perangkat lain. Bila layanan pelanggan terganggu, nilai apakah perlu dilaporkan
   dengan skill `isp-bssn-report`.
