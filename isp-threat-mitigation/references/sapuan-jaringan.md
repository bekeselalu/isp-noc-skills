# Sapuan awal seluruh jaringan: mencari perangkat terdampak

Tujuannya satu daftar: perangkat mana yang disusupi, mana yang rentan, dan mana
yang belum diketahui. Semua langkah baca-saja.

## 1. Inventaris semua perangkat

Isi `templates/inventaris.csv`. Kolom penting:

| Kolom | Isi |
| --- | --- |
| `vendor` | `mikrotik` untuk pemeriksaan otomatis; merek OLT di `olt.md`; selain itu manual |
| `ip_publik` | Semua IP publik perangkat, dipisah `;` |
| `inti_atau_banyak_pelanggan` | `ya` atau `tidak` |
| `dieksploitasi` | Untuk non-MikroTik: `ya` bila versinya ada di KEV |

Perangkat yang terlupa adalah yang paling berisiko. Bandingkan inventaris dengan
`/ip neighbor print`, `/ip arp print`, tetangga OSPF/BGP, dan daftar di NMS atau
billing. Perangkat yang ditemukan tetapi tidak dikenal dilaporkan ke operator,
bukan langsung dimasuki.

## 2. Kumpulkan bukti

Siapkan akun baca-saja dengan kunci SSH, dibatasi ke alamat mesin audit. Kunci
host tiap router harus sudah diverifikasi dan ada di `known_hosts`.

```
python3 scripts/kumpulkan_bukti.py --inventaris inventaris.csv --user audit \
    --saya-pemilik-perangkat --out bukti
```

Coba satu router dulu dengan `--hanya <nama>`. Bila grup `read` tidak boleh
membaca sebagian data, skrip mencatatnya sebagai gagal; jangan otomatis menaikkan
hak akses, tanyakan operator.

Router yang tidak bisa diakses bukan berarti aman. Bila password atau kunci yang
seharusnya berlaku tiba-tiba ditolak, itu sendiri patut dicurigai.

## 3. Cek paparan dari luar

Masukkan semua IP publik infrastruktur, lalu blok pelanggan bila perlu:

```
python3 scripts/cek_port_publik.py --target-file target.txt \
    --saya-pemilik-target --izin izin.txt --out hasil-port.json
```

## 4. Rekap

```
python3 scripts/rekap_jaringan.py --inventaris inventaris.csv --bukti bukti \
    --port hasil-port.json --user-sah eka,audit,billing \
    --out rekap.md --csv rekap.csv --json rekap.json
```

Isi `--user-sah` dengan nama user yang memang dipakai. Penyerang bisa memakai
nama apa saja, jadi mengandalkan nama yang sudah dikenal (`ops`) tidak cukup.

| Status | Arti |
| --- | --- |
| INDIKASI DISUSUPI | Ada indikator penyusupan. Perlu dikonfirmasi, tangani paling dulu |
| RENTAN DAN TERBUKA | Celahnya sudah dieksploitasi dan ada port terbuka ke publik |
| PERLU DIPERBAIKI | Ada konfigurasi atau versi berisiko |
| BELUM DIPERIKSA | Data kurang, belum bisa dinilai |
| PERLU DITINJAU | Script, NAT, atau tunnel yang perlu dipastikan pemiliknya |
| TANPA TEMUAN | Tidak ada temuan pada yang diperiksa |

Perangkat `BELUM DIPERIKSA` berprioritas `?`, bukan rendah.
Paparan yang belum dicek dianggap terbuka saat menghitung prioritas.

## 5. Bila ada yang terindikasi disusupi

Cari penyebarannya sebelum memperbaiki satu perangkat saja:

- perangkat lain dengan password, kunci, atau RADIUS secret yang sama;
- perangkat yang log-nya memuat login dari IP router itu;
- user, script, atau scheduler dengan nama yang sama di perangkat lain;
- IP penyerang yang sama di log perangkat lain.

Contoh: `grep -rn "<IP atau nama user>" bukti/`

## 6. Pelanggan atau CPE yang terinfeksi

Sapuan di atas menilai perangkat operator. Untuk mencari pelanggan yang menjadi
sumber serangan, mulai dari IP di data flow, laporan abuse, atau notifikasi BSSN:

```
/ppp active print where address=<IP pelanggan>
/ip dhcp-server lease print where address=<IP pelanggan>
/ip firewall connection print count-only where src-address~"^<IP pelanggan>:"
```

Untuk pelanggan di balik CGNAT, cocokkan IP, port, dan waktu dengan log CGNAT.
Beri tahu pelanggan lewat kanal resmi; jangan masuk ke perangkat milik mereka.

## Perangkat selain MikroTik

OLT: simpan salinan CLI-nya lalu rekap menilainya otomatis, lihat `olt.md`.

Switch, server, dan firewall tampil sebagai `BELUM DIPERIKSA` sampai
operator memeriksanya. Cocokkan versi dengan advisory vendor
(`triase-cve.md`), periksa akun dan log, lalu catat hasilnya di laporan.
Port publiknya tetap dinilai otomatis bila `ip_publik` diisi.
