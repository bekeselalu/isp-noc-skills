# isp-bssn-report

Skill untuk AI agent NOC: menyusun draf email laporan ke BSSN
(dit.ksstikmt@bssn.go.id) beserta cara mengatasi tiap temuan, dan usulan
advisory tanpa identitas ISP.

Contoh permintaan ke agent: "Buat laporan ke BSSN dari hasil sapuan jaringan."

Contoh hasil dengan data fiktif: [email](contoh/email.txt),
[laporan](contoh/laporan.md), dan [usulan advisory](contoh/usulan-advisory.md).

- Skill ini **tidak mengirim email**. Operator meninjau dan mengirim.
- Nama perangkat memakai alias. `RAHASIA-alias.csv` hanya untuk internal.
- Usulan advisory hanya terbit bila BSSN menyetujui dan memuatnya di
  [laman advisory](https://idsirtii.bssn.go.id/publications/advisories).
- Karya komunitas, bukan alat resmi BSSN. Pastikan alamat email sebelum
  pengiriman pertama.
