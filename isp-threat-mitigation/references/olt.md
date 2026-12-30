# OLT: ZTE, FiberHome, Huawei, C-Data, BDCOM, Global, HSGQ, Hioso, ZIMMLINK, V-SOL

OLT sering memakai Telnet, community `public`, dan password pabrik. Sebagian
merek tidak lagi menerima perbaikan, jadi **pertahanan utamanya adalah jaringan
manajemen yang terisolasi**, bukan konfigurasi OLT saja.

## Tingkat dukungan

| Merek | Perintah baca | Dasar |
| --- | --- | --- |
| ZTE C300/C320 | `show version-running`, `show card`, `show running-config` | Manual |
| Huawei MA5608T/MA5800 | `display version`, `display patch all`, `display sysman service state`, `display current-configuration` | Contoh lapangan |
| BDCOM P3310/GP3600 | `show version`, `show aaa users`, `show running-config` | Manual |
| V-SOL V1600 | `show version`, `show running-config` | Manual |
| FiberHome AN5516 | `show version`, `show running-config` | Manual |
| Hioso HA7302/HA7304 | `show version`, `show running-config` | Dokumentasi komunitas |
| HSGQ EPON | `show user`; lainnya belum terverifikasi | Manual sebagian |
| C-Data | Belum terverifikasi | Pakai `?` di CLI |
| Global, ZIMMLINK | Belum ada dokumentasi yang bisa diandalkan | Pakai `?` di CLI |

Untuk yang belum terverifikasi: ketik `?` di CLI, cari perintah tampil versi dan
konfigurasi, atau unduh backup dari web. **Jangan menebak perintah konfigurasi**
dan jangan menganggap dua merek sama hanya karena tampilannya mirip. Sebagian
OLT adalah hasil produksi pihak lain; tanyakan pabrikan aslinya ke penjual.

Sumber tiap merek ada di `data/olt.json`. Perintah bisa berbeda antar firmware.

## 1. Kumpulkan (baca-saja)

Login dilakukan operator, atau agent dengan akun baca bila OLT mendukungnya.
Simpan sesi terminal ke:

```
bukti/<nama OLT di inventaris>/olt-versi.txt
bukti/<nama OLT di inventaris>/olt-config.txt
```

Isi kolom `vendor` dan `model` di inventaris (`zte`, `fiberhome`, `huawei`,
`cdata`, `bdcom`, `global`, `hsgq`, `hioso`, `zimmlink`, `vsol`). Konfigurasi
OLT bisa memuat password dan data pelanggan: simpan terbatas.

`rekap_jaringan.py` membacanya otomatis. Untuk satu OLT:

```
python3 scripts/audit_olt.py --vendor zte --model C320 \
    --versi olt-versi.txt --config olt-config.txt
```

## 2. Celah yang sudah dipublikasikan

| Merek | Temuan | Sikap |
| --- | --- | --- |
| C-Data | Akun Telnet tersembunyi dan kebocoran kredensial; layanan terjangkau dari WAN **dan sisi ONT**. FD1104B dan FD1108SN terbukti, puluhan model lain diduga | Anggap tidak bisa diamankan dari dalam; isolasi |
| V-SOL | Akun tersembunyi di beberapa firmware V1600D/V1600G | Tanya firmware perbaikan; isolasi |
| Huawei | CVE-2020-9067, eksekusi kode jarak jauh di MA5600T, MA5800, EA5800 versi tertentu | Cek `display patch all` ke vendor |
| ZTE | CVE-2022-39070, kontrol akses pada C300M/C350M | Perbarui; batasi akses |
| FiberHome, BDCOM, HSGQ, Hioso, Global, ZIMMLINK | Belum ditemukan saat penyusunan | **Bukan berarti aman** |

Temuan C-Data dan V-SOL dipublikasikan peneliti tahun 2020 tanpa menghubungi
vendor. Status perbaikannya perlu ditanyakan ke vendor.

## 3. Lindungi dari jaringan (berlaku untuk semua merek)

1. VLAN manajemen OLT tersendiri, tanpa pelanggan di dalamnya.
2. Pastikan VLAN itu tidak dibawa ke ONT.
3. Tutup di router. Mode hitung dulu, dengan penjaga rollback
   (`firewall-mikrotik.md`):

```
/ip firewall address-list add list=MIT-OLT address=<subnet manajemen OLT>
/ip firewall filter
add chain=forward dst-address-list=MIT-OLT src-address-list=!MIT-MGMT \
    action=passthrough comment="MIT-O1 akses ke OLT"
add chain=forward src-address-list=MIT-OLT dst-address-list=!MIT-MGMT \
    connection-state=new action=passthrough comment="MIT-O2 OLT keluar"
```

`MIT-MGMT` harus memuat NMS, billing, syslog, dan NTP yang dipakai OLT. Aturan
di atas FastTrack dan `accept` umum. Setelah counter ditinjau, ubah ke `drop`.
`MIT-O2` menahan OLT yang disusupi menghubungi internet.

4. Hapus `dstnat` yang membuka OLT ke publik. Akses jarak jauh lewat VPN.
5. **Uji dari sisi ONT**: dari koneksi pelanggan, coba buka IP OLT. Firewall
   router tidak melihat trafik yang tetap berada di dalam OLT atau switch.

## 4. Perkuat di OLT

- Ganti password pabrik, termasuk password `enable`.
- Matikan Telnet dan HTTP bila SSH dan HTTPS tersedia.
- SNMP hanya baca, community unik, dibatasi ke NMS.
- Kirim log ke syslog; simpan backup konfigurasi di luar OLT.

Pembatas login yang terdokumentasi:

| Merek | Perintah |
| --- | --- |
| Huawei | `sysman ip-access ssh <awal> <akhir>` lalu `sysman firewall ssh enable`; ulangi untuk telnet dan snmp |
| BDCOM | `ip access-list standard <nama>`, `permit <IP> <mask>`, lalu `ip telnet access-class <nama>` |
| ZTE | `line telnet access-class <nomor ACL>`; `ssh server only` mematikan Telnet |
| V-SOL | `login-access-list permit <layanan> <IP> <mask>` |

Jalankan dari konsol atau dengan sesi kedua terbuka, masukkan IP sendiri lebih
dulu, uji sesi baru, **baru simpan**. Selama belum disimpan, reboot umumnya
mengembalikan konfigurasi lama; pastikan dulu perilaku merek itu.

## 5. Patch

Ikuti prosedur dan berkas resmi vendor. Salah firmware bisa mematikan semua PON.
Syaratnya: backup, konsol, jendela pemeliharaan, firmware cocok sampai ke revisi
kartu, dan OLT atau kartu cadangan. Agent menyusun rencana dan memverifikasi,
**operator yang menjalankan**. Bandingkan jumlah ONU online sebelum dan sesudah.

Tidak ada firmware perbaikan: ikuti `tanpa-patch.md`.
