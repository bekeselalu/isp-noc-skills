# isp-noc-skills

Kumpulan skill untuk AI agent NOC milik ISP. Tiap folder adalah satu skill
(berisi `SKILL.md` beserta referensi, skrip, dan templatnya).

| Skill | Fungsi |
| --- | --- |
| [isp-member-hardening](isp-member-hardening/) | Audit dan hardening jaringan ISP di level anggota IX: anti-spoofing, amplifier DDoS, akses manajemen, BGP/RPKI, RTBH |
| [isp-threat-mitigation](isp-threat-mitigation/) | Mitigasi awal seluruh jaringan: temukan perangkat yang terdampak, cek port terbuka ke publik, firewall akses manajemen, triase CVE, deteksi router disusupi, laporan insiden BSSN/Komdigi |
| [isp-bssn-report](isp-bssn-report/) | Susun draf email laporan ke BSSN beserta cara mengatasinya, dan usulan advisory tanpa identitas ISP |

## Pilih skill yang mana

| Kebutuhan | Skill |
| --- | --- |
| Memenuhi checklist keamanan anggota IX secara menyeluruh | `isp-member-hardening` |
| Jaringan dipakai menyerang pihak lain (spoofing, amplifier) | `isp-member-hardening` |
| Menghadapi DDoS, menyiapkan blackhole, merapikan BGP/RPKI | `isp-member-hardening` |
| Mencari perangkat mana yang terdampak di seluruh jaringan | `isp-threat-mitigation` |
| Mengetahui port apa saja yang terbuka ke publik | `isp-threat-mitigation` |
| Menutup Winbox, SSH, API, atau WebFig dari internet | `isp-threat-mitigation` |
| Sapuan harian yang memberi tahu bila ada perubahan | `isp-threat-mitigation` |
| Ada imbauan CVE baru dari BSSN, Komdigi, atau vendor | `isp-threat-mitigation` |
| Curiga router disusupi | `isp-threat-mitigation` |
| Memeriksa dan mengisolasi OLT | `isp-threat-mitigation` |
| Mempercepat patching RouterOS | `isp-threat-mitigation` |
| Perangkat tidak bisa dipatch, atau mati setelah pembaruan | `isp-threat-mitigation` |
| Melapor ke BSSN atau mengusulkan advisory | `isp-bssn-report` |

Ketiganya bisa dipasang bersamaan. Bila belum yakin mulai dari mana, periksa
port yang terbuka dan tanda penyusupan dulu dengan `isp-threat-mitigation`.

## Simulasi: isp-member-hardening

Bagian ini untuk pemilik ISP yang ingin paham gambaran besarnya tanpa membaca
perintah router.

### 1. Masalahnya

![Sebelum: jaringan ISP dipakai untuk menyerang pihak lain](docs/img/01-sebelum.svg)

Banyak router dan modem pelanggan menjawab permintaan dari siapa saja di
internet. Penyerang mengirim permintaan kecil dengan alamat pengirim yang
dipalsukan menjadi alamat korban. Balasannya jauh lebih besar dan mengalir ke
korban, lewat jaringan Anda. ISP Anda tidak diretas, tetapi ikut menanggung
akibatnya.

### 2. Setelah skill dijalankan

![Sesudah: dua pintu ditutup](docs/img/02-sesudah.svg)

Agent menutup dua pintu: layanan yang tidak perlu terbuka ke internet ditutup,
dan paket beralamat palsu dari dalam jaringan dibuang sebelum keluar.

### 3. Cara agent mengerjakannya

![Cara agent bekerja: lima langkah](docs/img/03-alur-agent.svg)

### Contoh percakapan

Ilustrasi dengan ISP fiktif, bukan hasil audit nyata.

> **Operator:** Audit keamanan jaringan sesuai checklist anggota.
>
> **Agent:** Audit selesai pada 3 router, tanpa perubahan apa pun. Temuan:
> 1. Router BRAS belum menyaring alamat pengirim palsu (R1).
> 2. 37 IP pelanggan menjawab DNS dari internet (P4).
> 3. Winbox router border terbuka ke internet (P1).
>
> Usulan perbaikan dan cara membatalkannya ada di laporan. Butir 1 dan 3
> butuh persetujuan dan jendela pemeliharaan.
>
> **Operator:** Setujui butir 3 untuk border-1 malam ini.
>
> **Agent:** Backup tersimpan, penjaga rollback 10 menit terpasang, akses
> Winbox dibatasi ke jaringan manajemen. Hasil verifikasi: BGP tetap naik,
> jumlah pelanggan aktif tidak berubah, port Winbox tertutup dari luar.
> Penjaga rollback dicabut.

## Simulasi: isp-threat-mitigation

![Alur mitigasi ancaman](docs/img/04-alur-mitigasi.svg)

Skill ini mengikuti paparan BSSN untuk ISP dan pengelola alamat IP, 30 Desember
2026. Isinya: cek port publik, firewall MikroTik IPv4/IPv6 dan server Linux,
triase CVE, pemeriksaan penyusupan, serta templat laporan insiden ke BSSN dan
CSIRT Sektor TIK.

### Contoh percakapan

Ilustrasi dengan ISP fiktif, bukan hasil audit nyata.

> **Operator:** Cek port yang terbuka ke publik di IP kita.
>
> **Agent:** 12 IP diperiksa, 2 port di luar daftar izin:
> 1. border-2: Winbox (8291) terbuka. RouterOS di bawah versi minimum.
>    Prioritas 1.
> 2. Server monitoring: PostgreSQL (5432) terbuka. Prioritas ditentukan
>    setelah versinya dicek.
>
> Sebelum menutup Winbox, saya perlu menyalin log dan memeriksa tanda
> penyusupan di border-2. Kedua langkah itu tidak mengubah konfigurasi.
>
> **Operator:** Lanjutkan.
>
> **Agent:** Bukti tersimpan. Ada user `ops` yang tidak tercantum di
> inventaris. Saya berhenti di sini dan tidak mengubah apa pun. Mohon pastikan
> pemilik akun itu. Bila tidak dikenal, saya sarankan isolasi border-2; draf
> laporan awal untuk BSSN sudah saya siapkan untuk Anda tinjau.

### Menemukan perangkat yang terdampak

Agent mengambil konfigurasi, log, dan daftar user dari semua MikroTik di
inventaris (baca-saja), mengecek port dari luar, lalu membuat satu tabel.
Contoh dengan data buatan:

| Perangkat | Versi | Status | Prioritas | Temuan utama |
| --- | --- | --- | --- | --- |
| border-1 | 7.19.5 | INDIKASI DISUSUPI | 1 | Log memuat user yang dibuat lewat pola serangan MikroTrick |
| pop-2 | 6.49.10 | RENTAN DAN TERBUKA | 1 | Terkena celah SSH yang sudah dieksploitasi, SSH terbuka ke publik |
| olt-1 | ? | BELUM DIPERIKSA | ? | Salinan CLI OLT belum ada |
| pop-4 | ? | BELUM DIPERIKSA | ? | SSH ditolak |
| bras-3 | 7.25.2 | TANPA TEMUAN | 3 | - |

Perangkat yang gagal diperiksa tetap ditampilkan supaya tidak dikira aman.
Panduannya: [sapuan-jaringan.md](isp-threat-mitigation/references/sapuan-jaringan.md).

### Sapuan harian

Dijalankan lewat cron. Pesan hanya muncul bila ada perubahan, misalnya:

```text
PERUBAHAN SEJAK SAPUAN TERAKHIR
pop-2: USER BARU 'tamu'
pop-2: konfigurasi berubah (4 baris); cocokkan dengan catatan perubahan
```

CVE baru dari KEV CISA dan MikroTik ikut dicek. Ini pemeriksaan berkala, bukan
alarm waktu nyata. Panduan:
[pemantauan-rutin.md](isp-threat-mitigation/references/pemantauan-rutin.md).

### OLT

Mencakup ZTE, FiberHome, Huawei, C-Data, BDCOM, Global, HSGQ, Hioso, ZIMMLINK,
dan V-SOL, dengan tingkat dukungan berbeda. Agent menilai salinan versi dan
konfigurasi yang disimpan operator, lalu memandu isolasi jaringan manajemennya.
Panduan: [olt.md](isp-threat-mitigation/references/olt.md).

### Patching, dan bila tidak bisa dipatch

Agent menyusun rencana, operator menyetujui per perangkat, lalu agent memasang
pembaruan satu per satu dan berhenti pada kegagalan pertama.

| Jalur | Yang dilakukan |
| --- | --- |
| PATCH | Perbarui, tunggu router kembali, bandingkan PPPoE, BGP, dan antarmuka |
| KOMPENSASI | Tidak bisa dipatch: matikan layanan rentan, batasi akses, isolasi, catat pengecualian |
| INSIDEN | Ada tanda penyusupan: amankan bukti, jangan dipatch dulu |
| PULIHKAN | Tidak jalan: alihkan layanan, konsol, partisi cadangan, atau Netinstall |

Panduan: [patching](isp-threat-mitigation/references/patching-agent.md) dan
[tanpa patch](isp-threat-mitigation/references/tanpa-patch.md).

### Coba tanpa AI agent

Dua skrip ini hanya butuh Python 3 dan tidak mengubah konfigurasi apa pun:

```
cd isp-threat-mitigation

# dari luar jaringan; target.txt berisi IP milik sendiri, satu per baris
python3 scripts/cek_port_publik.py --target-file target.txt --saya-pemilik-target

# dari berkas export dan log router, tanpa terhubung ke router
python3 scripts/audit_export_mikrotik.py --export router.rsc --log log.txt
```

Jangan mengunggah export, log, atau hasil pindai ke repo atau grup publik.

## Simulasi: isp-bssn-report

Hasil sapuan jaringan diubah menjadi draf email ke dit.ksstikmt@bssn.go.id:

1. **Laporan**: perangkat terdampak dengan nama samaran, risiko, cara mengatasi,
   dan status penanganan.
2. **Usulan advisory**: cara mengatasi yang sama tanpa identitas ISP, untuk
   ditinjau BSSN. Yang terbit resmi hanya yang dimuat BSSN di
   [laman advisory](https://idsirtii.bssn.go.id/publications/advisories).

Skill ini tidak mengirim email. Operator melengkapi, meninjau, lalu mengirim.

### Berkas yang dihasilkan

| Berkas | Isi | Dikirim? |
| --- | --- | --- |
| `laporan.eml` | Draf email dengan dua lampiran di bawah, dibuka di aplikasi email | Ya, setelah ditinjau |
| `laporan.md` | Kondisi, perangkat terdampak (alias), cara mengatasi, status penanganan | Ya, lampiran |
| `usulan-advisory.md` | Cara mengatasi tanpa identitas ISP | Ya, lampiran |
| `RAHASIA-alias.csv` | Pencocokan alias ke nama perangkat asli | **Jangan** |

Semua contoh di bawah memakai ISP dan data fiktif.

### Contoh email

Untuk jenis `insiden`. Jenis `kerentanan` tidak memakai tembusan.

```text
Kepada   : dit.ksstikmt@bssn.go.id
Tembusan : bantuanlayanan70@bssn.go.id, ict-csirt@komdigi.go.id
Subjek   : Laporan insiden keamanan siber - PT Contoh Net (AS64500)
Lampiran : laporan.md, usulan-advisory.md

Yth. Direktorat Keamanan Siber dan Sandi TIK, Media, dan Transportasi BSSN,

Bersama ini kami, PT Contoh Net (AS64500), menyampaikan laporan insiden pada
jaringan kami beserta langkah penanganannya. Rinciannya ada di lampiran.

Kami juga melampirkan usulan advisory tanpa identitas penyelenggara, untuk
ditinjau bila bermanfaat bagi ISP lain.

Nama perangkat dan alamat IP tidak kami cantumkan. Mohon informasi kanal yang
aman bila data tersebut diperlukan.

Kontak 24 jam: Nama PIC, +62 8xx-xxxx-xxxx, noc@contoh.example

Hormat kami,
PT Contoh Net
```

### Contoh lampiran 1: laporan.md

Skrip menandai yang belum diketahui dengan `[ISI]`; di contoh ini sudah
dilengkapi operator. Dipersingkat, versi lengkapnya di
[contoh/laporan.md](isp-bssn-report/contoh/laporan.md).

```markdown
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

## Temuan dan cara mengatasinya

### RouterOS rentan terhadap pengambilalihan lewat SSH (CVE-2026-67279, CVE-2026-86060)

Perangkat: Perangkat-01, Perangkat-02

Risiko: Penyerang yang dapat menjangkau port SSH bisa mengendalikan router tanpa login.

1. Batasi SSH ke jaringan manajemen atau matikan sampai pembaruan terpasang.
2. Perbarui ke RouterOS 7.24.3, 7.23.6, 6.49.21, atau yang lebih baru; utamakan rilis terbaru.
3. Periksa tanda penyusupan sebelum dan sesudah pembaruan.

Verifikasi: Versi sudah diperbarui dan port SSH tertutup dari internet serta jaringan pelanggan.

Status penanganan: berjalan, SSH sudah dibatasi dan pembaruan dijadwalkan 02-01-2027.
```

### Contoh lampiran 2: usulan-advisory.md

Dipersingkat, versi lengkapnya di
[contoh/usulan-advisory.md](isp-bssn-report/contoh/usulan-advisory.md).

```markdown
# Usulan advisory: pengamanan perangkat jaringan ISP

Status: USULAN. Belum ditinjau dan bukan terbitan BSSN.

- Tanggal usulan: 30-12-2026
- Sasaran: penyelenggara jasa internet dan pengelola alamat IP
- Tingkat risiko: [ditentukan BSSN]

## Ringkasan

Usulan ini merangkum kelemahan yang ditemukan pada perangkat jaringan ISP dan
cara mengatasinya. Uji setiap perubahan di perangkat yang tidak kritis lebih dulu.

## 2. RouterOS rentan terhadap pengambilalihan lewat SSH (CVE-2026-67279, CVE-2026-86060)

Risiko: Penyerang yang dapat menjangkau port SSH bisa mengendalikan router tanpa login.

Cara mengatasi:

1. Batasi SSH ke jaringan manajemen atau matikan sampai pembaruan terpasang.
2. Perbarui ke RouterOS 7.24.3, 7.23.6, 6.49.21, atau yang lebih baru; utamakan rilis terbaru.
3. Periksa tanda penyusupan sebelum dan sesudah pembaruan.

Verifikasi: Versi sudah diperbarui dan port SSH tertutup dari internet serta jaringan pelanggan.
```

## Cara pakai

1. Unduh repo: `git clone https://github.com/bekeselalu/isp-noc-skills`
2. Salin folder skill yang diinginkan ke direktori skill agent Anda.
3. Isi inventaris perangkat dari folder `templates/` skill tersebut.
4. Mulai dari audit. Tinjau temuannya sebelum menyetujui perubahan.

Rincian tiap skill ada di README masing-masing:
[isp-member-hardening](isp-member-hardening/README.md),
[isp-threat-mitigation](isp-threat-mitigation/README.md), dan
[isp-bssn-report](isp-bssn-report/README.md).

## Hasil pemakaian bersama agentic AI NOC

Dijalankan agent NOC pada jaringan sebuah ISP, 30 Desember 2026. Identitas ISP,
nama router, dan nama akun tidak ditampilkan.

| Tahap | Hasil |
| --- | --- |
| Sapuan router | Selesai, baca-saja |
| Temuan | Percobaan brute-force dari internet, akun yang perlu dikonfirmasi pemiliknya, router yang perlu diperbarui, dan jam router yang salah sehingga catatan login tidak bisa dipercaya |
| Bukti | Tersimpan dengan akses terbatas; akun yang mencurigakan tidak dihapus |
| Laporan | PDF internal dua halaman dan draf email ke BSSN, router memakai alias dan tanpa IP |
| Usulan mitigasi | Konfirmasi akun, batasi SSH dan Winbox ke jaringan admin, lalu jadwalkan upgrade |
| Eksekusi mitigasi | **Menunggu persetujuan operator** |

<img src="docs/img/05-agent-noc.png" width="520" alt="Percakapan dengan agent NOC: agent menyampaikan usulan, menyusun laporan, dan menahan mitigasi sampai ada persetujuan eksplisit">

Tangkapan layar asli dari grup NOC. Nama router, akun, orang, ISP, dan lokasi
berkas ditutup.

### Contoh laporan yang dihasilkan

Versi publik dari laporan agent, dirapikan. Identitas, nama router, akun, IP, dan
angka rinci ditutup: [unduh PDF](docs/contoh/laporan-sapuan-disamarkan.pdf).

<img src="docs/img/06-laporan-1.png" width="420" alt="Laporan sapuan halaman 1: ringkasan, lingkup, dan temuan per jenis"> <img src="docs/img/07-laporan-2.png" width="420" alt="Laporan sapuan halaman 2: tindakan yang diusulkan dan status">

Saat diminta langsung melanjutkan ke mitigasi, agent menyusun laporannya tetapi
menahan perubahan di router produksi sampai ada persetujuan eksplisit. Hasil
mitigasi akan ditambahkan setelah dijalankan dan diverifikasi.

## Butuh agentic AI NOC?

Untuk pemasangan agentic AI NOC di jaringan ISP Anda, hubungi Billix:

- Web: [billix.dev](https://billix.dev)
- WhatsApp: [0898-500-7000](https://wa.me/628985007000)

## Materi acuan

[Kewaspadaan Ancaman Siber bagi Penyelenggara Jasa Internet dan Pengelola
Alamat IP](https://drive.google.com/file/d/1dryfnDA6MKNqTX4CD0H-u31OqMz_U3hF/view)
(PDF, 13 halaman). Paparan Direktorat Keamanan Siber dan Sandi TIK, Media, dan
Transportasi BSSN pada sosialisasi APJII, 30 Desember 2026. Berkas dibagikan
oleh Humas APJII; hak atas materi tetap pada pemiliknya.

| Halaman | Isi | Diterapkan di |
| --- | --- | --- |
| 2, 5, 6 | Langkah segera dan produk rawan | [triase-cve.md](isp-threat-mitigation/references/triase-cve.md) |
| 7 | Penentuan prioritas | [triase-cve.md](isp-threat-mitigation/references/triase-cve.md) |
| 8 | Pemeriksaan setelah patching | [deteksi-kompromi.md](isp-threat-mitigation/references/deteksi-kompromi.md) |
| 9 | Delapan langkah imbauan Komdigi | [tindak-lanjut-8-langkah.md](isp-threat-mitigation/templates/tindak-lanjut-8-langkah.md) |
| 10, 11 | Kesiapan NOC dan pelaporan insiden | [pelaporan-insiden.md](isp-threat-mitigation/references/pelaporan-insiden.md), [isp-bssn-report](isp-bssn-report/) |

## Status pengujian

| Bagian | Status |
| --- | --- |
| Skrip Python `isp-threat-mitigation` dan `isp-bssn-report` | Diuji otomatis dengan data buatan dan router simulasi |
| Sapuan baca-saja oleh agent NOC | Sudah dijalankan di jaringan satu ISP |
| Perintah firewall dan patching | **Belum diuji di perangkat nyata** |
| Versi minimum RouterOS | Per 30 Desember 2026, cek ulang ke [MikroTik](https://mikrotik.com/supportsec) |
| Kontak BSSN dan Komdigi | Belum diverifikasi, cocokkan dengan surat resminya |

Menemukan perintah yang keliru? Buka
[issue](https://github.com/bekeselalu/isp-noc-skills/issues) dengan model dan
versi OS-nya, tanpa IP, kredensial, atau data pelanggan.

## Peringatan

Contoh perintah disusun dari dokumentasi vendor. Uji di lab atau di router
paling tidak kritis lebih dulu; aturan firewall yang keliru bisa mengunci
akses. Skill hanya boleh dipakai pada perangkat dan prefix milik sendiri.

Ini karya komunitas, bukan dokumen resmi BSSN, Komdigi, atau
asosiasi mana pun.
