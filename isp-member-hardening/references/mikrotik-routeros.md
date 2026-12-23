# MikroTik RouterOS: audit dan perbaikan

Berlaku untuk RouterOS v6 dan v7. Bila sintaks berbeda, keduanya ditulis.
Semua aturan dan daftar yang dibuat skill ini diberi awalan `HARDEN-` di
komentar atau nama, supaya mudah ditemukan dan dicabut.

## Daftar isi

1. Audit baca-saja
2. Backup dan penjaga rollback
3. Daftar antarmuka dan alamat yang dipakai
4. Layanan (P1, P4)
5. Akun (P2)
6. Anti-spoofing (R1)
7. Blokir port amplifier ke arah pelanggan (P4)
8. Chain input / proteksi control-plane (D3)
9. Firmware (P3)
10. Backup rutin (P5)

## 1. Audit baca-saja

Jalankan semuanya, simpan keluarannya sebagai bukti.

```
/system resource print
/system routerboard print
/ip service print
/ip dns print
/ip settings print
/ip proxy print
/ip socks print
/ip upnp print
/ip cloud print
/ip ssh print
/snmp print
/snmp community print
/tool bandwidth-server print
/tool mac-server print
/tool mac-server mac-winbox print
/tool mac-server ping print
/ip neighbor discovery-settings print
/user print
/user group print
/interface list print
/interface list member print
/ip firewall filter print where chain=input
/ip firewall filter print where action=fasttrack-connection
/ip firewall raw print
/ip firewall address-list print where list~"HARDEN"
/ip traffic-flow print
/system scheduler print
/system script print
```

NTP server: `/system ntp server print` (di v6 hanya ada bila paket `ntp`
terpasang).

Cara membaca hasil:

| Yang dilihat | Temuan bila |
| --- | --- |
| `/ip service` | telnet, ftp, www, api, api-ssl aktif tanpa `address=`; ssh/winbox tanpa `address=` |
| `/ip dns` | `allow-remote-requests=yes` dan tidak ada aturan input yang menolak port 53 dari antarmuka eksternal |
| `/ip settings` | `rp-filter=no` di router akses/BRAS |
| `/ip proxy`, `/ip socks`, `/ip upnp` | `enabled=yes` tanpa alasan operasional |
| `/snmp community` | community `public` atau `addresses=0.0.0.0/0` |
| `/tool bandwidth-server` | `enabled=yes` |
| `/tool mac-server` | `allowed-interface-list=all` |
| `/user` | akun `admin` bawaan, akun bersama, akun tanpa `address=` |
| chain input | tidak ada aturan drop untuk lalu lintas dari antarmuka eksternal |
| `/system scheduler`, `/system script` | entri yang tidak dikenali operator. Ini tanda kompromi: hentikan hardening, laporkan, perlakukan sebagai insiden |

## 2. Backup dan penjaga rollback

Sebelum perubahan apa pun:

```
/export file=pre-harden-YYYYMMDD
/system backup save name=pre-harden-YYYYMMDD
```

Unduh kedua berkas ke luar perangkat.

Penjaga rollback: scheduler sekali-jalan yang membatalkan perubahan bila
agent terkunci dari perangkat. Baca jam perangkat (`/system clock print`),
lalu pasang scheduler dengan `start-time` 10 menit dari jam itu dan
`interval=0` (jalan satu kali pada waktu mulainya):

```
/system scheduler add name=harden-rollback start-date=<tanggal perangkat> \
    start-time=<jam perangkat + 10 menit> interval=0 \
    on-event="<perintah rollback untuk langkah ini>"
```

Setelah verifikasi lolos:

```
/system scheduler remove [find name=harden-rollback]
```

Aturan pakainya:

- Isi `on-event` adalah kebalikan persis dari perubahan yang akan dibuat,
  misalnya `/ip settings set rp-filter=no` atau
  `/ip firewall raw remove [find comment~"HARDEN-R1"]`.
- Pasang penjaga sebelum perubahan, bukan sesudahnya.
- Uji mekanisme ini sekali di router lab sebelum dipakai di produksi.
- Bila operator bekerja interaktif lewat terminal, Safe Mode (Ctrl+X) adalah
  alternatif yang setara.

## 3. Daftar antarmuka dan alamat yang dipakai

Aturan di bawah bergantung pada daftar ini. Isinya diambil dari inventaris.

```
/interface list add name=EXTERNAL comment="HARDEN upstream, IX, peering"
/interface list add name=MGMT comment="HARDEN jaringan manajemen"
/interface list member add list=EXTERNAL interface=<antarmuka-upstream>
/interface list member add list=EXTERNAL interface=<antarmuka-IX>
/interface list member add list=MGMT interface=<antarmuka-manajemen>

/ip firewall address-list
add list=HARDEN-MGMT address=<blok manajemen/VPN>
add list=HARDEN-ALLOWED-SRC address=<prefix publik sendiri>
add list=HARDEN-ALLOWED-SRC address=<prefix pelanggan ber-AS sendiri>
add list=HARDEN-ALLOWED-SRC address=<pool CGNAT/privat pelanggan, mis. 100.64.0.0/10>
add list=HARDEN-ALLOWED-SRC address=<blok infrastruktur/loopback/link>
add list=HARDEN-CUST-PUBLIC address=<blok IP publik pelanggan>
add list=HARDEN-BGP-PEERS address=<alamat tiap peer BGP>
```

`HARDEN-ALLOWED-SRC` harus memuat alamat sumber sebelum NAT. Bila pelanggan
di-NAT di router yang sama, sumber paketnya masih alamat privat ketika aturan
anti-spoofing memeriksanya.

## 4. Layanan (P1, P4)

Tanyakan dulu layanan mana yang dipakai. Sistem billing dan RADIUS sering
memakai API; mematikannya akan memutus billing. Layanan yang dipakai dibatasi
alamat sumbernya, bukan dimatikan.

Kelas rendah (bila terbukti tidak dipakai):

```
/ip proxy set enabled=no
/ip socks set enabled=no
/ip upnp set enabled=no
/tool bandwidth-server set enabled=no
/tool mac-server set allowed-interface-list=none
/tool mac-server ping set enabled=no
/ip cloud set ddns-enabled=no
```

Kelas sedang:

```
/ip service disable telnet,ftp,www
/ip service set ssh address=<blok manajemen>
/ip service set winbox address=<blok manajemen>
/ip service set api address=<IP server billing/NMS>
/ip service set api-ssl address=<IP server billing/NMS>
/tool mac-server mac-winbox set allowed-interface-list=MGMT
/ip neighbor discovery-settings set discover-interface-list=MGMT
/ip ssh set strong-crypto=yes
/ip settings set tcp-syncookies=yes
```

Layanan yang tidak dipakai sama sekali: `/ip service disable api,api-ssl`.

DNS:

- Router bukan resolver pelanggan: `/ip dns set allow-remote-requests=no`.
- Router adalah resolver pelanggan: biarkan aktif, tolak permintaan dari
  antarmuka eksternal lewat chain input (bagian 8).

SNMP:

```
/snmp community set [find name=public] addresses=<IP NMS>/32
```

Lebih baik lagi: buat community baru dengan nama tidak umum, batasi
`addresses`, lalu nonaktifkan `public`. Bila SNMP tidak dipakai:
`/snmp set enabled=no`.

NTP server (bila router tidak melayani NTP ke pelanggan):

```
/system ntp server set enabled=no
```

Rollback bagian ini: kembalikan nilai tiap properti sesuai keluaran audit.

## 5. Akun (P2)

- Tidak ada akun `admin` bawaan atau akun bersama. Tiap orang dan tiap sistem
  (billing, NMS, agent) punya akun sendiri dengan grup sesuai kebutuhan.
- Akun agent cukup `read` untuk audit; hak tulis dipakai saat eksekusi saja.
- Batasi sumber login: `/user set <nama> address=<blok manajemen>`.
- Jangan menghapus akun tanpa persetujuan operator. Nonaktifkan dulu
  (`/user disable <nama>`), amati, baru hapus.
- MFA diterapkan di VPN dan bastion di depan router, bukan di RouterOS.

## 6. Anti-spoofing (R1)

Kelas tinggi. Pilih metode menurut peran router.

### 6a. Router akses / BRAS dengan routing simetris

```
/ip settings set rp-filter=strict
```

Jangan pakai `strict` bila router memakai lebih dari satu routing table,
policy routing, multi-WAN, VRRP, atau routing asimetris. Dokumentasi MikroTik
menyatakan mode strict tidak bekerja dengan routing table dan menyarankan
`loose` untuk kondisi itu. Rollback: `/ip settings set rp-filter=no`.

### 6b. Router border atau routing asimetris: filter berbasis daftar

`rp-filter=loose` hanya memeriksa apakah ada rute ke alamat sumber. Laporan
pengguna menyebut rute default ikut dihitung, sehingga di router yang punya
rute default efeknya kecil. Karena itu pakai filter eksplisit.

Langkah 1, mode hitung. Paket dari sisi dalam yang alamat sumbernya bukan
milik jaringan:

```
/ip firewall raw add chain=prerouting in-interface-list=!EXTERNAL \
    src-address-list=!HARDEN-ALLOWED-SRC action=passthrough \
    comment="HARDEN-R1 hitung spoof keluar"
```

Amati counter minimal 24 jam, dan catat sumber yang kena dengan aturan `log`
sementara bila perlu. Yang sering terlewat di daftar: blok link
point-to-point, loopback, pool baru, prefix pelanggan transit, alamat
`0.0.0.0` dari DHCP. Lengkapi `HARDEN-ALLOWED-SRC` sampai yang tersisa di
counter memang paket palsu.

Langkah 2, ubah menjadi drop:

```
/ip firewall raw set [find comment="HARDEN-R1 hitung spoof keluar"] action=drop
```

Rollback: `/ip firewall raw remove [find comment~"HARDEN-R1"]`.

### 6c. Arah masuk: bogon dari eksternal

```
/ip firewall address-list
add list=HARDEN-BOGON address=0.0.0.0/8
add list=HARDEN-BOGON address=10.0.0.0/8
add list=HARDEN-BOGON address=100.64.0.0/10
add list=HARDEN-BOGON address=127.0.0.0/8
add list=HARDEN-BOGON address=169.254.0.0/16
add list=HARDEN-BOGON address=172.16.0.0/12
add list=HARDEN-BOGON address=192.0.2.0/24
add list=HARDEN-BOGON address=192.168.0.0/16
add list=HARDEN-BOGON address=198.18.0.0/15
add list=HARDEN-BOGON address=198.51.100.0/24
add list=HARDEN-BOGON address=203.0.113.0/24
add list=HARDEN-BOGON address=224.0.0.0/3

/ip firewall raw add chain=prerouting in-interface-list=EXTERNAL \
    src-address-list=HARDEN-BOGON action=passthrough \
    comment="HARDEN-R1 hitung bogon masuk"
```

Sebelum diubah ke `drop`, pastikan alamat link ke upstream, IX, dan peer BGP
tidak termasuk bogon. Bila link memakai alamat privat, tambahkan aturan
`accept` untuk alamat peer di atas aturan ini; tanpa itu sesi BGP putus.

### Catatan FastTrack

Paket dari koneksi yang sudah di-FastTrack melewati sebagian besar pemrosesan
firewall. Setelah aturan dipasang, pastikan counter-nya bertambah saat diuji.
Bila tidak, periksa urutan aturan dan aturan fasttrack.

### Verifikasi R1

Dari jaringan pelanggan, jalankan klien uji spoofing (misalnya CAIDA
Spoofer) atau kirim paket uji ber-sumber palsu ke host uji milik sendiri di
luar jaringan. Paket tidak boleh sampai.

## 7. Blokir port amplifier ke arah pelanggan (P4)

Kelas sedang, dan keputusan kebijakan: aturan ini memengaruhi pelanggan
ber-IP publik. Minta operator menyetujui daftar port dan daftar pengecualian
(pelanggan yang memang menjalankan server). Daftar port dan alasannya ada di
`references/amplifier-ports.md`.

Masuk dari internet ke pelanggan, mode hitung dulu:

```
/ip firewall raw add chain=prerouting in-interface-list=EXTERNAL protocol=udp \
    dst-address-list=HARDEN-CUST-PUBLIC \
    dst-port=19,111,137-139,161,389,1900,3702,5353,11211 \
    action=passthrough comment="HARDEN-P4 hitung amplifier masuk"
```

Balasan amplifier dari pelanggan ke luar (menghentikan pelanggan menjadi
reflektor walau permintaannya datang lewat jalur lain):

```
/ip firewall raw add chain=prerouting in-interface-list=!EXTERNAL protocol=udp \
    src-port=19,389,1900,3702,11211 \
    action=passthrough comment="HARDEN-P4 hitung amplifier keluar"
```

DNS (UDP 53) ke pelanggan diblokir hanya bila operator setuju dan pelanggan
yang menjalankan DNS sendiri dikecualikan lewat address-list. NTP (UDP 123)
tidak diblokir secara default karena berisiko mengganggu sinkronisasi waktu
pelanggan.

Pengecualian: buat `HARDEN-P4-EXEMPT`, lalu tambahkan
`dst-address-list=!HARDEN-P4-EXEMPT` sebagai aturan `accept` di atasnya atau
keluarkan alamat itu dari `HARDEN-CUST-PUBLIC`.

Setelah counter ditinjau: ubah `action=drop`.
Rollback: `/ip firewall raw remove [find comment~"HARDEN-P4"]`.

## 8. Chain input / proteksi control-plane (D3)

Kelas tinggi; salah urutan bisa mengunci akses. Wajib penjaga rollback.
Sesuaikan dengan protokol yang berjalan di router (OSPF, LDP, BFD, RADIUS,
L2TP, dan lain-lain) sebelum aturan drop dipasang.

```
/ip firewall filter
add chain=input connection-state=established,related action=accept comment="HARDEN-D3 01"
add chain=input connection-state=invalid action=drop comment="HARDEN-D3 02"
add chain=input src-address-list=HARDEN-MGMT action=accept comment="HARDEN-D3 03 manajemen"
add chain=input protocol=tcp dst-port=179 src-address-list=HARDEN-BGP-PEERS action=accept comment="HARDEN-D3 04 bgp"
add chain=input protocol=icmp limit=50,100:packet action=accept comment="HARDEN-D3 05 icmp"
add chain=input in-interface-list=EXTERNAL action=passthrough comment="HARDEN-D3 99 hitung drop eksternal"
```

Aturan terakhir sengaja hanya berlaku untuk antarmuka eksternal agar layanan
ke sisi dalam (DNS resolver, PPPoE, DHCP, RADIUS) tidak ikut terputus.
Pastikan aturan ini berada di atas aturan `accept` lama yang lebih longgar.
Tinjau counter dan log aturan 99; bila yang tersisa memang lalu lintas tak
diundang, ubah ke `drop`.

Rollback: `/ip firewall filter remove [find comment~"HARDEN-D3"]`.

## 9. Firmware (P3)

- Catat versi dari `/system resource print` dan `/system routerboard print`.
- Bandingkan dengan rilis long-term/stable terbaru di situs MikroTik. Ini
  perlu dicek langsung saat audit; jangan mengandalkan ingatan.
- Upgrade adalah kelas tinggi: butuh jendela pemeliharaan, backup, dan
  rencana kembali ke versi lama. Upgrade RouterOS dulu, firmware RouterBOARD
  sesudahnya. Jangan mengupgrade semua router dalam satu malam.

## 10. Backup rutin (P5)

Periksa apakah ada scheduler backup dan ke mana berkasnya dikirim. Minimal:
export harian tersimpan di luar perangkat, satu salinan offline, dan catatan
uji restore terakhir. Bila belum ada, usulkan ke operator; tujuan
penyimpanan dan kredensialnya ditentukan operator.
