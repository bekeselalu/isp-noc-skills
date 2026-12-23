# isp-member-hardening

Skill untuk AI agent NOC milik ISP. Dengan skill ini agent bisa mengaudit dan
memperkuat keamanan jaringan ISP di level anggota IX:

- anti-spoofing (BCP 38 / uRPF);
- menutup amplifier DDoS di router dan CPE (open resolver, NTP, SNMP, SSDP,
  memcached, dan lain-lain);
- mengamankan akses manajemen router;
- higiene BGP: filter prefix, RPKI, batas prefix, LAN peering IX;
- deteksi dan respons DDoS dengan blackhole (RTBH).

Skill ini defensif. Agent hanya bekerja pada perangkat dan prefix milik
operator yang menjalankannya.

## Isi

```
isp-member-hardening/
├── SKILL.md                      instruksi utama untuk agent
├── references/
│   ├── mikrotik-routeros.md      audit + perbaikan RouterOS v6/v7
│   ├── juniper-cisco.md          ringkasan Junos dan IOS
│   ├── bgp-hygiene.md            filter BGP, RPKI, LAN IX
│   ├── amplifier-ports.md        daftar port dan sikap bawaan
│   └── ddos-response.md          flow, RTBH, butir operasional
├── scripts/
│   └── scan_amplifiers.py        pemindai prefix sendiri (pembungkus nmap)
└── templates/
    ├── inventory.example.yaml    inventaris operator
    └── laporan-audit.md          format laporan
```

## Cara pakai

1. Salin folder `isp-member-hardening` ke direktori skill agent Anda.
2. Salin `templates/inventory.example.yaml` menjadi `inventory.yaml`, isi
   dengan data jaringan sendiri, dan beri tahu agent lokasinya.
3. Minta agent: "audit keamanan jaringan sesuai checklist anggota".
4. Tinjau laporan, setujui perbaikan per perangkat.

Kebutuhan: akses SSH/API ke router (akun baca untuk audit, akun tulis untuk
eksekusi), dan untuk pemindai: Python 3 dan nmap di host di luar jaringan.

## Cara agent bekerja

- Audit selalu baca-saja.
- Perubahan dibagi tiga kelas risiko. Kelas rendah boleh otomatis bila
  operator mengizinkan di inventaris; kelas sedang dan tinggi butuh
  persetujuan per perangkat.
- Setiap perubahan memakai backup, penjaga rollback berwaktu, dan verifikasi.
- Aturan firewall yang membuang paket dipasang dalam mode hitung dulu.

## Peringatan

- Contoh perintah disusun dari dokumentasi vendor dan belum diuji di setiap
  versi perangkat. Uji di lab atau di router paling tidak kritis lebih dulu.
- Skill ini tidak menggantikan engineer jaringan. Perubahan anti-spoofing,
  chain input, dan filter BGP bisa memutus layanan bila inventaris keliru.
- Pemindai hanya boleh diarahkan ke prefix milik sendiri.

## Asal

Disusun sebagai pendamping draf "Checklist keamanan minimum anggota" (kode
R, P, D, O). Ini usulan komunitas, bukan dokumen resmi asosiasi mana pun.
