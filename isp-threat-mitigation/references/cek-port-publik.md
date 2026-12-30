# Cek port yang terbuka ke publik

Periksa dari tiga sudut, karena hasilnya bisa berbeda.

## 1. Dari luar jaringan (pandangan penyerang)

Jalankan dari VPS atau koneksi lain di luar jaringan operator:

```
python3 scripts/cek_port_publik.py --target-file target.txt \
    --saya-pemilik-target --izin izin.txt --out hasil.json
```

`target.txt`: satu IP atau CIDR milik sendiri per baris. Utamakan IP router,
OLT, server, dan panel. `izin.txt`: port yang memang harus publik, misalnya
`203.0.113.10:443`.

Kode keluar: 0 sesuai izin, 1 ada port tak diizinkan, 2 salah pemakaian.

Batasnya:
- hanya TCP. Untuk UDP (DNS, SNMP, NTP, SSDP) pakai
  `scan_amplifiers.py` dari skill `isp-member-hardening`, atau
  `nmap -sU -p 53,123,161,1900 <IP sendiri>`;
- layanan di port tidak lazim terlewat. Untuk IP infrastruktur, jalankan juga
  `nmap -Pn -p- <IP sendiri>`;
- port tertutup dari satu lokasi belum tentu tertutup dari lokasi lain.

Port 179 yang terjawab dari luar juga temuan: BGP cukup menerima alamat peer.

## 2. Dari jaringan pelanggan

Ulangi dari satu koneksi pelanggan ke IP gateway dan loopback router.
Pelanggan atau CPE terinfeksi adalah jalur masuk yang sering terlupa.
Untuk alamat privat tambahkan `--izinkan-privat`.

## 3. Dari perangkatnya

MikroTik:

```
/ip service print detail
/ip firewall filter print stats where chain=input
/ipv6 firewall filter print stats where chain=input
/ip firewall nat print where chain=dstnat
/ip dns print
/snmp print
/snmp community print
/tool bandwidth-server print
/tool mac-server mac-winbox print
```

`dstnat` penting: port yang diteruskan ke OLT, NVR, atau server internal tetap
publik walaupun chain input sudah rapat. IPv6 punya firewall sendiri; aturan
IPv4 tidak melindunginya.

Server Linux: `ss -tulpn`. Alamat `0.0.0.0`, `*`, atau `[::]` berarti
mendengarkan di semua antarmuka.

## Cara membaca hasil

| Port | Layanan | Sikap |
| --- | --- | --- |
| 21, 23, 2323 | FTP, Telnet | Matikan |
| 22 | SSH | Hanya jaringan manajemen/VPN |
| 80, 443, 8080, 8443 | Web/panel | Publik hanya bila memang portal pelanggan; panel admin tidak |
| 179 | BGP | Hanya alamat peer |
| 2000 | Bandwidth test | Matikan |
| 3306, 5432, 6379, 27017, 9200 | Basis data | Tidak pernah publik |
| 3389, 5900 | RDP, VNC | Hanya lewat VPN |
| 7547 | TR-069 | Hanya dari ACS |
| 8291, 8728, 8729 | Winbox, API | Hanya manajemen dan server billing |
| 1080, 3128, 4145 | SOCKS/proxy | Bila tidak dikenal, curigai penyusupan |

Mengganti nomor port bukan pengamanan.
