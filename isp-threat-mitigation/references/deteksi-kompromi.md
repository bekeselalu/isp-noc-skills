# Amankan bukti dan periksa penyusupan

## 1. Salin bukti (sebelum mengubah apa pun)

```
/log print file=bukti-log
/export file=bukti-config
/system sup-output name=bukti-supout
```

Unduh ke komputer yang bersih, hitung `sha256sum`, catat waktu, perangkat, dan
siapa yang mengambil. Log di memori hilang saat reboot, jadi jangan reboot
lebih dulu. Berkas ini bisa memuat rahasia dan data pelanggan: simpan terbatas,
jangan dikirim lewat aplikasi pesan.

## 2. Periksa (baca-saja)

```
/system device-mode print
/user print detail
/user active print
/user ssh-keys print
/user group print
/system script print detail
/system scheduler print detail
/file print
/ip service print detail
/ip socks print
/ip proxy print
/ip dns print
/ip dns static print
/ip firewall nat print
/ip firewall connection print where src-address~"<IP router>"
/interface print
/ppp secret print
/radius print
/tool netwatch print
/tool sniffer print
/system logging print
/system history print
/log print where topics~"critical"
```

Ada perintah yang tidak tersedia di v6; lewati dan catat. Samarkan rahasia
dari keluaran `ppp secret` dan `radius`.

| Tanda | Arti |
| --- | --- |
| `flagged: yes` di device-mode | RouterOS menemukan konfigurasi mencurigakan. Jangan hapus tandanya sebelum analisis selesai |
| User tak dikenal, khususnya `ops` | Indikator CERT Polska |
| Log `login failure for user -2 from <ip> via ssh` | Indikator CERT Polska |
| Log `user <nama> added by ssh:-2@<ip>` | Indikator CERT Polska |
| `82.192.72.4`, `103.102.31.18` di log | Sumber serangan menurut CERT Polska |
| Script/scheduler berisi `fetch` atau `import` | Bisa persistensi; konfirmasi pemiliknya |
| Socks, proxy, tunnel, atau sniffer aktif tanpa pemilik | Router dipakai sebagai perantara atau penyadap |
| DNS, NAT, atau RADIUS berubah | Trafik atau kredensial bisa dialihkan |
| Log kosong tanpa alasan | Jejak mungkin dihapus |

Sumber: <https://cert.pl/en/posts/2026/09/vulnerabilities-in-mikrotik-routeros-actively-exploited/>
(September 2026). IP penyerang berganti; **ketiadaan tanda ini bukan bukti
bersih**. Perangkat yang terbuka ke internet saat rentan dan hasilnya meragukan
diperlakukan sebagai disusupi.

Analisis offline:

```
python3 scripts/audit_export_mikrotik.py --export bukti-config.rsc \
    --log bukti-log.txt --user daftar-user.txt
```

`/export` tidak memuat daftar user, karena itu simpan keluaran `/user print`
terpisah.

Server Linux: akun dan `authorized_keys` baru, `crontab -l` tiap user,
`/etc/cron*`, `systemctl list-timers`, `ss -tpn`, berkas web yang baru berubah.

## 3. Bila disusupi

1. Beri tahu operator. Usulkan isolasi beserta dampaknya; operator memutuskan.
   Jangan reset, hapus, atau pasang ulang dulu.
2. Lengkapi bukti.
3. Susun laporan awal (`pelaporan-insiden.md`) tanpa menunggu analisis selesai.
4. Periksa perangkat lain yang memakai kredensial sama atau terjangkau darinya.
5. Pulihkan dengan pasang bersih (Netinstall untuk MikroTik) ke versi yang
   sudah diperbaiki. Bangun konfigurasi dari export tepercaya yang dibaca baris
   per baris. **Jangan memulihkan `.backup` dari perangkat yang dicurigai.**
6. Ganti semua rahasia yang pernah ada di perangkat: password, kunci SSH,
   RADIUS secret, SNMP, API, sertifikat, PPP, VPN, BGP MD5. Koordinasikan BGP
   MD5 dengan peer agar sesi tidak putus.
7. Batasi akses, pasang kembali, pantau ketat.
