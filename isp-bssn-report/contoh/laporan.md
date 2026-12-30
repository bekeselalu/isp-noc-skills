> CONTOH dengan ISP dan data fiktif. Bukan laporan nyata.

# Laporan insiden keamanan siber

Terbatas. Hanya untuk BSSN dan pihak yang berwenang.

- Penyelenggara: PT Contoh Net
- ASN: 64500
- Kontak 24 jam: Nama PIC, +62 8xx-xxxx-xxxx, noc@contoh.example
- Waktu laporan: 30-12-2026 10:00 WIB

## Laporan awal

1. Sistem dan pelanggan terdampak: Satu router border dan satu router akses; sekitar 200 pelanggan rumahan pada router akses.
2. Waktu diketahui dan indikasinya: 30-12-2026 09.15 WIB. Ditemukan akun administrator yang tidak dikenal saat pemeriksaan rutin.
3. Layanan yang terganggu: Tidak ada gangguan layanan sampai laporan ini dibuat.
4. Tindakan yang sudah dilakukan: Log dan konfigurasi disalin, akses manajemen dibatasi, isolasi router border disiapkan.
5. Bantuan yang dibutuhkan: Arahan analisis lanjutan dan kanal aman untuk mengirim bukti.

## Ringkasan pemeriksaan

3 perangkat ada di inventaris.

| Status | Jumlah |
| --- | --- |
| INDIKASI DISUSUPI | 1 |
| RENTAN DAN TERBUKA | 1 |
| BELUM DIPERIKSA | 1 |

Status adalah hasil pemeriksaan otomatis dan perlu dikonfirmasi.

## Perangkat terdampak

| Alias | Peran | Versi | Status | Prioritas |
| --- | --- | --- | --- | --- |
| Perangkat-01 | border | 7.19.5 | INDIKASI DISUSUPI | 1 |
| Perangkat-02 | akses | 6.49.10 | RENTAN DAN TERBUKA | 1 |

Nama dan alamat IP perangkat disampaikan lewat kanal yang ditentukan BSSN.

## Temuan dan cara mengatasinya

### Indikasi penyusupan pada router MikroTik

Perangkat: Perangkat-01

Risiko: Penyerang dapat mengendalikan router, mengalihkan atau menyadap trafik, dan berpindah ke perangkat lain.

1. Salin log dan konfigurasi ke luar perangkat sebelum perubahan apa pun.
2. Isolasi perangkat dari jaringan sesuai keputusan penanggung jawab.
3. Periksa user, kunci SSH, script, scheduler, proxy, dan tunnel yang tidak dikenal.
4. Pasang bersih dengan Netinstall ke versi yang sudah diperbaiki; jangan memulihkan berkas backup dari perangkat yang dicurigai.
5. Ganti semua kredensial yang pernah ada di perangkat.
6. Periksa perangkat lain yang memakai kredensial yang sama.

Verifikasi: Tidak ada akun, script, atau koneksi asing setelah pemulihan, dan log dipantau dari server terpisah.

Status penanganan: berjalan, bukti sudah diamankan dan isolasi menunggu jalur cadangan.

### RouterOS rentan terhadap pengambilalihan lewat SSH (CVE-2026-67279, CVE-2026-86060)

Perangkat: Perangkat-01, Perangkat-02

Risiko: Penyerang yang dapat menjangkau port SSH bisa mengendalikan router tanpa login.

1. Batasi SSH ke jaringan manajemen atau matikan sampai pembaruan terpasang.
2. Perbarui ke RouterOS 7.24.3, 7.23.6, 6.49.21, atau yang lebih baru; utamakan rilis terbaru.
3. Periksa tanda penyusupan sebelum dan sesudah pembaruan.

Verifikasi: Versi sudah diperbarui dan port SSH tertutup dari internet serta jaringan pelanggan.

Status penanganan: berjalan, SSH sudah dibatasi dan pembaruan dijadwalkan 02-01-2027.

### Layanan manajemen terbuka ke internet

Perangkat: Perangkat-02

Risiko: Layanan dapat dicoba atau dieksploitasi dari mana saja.

1. Matikan layanan yang tidak dipakai.
2. Batasi layanan yang dipakai ke jaringan manajemen atau VPN.
3. Pasang firewall IPv4 dan IPv6; amati dalam mode hitung sebelum membuang paket.
4. Periksa aturan dstnat yang meneruskan port ke perangkat internal.

Verifikasi: Pemindaian ulang dari luar jaringan tidak menemukan port tersebut.

Status penanganan: selesai, port sudah tertutup saat dicek ulang dari luar.

## Permohonan

Mohon arahan BSSN atas laporan ini. Terlampir usulan advisory tanpa identitas
penyelenggara, yang dapat ditinjau bila dinilai bermanfaat untuk ISP lain.
