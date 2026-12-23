# Juniper Junos dan Cisco IOS/IOS-XE: ringkasan

Berkas ini hanya memuat perintah inti. Untuk hal lain, baca dokumentasi
vendor sesuai versi perangkat; jangan mengarang sintaks. Alur, kelas risiko,
dan kewajiban rollback sama dengan MikroTik.

## Jalan pulang

Junos: gunakan `commit confirmed 10`. Konfigurasi kembali otomatis dalam 10
menit kecuali dikonfirmasi dengan `commit`.

Cisco IOS/IOS-XE: simpan konfigurasi (`copy running-config
<tujuan cadangan>`), lalu jadwalkan `reload in 10` sebelum perubahan
berisiko tanpa menyimpan ke startup-config. Batalkan dengan `reload cancel`
setelah verifikasi. Ingat bahwa reload memutus layanan; pakai hanya untuk
perubahan yang berisiko mengunci akses.

## Anti-spoofing (R1)

Junos, strict pada antarmuka pelanggan:

```
set interfaces <ifd> unit <n> family inet rpf-check
```

Junos, loose (untuk routing asimetris):

```
set interfaces <ifd> unit <n> family inet rpf-check mode loose
```

Cisco, strict:

```
interface <nama>
 ip verify unicast source reachable-via rx
```

Cisco, loose:

```
interface <nama>
 ip verify unicast source reachable-via any
```

Strict hanya untuk antarmuka pelanggan single-homed. Di border dan link
asimetris, pakai loose atau filter berbasis prefix-list.

## Audit yang perlu dijalankan

Junos:

```
show configuration system services
show configuration snmp
show configuration firewall
show configuration protocols bgp
show bgp summary
show system uptime
show version
```

Cisco:

```
show running-config | section line vty
show running-config | include snmp-server|ip http|service
show ip interface | include verify
show ip bgp summary
show version
```

Yang dicari sama dengan MikroTik: layanan manajemen terbuka tanpa pembatasan
sumber, community SNMP bawaan, tidak ada proteksi control-plane (Junos:
filter pada `lo0`; Cisco: CoPP), sesi BGP tanpa filter dan tanpa batas
prefix, layanan kecil dan server NTP/DNS yang menjawab dari luar.
