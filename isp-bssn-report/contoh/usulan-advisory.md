> CONTOH dengan ISP dan data fiktif. Bukan laporan nyata.

# Usulan advisory: pengamanan perangkat jaringan ISP

Status: USULAN. Belum ditinjau dan bukan terbitan BSSN.

- Tanggal usulan: 30-12-2026
- Sasaran: penyelenggara jasa internet dan pengelola alamat IP
- Tingkat risiko: [ditentukan BSSN]

## Ringkasan

Usulan ini merangkum kelemahan yang ditemukan pada perangkat jaringan ISP dan
cara mengatasinya. Uji setiap perubahan di perangkat yang tidak kritis lebih dulu.

## 1. Indikasi penyusupan pada router MikroTik

Risiko: Penyerang dapat mengendalikan router, mengalihkan atau menyadap trafik, dan berpindah ke perangkat lain.

Cara mengatasi:

1. Salin log dan konfigurasi ke luar perangkat sebelum perubahan apa pun.
2. Isolasi perangkat dari jaringan sesuai keputusan penanggung jawab.
3. Periksa user, kunci SSH, script, scheduler, proxy, dan tunnel yang tidak dikenal.
4. Pasang bersih dengan Netinstall ke versi yang sudah diperbaiki; jangan memulihkan berkas backup dari perangkat yang dicurigai.
5. Ganti semua kredensial yang pernah ada di perangkat.
6. Periksa perangkat lain yang memakai kredensial yang sama.

Verifikasi: Tidak ada akun, script, atau koneksi asing setelah pemulihan, dan log dipantau dari server terpisah.

## 2. RouterOS rentan terhadap pengambilalihan lewat SSH (CVE-2026-67279, CVE-2026-86060)

Risiko: Penyerang yang dapat menjangkau port SSH bisa mengendalikan router tanpa login.

Cara mengatasi:

1. Batasi SSH ke jaringan manajemen atau matikan sampai pembaruan terpasang.
2. Perbarui ke RouterOS 7.24.3, 7.23.6, 6.49.21, atau yang lebih baru; utamakan rilis terbaru.
3. Periksa tanda penyusupan sebelum dan sesudah pembaruan.

Verifikasi: Versi sudah diperbarui dan port SSH tertutup dari internet serta jaringan pelanggan.

## 3. Layanan manajemen terbuka ke internet

Risiko: Layanan dapat dicoba atau dieksploitasi dari mana saja.

Cara mengatasi:

1. Matikan layanan yang tidak dipakai.
2. Batasi layanan yang dipakai ke jaringan manajemen atau VPN.
3. Pasang firewall IPv4 dan IPv6; amati dalam mode hitung sebelum membuang paket.
4. Periksa aturan dstnat yang meneruskan port ke perangkat internal.

Verifikasi: Pemindaian ulang dari luar jaringan tidak menemukan port tersebut.

## Pelaporan

Bila ditemukan indikasi insiden, laporkan ke Nasional CSIRT BSSN
(bantuanlayanan70@bssn.go.id) dan CSIRT Sektor TIK (ict-csirt@komdigi.go.id).

## Referensi

- https://cert.pl/en/posts/2026/09/vulnerabilities-in-mikrotik-routeros-actively-exploited/
- https://mikrotik.com/supportsec/september-2026-vulnerability/
