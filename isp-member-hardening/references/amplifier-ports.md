# Port amplifier dan port manajemen yang diperiksa (P1, P4)

Amplifier adalah layanan UDP yang membalas jauh lebih besar dari
permintaannya. Penyerang mengirim permintaan dengan alamat sumber korban
(spoofing), dan balasannya membanjiri korban. Menutup amplifier dan
menerapkan anti-spoofing saling melengkapi.

## UDP: layanan amplifier

| Port | Layanan | Sikap bawaan ke arah pelanggan |
| --- | --- | --- |
| 19 | Chargen | Blokir |
| 53 | DNS (open resolver) | Blokir hanya dengan persetujuan + pengecualian server DNS pelanggan |
| 69 | TFTP | Blokir |
| 111 | Portmapper | Blokir |
| 123 | NTP (monlist) | Jangan blokir bawaan; perbaiki di perangkatnya |
| 137–139 | NetBIOS | Blokir |
| 161 | SNMP | Blokir |
| 389 | CLDAP | Blokir |
| 1900 | SSDP/UPnP | Blokir |
| 3702 | WS-Discovery | Blokir |
| 5353 | mDNS | Blokir |
| 11211 | Memcached | Blokir |

Perbaikan terbaik selalu di perangkatnya: matikan layanan atau batasi ke
jaringan lokal. Blokir di tepi jaringan adalah jaring pengaman untuk CPE yang
tidak bisa dikelola.

## TCP: port manajemen yang tidak boleh terbuka ke internet

| Port | Layanan |
| --- | --- |
| 21 | FTP |
| 22 | SSH (boleh bila dibatasi alamat sumber) |
| 23, 2323 | Telnet |
| 80, 443, 8080 | Antarmuka web manajemen perangkat |
| 7547 | TR-069/CWMP (hanya dari ACS operator) |
| 8291 | Winbox |
| 8728, 8729 | API RouterOS |

## Cara memeriksa dari luar

`scripts/scan_amplifiers.py` memindai prefix sendiri untuk port di atas.
Jalankan dari host di luar jaringan operator.

Sumber data lain yang layak diusulkan ke operator: laporan jaringan harian
dari Shadowserver untuk ASN dan prefix sendiri. Pendaftarannya dilakukan
operator.

## CPE pelanggan

- CPE yang dikelola operator (lewat ACS/TR-069): perbaiki konfigurasi bawaan
  dan dorong ke perangkat. Matikan manajemen dari WAN, UPnP dari WAN, dan DNS
  proxy yang menjawab dari WAN.
- CPE milik pelanggan: jangan diubah. Lindungi dari tepi dan beri tahu
  pelanggan lewat kanal resmi operator.
- Pelanggan di balik CGNAT tidak terjangkau dari internet, jadi prioritaskan
  pelanggan ber-IP publik.
