# isp-noc-skills

Kumpulan skill untuk AI agent NOC milik ISP. Tiap folder adalah satu skill
(berisi `SKILL.md` beserta referensi, skrip, dan templatnya).

| Skill | Fungsi |
| --- | --- |
| [isp-member-hardening](isp-member-hardening/) | Audit dan hardening jaringan ISP di level anggota IX: anti-spoofing, amplifier DDoS, akses manajemen, BGP/RPKI, RTBH |
| [isp-threat-mitigation](isp-threat-mitigation/) | Mitigasi ancaman siber: cek port terbuka ke publik, firewall akses manajemen, triase CVE, deteksi router disusupi, laporan insiden BSSN/Komdigi |

## Simulasi: apa yang sebenarnya dikerjakan skill ini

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

## Cara pakai

Salin folder skill yang diinginkan ke direktori skill agent Anda, lalu ikuti
README di dalam folder tersebut.

## Peringatan

Contoh perintah disusun dari dokumentasi vendor dan belum diuji di setiap
versi perangkat. Uji di lab atau di router paling tidak kritis lebih dulu.
Skill hanya boleh dipakai pada perangkat dan prefix milik sendiri.

Ini karya komunitas, bukan dokumen resmi asosiasi mana pun.
