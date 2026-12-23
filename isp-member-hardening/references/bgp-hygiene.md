# Higiene BGP, RPKI, dan LAN peering IX (R2–R5)

Semua perubahan di berkas ini kelas tinggi. Kesalahan filter BGP bisa
menghilangkan prefix operator dari internet atau membocorkan rute.

## Audit

RouterOS v7:

```
/routing/bgp/connection print detail
/routing/bgp/session print
/routing/filter/rule print
/routing/rpki print
```

RouterOS v6:

```
/routing bgp peer print detail
/routing bgp advertisements print
/routing filter print
```

Yang dicari:

- sesi eBGP tanpa filter keluar atau tanpa filter masuk;
- filter keluar yang mengizinkan lebih dari prefix sendiri dan pelanggan;
- sesi tanpa batas jumlah prefix;
- prefix LAN peering IX yang ikut diumumkan ke upstream.

Dari luar: cek prefix yang diterima route server lewat looking glass IX, dan
status RPKI tiap prefix di validator publik. Keduanya dicek langsung saat
audit.

## R2. Filter prefix keluar

Hanya prefix sendiri dan pelanggan yang boleh keluar. Tidak ada rute default,
bogon, atau prefix lebih spesifik dari /24 (kecuali rute blackhole yang
disepakati).

RouterOS v7. Aksi bawaan sebuah chain adalah `reject`, jadi cukup tulis yang
diterima:

```
/routing/filter/rule
add chain=HARDEN-ix-out rule="if (dst in 203.0.113.0/22 && dst-len in 22-24) { accept }"
```

Lalu pasang di koneksi: `output.filter-chain=HARDEN-ix-out`.

RouterOS v6:

```
/routing filter
add chain=HARDEN-ix-out prefix=203.0.113.0/22 prefix-length=22-24 action=accept
add chain=HARDEN-ix-out action=discard
```

Lalu `out-filter=HARDEN-ix-out` pada peer.

Ganti `203.0.113.0/22` dengan prefix operator; itu alamat contoh
dokumentasi. Satu aturan `accept` per prefix sendiri dan per prefix pelanggan.

Sebelum memasang: bandingkan daftar prefix yang sekarang diumumkan dengan
yang akan lolos filter. Bila ada prefix sah yang akan hilang, perbaiki filter
dulu. Pasang pada satu sesi (yang paling tidak kritis), verifikasi di looking
glass, baru sesi lain.

## R3. ROA RPKI dan IRR

Ini pekerjaan di portal registry (IDNIC/APNIC), bukan di router. Agent
memeriksa dan menyiapkan daftar; operator yang masuk ke portal.

- Tiap prefix yang diumumkan punya ROA dengan AS asal yang benar dan
  `max-length` yang mencakup pengumuman paling spesifik yang dipakai.
- Jangan membuat `max-length` lebih longgar dari yang diumumkan.
- Pelanggan yang prefixnya diumumkan dari AS operator: ROA harus menyebut AS
  operator.
- Objek `route`/`route6` dan `as-set` di IRR sesuai dengan yang diumumkan.

Urutan aman: buat ROA dulu, pastikan statusnya Valid, baru ubah pengumuman.
ROA yang salah membuat prefix menjadi Invalid dan ditolak jaringan yang
menjalankan validasi.

## R4. Batas prefix dan filter masuk

RouterOS v7:

```
/routing/bgp/connection set <nama> input.limit-process-routes-ipv4=<batas>
```

Bila batas terlampaui, sesi ditandai dan perlu `clear` manual.

RouterOS v6:

```
/routing bgp peer set <nama> max-prefix-limit=<batas> max-prefix-restart-time=1h
```

Batas: sekitar 1,2–1,5 kali jumlah prefix normal dari peer itu. Untuk route
server IX, ikuti angka yang dianjurkan pengelola IX.

Filter masuk menolak: prefix sendiri, bogon, rute default dari peer/IX, dan
prefix lebih spesifik dari /24.

Validasi asal rute (lanjutan, L1), RouterOS v7, butuh validator RTR:

```
/routing/rpki add group=HARDEN-rpki address=<IP validator> port=<port RTR>
/routing/filter/rule
add chain=HARDEN-bgp-in rule="rpki-verify HARDEN-rpki"
add chain=HARDEN-bgp-in rule="if (rpki invalid) { reject } else { accept }"
```

`rpki-verify` harus berada sebelum aturan yang mencocokkan status rpki.
Pastikan sesi RTR sudah tersinkron sebelum filter dipakai.

## R5. LAN peering IX

- Prefix LAN peering IX tidak diumumkan ke upstream atau pelanggan, dan tidak
  diredistribusi ke IGP secara luas.
- Port ke IX hanya membawa satu alamat MAC; tidak ada bridge atau switch
  pelanggan di belakangnya.
- Matikan di antarmuka IX: proxy-ARP, discovery (MNDP/CDP/LLDP), DHCP, router
  advertisement IPv6, dan protokol IGP.
- Jangan menunjuk rute default ke alamat anggota lain di LAN IX.

RouterOS: `arp=enabled` (bukan `proxy-arp`) pada antarmuka IX, dan antarmuka
IX tidak termasuk daftar discovery.

## Rollback

Simpan nama filter dan batas lama dari keluaran audit. Rollback = kembalikan
`output.filter-chain`/`out-filter` dan batas ke nilai lama, lalu hapus chain
`HARDEN-*`. Verifikasi jumlah prefix yang diumumkan dan diterima kembali
seperti semula.
