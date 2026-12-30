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
| Ada imbauan CVE baru dari BSSN, Komdigi, atau vendor | `isp-threat-mitigation` |
| Curiga router disusupi | `isp-threat-mitigation` |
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
| olt-1 | 1.2 | BELUM DIPERIKSA | ? | Bukan MikroTik, perlu dicek ke vendor |
| pop-4 | ? | BELUM DIPERIKSA | ? | SSH ditolak |
| bras-3 | 7.25.2 | TANPA TEMUAN | 3 | - |

Perangkat yang gagal diperiksa tetap ditampilkan supaya tidak dikira aman.
Panduannya: [sapuan-jaringan.md](isp-threat-mitigation/references/sapuan-jaringan.md).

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

## Cara pakai

1. Unduh repo: `git clone https://github.com/bekeselalu/isp-noc-skills`
2. Salin folder skill yang diinginkan ke direktori skill agent Anda.
3. Isi inventaris perangkat dari folder `templates/` skill tersebut.
4. Mulai dari audit. Tinjau temuannya sebelum menyetujui perubahan.

Rincian tiap skill ada di README masing-masing:
[isp-member-hardening](isp-member-hardening/README.md),
[isp-threat-mitigation](isp-threat-mitigation/README.md), dan
[isp-bssn-report](isp-bssn-report/README.md).

## Status pengujian

| Bagian | Status |
| --- | --- |
| Skrip Python `isp-threat-mitigation` dan `isp-bssn-report` | Diuji dengan data buatan dan router simulasi |
| Perintah router, firewall, dan patching | **Belum diuji di perangkat nyata** |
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
