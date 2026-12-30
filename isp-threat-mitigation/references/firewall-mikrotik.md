# Firewall MikroTik: menutup akses manajemen

Semua objek memakai awalan `MIT-` agar mudah dicabut. Salin bukti lebih dulu
(`deteksi-kompromi.md`). Bila ada tanda penyusupan, jangan lanjut.

## 0. Persiapan

Tanyakan dan isi, jangan menebak:

- blok manajemen/VPN, **termasuk alamat asal sesi agent dan operator saat ini**
  (`/user active print`);
- IP server billing dan NMS yang memakai API, SSH, atau SNMP;
- alamat peer BGP, antarmuka eksternal, prefix IPv6 manajemen;
- apakah router melayani hotspot, VPN, atau RADIUS incoming (CoA).

```
/export file=MIT-sebelum
/system backup save name=MIT-sebelum
```

Unduh ke luar router. Bila operator di terminal, aktifkan Safe Mode (Ctrl+X).

## 1. Daftar alamat

```
/interface list add name=MIT-EXTERNAL
/interface list member add list=MIT-EXTERNAL interface=<antarmuka-upstream>

/ip firewall address-list
add list=MIT-MGMT address=<blok manajemen/VPN>
add list=MIT-MGMT address=<IP server billing>
add list=MIT-NMS address=<IP NMS>
add list=MIT-BGP address=<alamat tiap peer>
```

Bila `HARDEN-MGMT` atau `EXTERNAL` dari `isp-member-hardening` sudah ada, pakai
daftar itu.

## 2. Penjaga rollback

Tulis pembatalan sebagai script, lalu jadwalkan 10 menit dari jam router
(`/system clock print`):

```
/system script add name=MIT-undo source={
    /ip firewall filter remove [find comment~"^MIT-"]
    /ipv6 firewall filter remove [find comment~"^MIT-"]
    /ip service set ssh address=<nilai lama>
    /ip service set winbox address=<nilai lama>
}
/system scheduler add name=MIT-rollback start-date=<tanggal router> \
    start-time=<jam router + 10 menit> interval=0 on-event=MIT-undo
```

Tambahkan pembatalan untuk **setiap** nilai lain yang diubah di bagian 3. Bila
paket IPv6 tidak aktif (umum di v6), hapus baris IPv6. Uji di lab: jalankan
`/system script run MIT-undo` dan pastikan nilai lama kembali.

Setelah verifikasi lolos:

```
/system scheduler remove [find name=MIT-rollback]
/system script remove [find name=MIT-undo]
```

## 3. Batasi layanan

```
/ip service disable telnet,ftp
/ip service set ssh address=<blok manajemen>
/ip service set winbox address=<blok manajemen>
/ip service set api,api-ssl address=<IP billing>
/ip service set www,www-ssl address=<blok manajemen>
/tool bandwidth-server set enabled=no
/ip socks set enabled=no
/ip proxy set enabled=no
```

API yang dipakai billing dibatasi, bukan dimatikan. `www` yang tidak dipakai
sebaiknya dimatikan. Cek dulu ketergantungan hotspot, REST API, dan User
Manager. Socks atau proxy yang aktif tanpa ada yang mengenali adalah tanda
penyusupan: catat, jangan langsung matikan.

SNMP: buat community baru dengan `addresses=<IP NMS>/32`, pindahkan NMS,
baru nonaktifkan `public`.

## 4. Firewall IPv4, tahap A: port manajemen

Aturan ini hanya menyentuh port manajemen, jadi risikonya jauh lebih kecil
daripada menutup seluruh chain input. Berlaku juga untuk akses dari jaringan
pelanggan.

```
/ip firewall filter
add chain=input protocol=tcp dst-port=21,22,23,80,443,2000,8291,8728,8729 \
    src-address-list=!MIT-MGMT action=passthrough comment="MIT-A1 port manajemen"
add chain=input protocol=udp dst-port=161 \
    src-address-list=!MIT-NMS action=passthrough comment="MIT-A2 snmp"
add chain=input protocol=tcp dst-port=179 \
    src-address-list=!MIT-BGP action=passthrough comment="MIT-A3 bgp"
```

- Keluarkan 80/443 bila router melayani hotspot, SSTP, atau portal.
- Sesuaikan bila nomor port layanan pernah diubah.
- `MIT-A3` hanya bila daftar peer lengkap; peer yang terlewat akan putus.
- `add` menaruh aturan di paling bawah. Pindahkan ke atas aturan `accept` yang
  lebih longgar: lihat `/ip firewall filter print`, lalu
  `/ip firewall filter move [find comment~"^MIT-A"] destination=<nomor>`.

Amati counter. Tambahkan `log=yes log-prefix=MIT-A` sebentar untuk melihat
sumbernya. Bila tidak ada sumber sah yang tertangkap:

```
/ip firewall filter set [find comment~"^MIT-A"] action=drop
```

Buka sesi manajemen **baru** sebelum mencabut penjaga rollback. Sesi lama yang
masih hidup tidak membuktikan apa pun.

## 5. Tahap B: tutup sisanya dari eksternal

Kerjakan terpisah, di jendela pemeliharaan.

```
/ip firewall filter
add chain=input connection-state=established,related,untracked action=accept comment="MIT-B1"
add chain=input connection-state=invalid action=drop comment="MIT-B2"
add chain=input src-address-list=MIT-MGMT action=accept comment="MIT-B3 manajemen"
add chain=input protocol=tcp dst-port=179 src-address-list=MIT-BGP action=accept comment="MIT-B4 bgp"
add chain=input protocol=icmp limit=50,100:packet action=accept comment="MIT-B5 icmp"
add chain=input in-interface-list=MIT-EXTERNAL action=passthrough comment="MIT-B9 sisa eksternal"
```

Sebelum `MIT-B9` menjadi `drop`, tambahkan `accept` untuk protokol yang memang
datang dari eksternal: BFD, OSPF, GRE/IPsec/WireGuard, L2TP. Urutan akhir:
`MIT-A*` di atas, lalu `MIT-B1` sampai `MIT-B9`.

## 6. IPv6

Wajib bila router punya alamat IPv6 publik.

```
/ipv6 firewall address-list add list=MIT-MGMT6 address=<prefix manajemen IPv6>
/ipv6 firewall filter
add chain=input protocol=tcp dst-port=21,22,23,80,443,2000,8291,8728,8729 \
    src-address-list=!MIT-MGMT6 action=passthrough comment="MIT-A6 manajemen"
```

Pindahkan ke atas aturan `accept` yang lebih longgar, amati counter, lalu:

```
/ipv6 firewall filter set [find comment~"^MIT-A6"] action=drop
```

Jangan memblokir ICMPv6: neighbor discovery bergantung padanya. Bila tidak ada
manajemen lewat IPv6, hilangkan `src-address-list` sehingga semua sumber kena.

## 7. CPE dan perangkat di belakang router

Mode hitung dulu. Kecualikan ACS dan pelanggan yang memang menjalankan server.

```
/ip firewall address-list add list=MIT-ACS address=<IP ACS>
/ip firewall filter
add chain=forward in-interface-list=MIT-EXTERNAL protocol=tcp \
    dst-port=23,2323,7547,8291,8728,8729 src-address-list=!MIT-ACS \
    action=passthrough comment="MIT-C1 manajemen CPE"
```

Aturan harus di atas FastTrack dan `accept` yang lebih umum. Tinjau `dstnat`
yang membuka OLT, NVR, atau panel.

## 8. Log ke luar router

```
/system logging action add name=MITsyslog target=remote remote=<IP syslog>
/system logging add topics=account action=MITsyslog
/system logging add topics=system action=MITsyslog
/system logging add topics=critical action=MITsyslog
```

Kirim lewat jaringan manajemen. Buat alarm untuk login admin dari alamat asing,
user baru, dan perubahan konfigurasi di luar jadwal.

## 9. Verifikasi

1. Sesi Winbox/SSH baru dari jaringan manajemen berhasil.
2. Billing dan NMS masih terhubung.
3. BGP, OSPF, dan jumlah PPPoE aktif sama dengan sebelum perubahan.
4. `cek_port_publik.py` dari luar **dan** dari jaringan pelanggan bersih.
5. Penjaga rollback dicabut dan perubahan dicatat.
