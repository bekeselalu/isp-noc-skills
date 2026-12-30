# Pemantauan rutin

Sapuan harian baca-saja yang hanya memberi tahu bila ada perubahan. Ini
pemeriksaan berkala, **bukan pengganti alarm waktu nyata**: penyusupan bisa
terjadi di antara dua sapuan. Tetap kirim log router ke syslog dan pasang alarm.

## Yang dilaporkan

- status perangkat berubah, user baru atau hilang, temuan baru;
- konfigurasi berubah (hanya jumlah baris);
- port baru terbuka di luar inventaris;
- KEV CISA dan CVE MikroTik yang baru, disaring menurut merek;
- sapuan, pengambilan advisory, atau cek port yang gagal.

## Pasang

1. Mesin khusus di jaringan manajemen, disk terenkripsi, akses terbatas. Isinya
   konfigurasi semua router.
2. Akun `audit` grup `read` dengan kunci SSH (`sapuan-jaringan.md`).
3. Jalankan `sapuan_harian.sh` sekali secara manual dan baca hasilnya.
4. Jadwalkan dengan cron milik user biasa, bukan root:

```
17 5 * * * KERJA=/var/lib/noc-sapuan INVENTARIS=/etc/noc/inventaris.csv USER_AUDIT=audit USER_SAH=eka,audit,billing KIRIM=/usr/local/bin/kirim-noc /opt/isp-threat-mitigation/scripts/sapuan_harian.sh
```

`cek_port_publik.py` dijalankan terpisah dari VPS di luar jaringan, lalu
hasilnya disalin ke `PORT_JSON`.

`KIRIM` adalah skrip milik operator yang meneruskan stdin ke WhatsApp, Telegram,
atau email. Simpan tokennya di sana, bukan di cron atau repo. Pesan memuat nama
perangkat dan user, jadi kirim hanya ke grup NOC tertutup.

Pantau juga bahwa sapuannya tetap berjalan. Tidak ada pesan bisa berarti tidak
ada perubahan, bisa juga cron mati. Kirim pesan uji tiap minggu.

## Menindaklanjuti

| Pesan | Tindakan |
| --- | --- |
| USER BARU | Tanyakan pemiliknya hari itu juga; bila tidak dikenal, `deteksi-kompromi.md` |
| Konfigurasi berubah | Cocokkan dengan catatan perubahan; lihat selisihnya di server |
| Status menjadi INDIKASI DISUSUPI | Hentikan perubahan, amankan bukti |
| KEV atau CVE baru | Cocokkan versi, lalu `triase-cve.md` |
| CVE MikroTik baru | Baca advisory dan perbarui `data/routeros-minimum.json` |
| GAGAL | Perbaiki; jangan dianggap aman |

Agent boleh menjalankan dan merangkum sapuan. Perubahan pada perangkat tetap
mengikuti aturan persetujuan di `SKILL.md`. Hapus sapuan lama sesuai kebijakan
penyimpanan, tetapi simpan yang terkait insiden.
