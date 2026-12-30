# Server Linux: billing, portal, DNS, RADIUS, monitoring

## Audit baca-saja

```
cat /etc/os-release; uname -r
ss -tulpn
sudo nft list ruleset
sudo iptables -S; sudo ip6tables -S
docker ps --format '{{.Names}} {{.Image}} {{.Ports}}'
last -a | head -20
sudo sshd -T | grep -Ei 'permitrootlogin|passwordauthentication'
apt list --upgradable        # Debian/Ubuntu
dnf updateinfo list security # RHEL dan turunannya
```

Nomor versi paket bisa menyesatkan: distro sering menambal CVE tanpa menaikkan
versi utama. Cocokkan dengan advisory distronya. Periksa juga image container;
menambal host tidak menambal isi container.

## Membatasi akses

- Basis data, Redis, dan panel internal: ikat ke `127.0.0.1` atau IP
  manajemen, bukan hanya difilter.
- **Port yang dipublikasikan Docker umumnya melewati aturan UFW.** Pakai
  `127.0.0.1:5432:5432` pada `ports`, lalu uji dari luar.
- Panel admin di belakang VPN dan MFA. Portal pelanggan boleh publik.

Contoh UFW. Urutannya penting: izinkan SSH dari manajemen sebelum `enable`.

```
sudo ufw allow from <blok manajemen> to any port 22 proto tcp
sudo ufw allow 443/tcp
sudo ufw default deny incoming
sudo ufw show added
echo "ufw disable" | sudo at now + 10 minutes   # penjaga rollback, butuh paket at
sudo ufw enable
```

Buka sesi SSH baru, cek layanan, lalu `sudo atq` dan `sudo atrm <nomor>`.
Sebutkan port lain yang dipakai (RADIUS 1812/1813 UDP dari NAS, DNS 53) sebelum
mengaktifkan. Bila server sudah memakai nftables atau firewalld, jangan
menumpuk UFW di atasnya.

## Ransomware

- Satu salinan backup offline atau tidak bisa diubah, dengan kredensial
  terpisah dari server produksi.
- Catat tanggal **uji restore** terakhir. Backup yang belum pernah diuji
  dianggap belum ada.
