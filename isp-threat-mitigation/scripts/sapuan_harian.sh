#!/usr/bin/env bash
# Sapuan harian baca-saja. Menulis pesan.txt hanya bila ada yang perlu dilihat.
#
#   KERJA=/var/lib/noc-sapuan INVENTARIS=... USER_AUDIT=audit USER_SAH=eka,audit \
#   [PORT_JSON=/jalur/hasil-port.json] [KIRIM=/jalur/skrip-kirim] ./sapuan_harian.sh
#
# PORT_JSON: hasil cek_port_publik.py yang dijalankan dari LUAR jaringan.
# KIRIM: program milik operator yang menerima isi pesan dari stdin.
set -uo pipefail
umask 077
: "${KERJA:?}" "${INVENTARIS:?}" "${USER_AUDIT:?}" "${USER_SAH:?}"
S="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$KERJA/sapuan" || exit 2
exec 9>"$KERJA/kunci"
flock -n 9 || { echo "Sapuan sebelumnya masih berjalan."; exit 2; }

lama="$(find "$KERJA/sapuan" -mindepth 2 -maxdepth 2 -name rekap.json | sort | tail -n 1)"
ini="$KERJA/sapuan/$(date +%Y%m%d-%H%M%S)"
mkdir "$ini" || exit 2
pesan="$ini/pesan.txt"; : > "$pesan"

python3 "$S/kumpulkan_bukti.py" --inventaris "$INVENTARIS" --user "$USER_AUDIT" \
    --saya-pemilik-perangkat --out "$ini/bukti" > "$ini/kumpul.log" 2>&1
[ $? -eq 2 ] && echo "GAGAL mengumpulkan bukti: $(tail -n 1 "$ini/kumpul.log")" >> "$pesan"

port=()
if [ -n "${PORT_JSON:-}" ]; then
    if [ -n "$(find "$PORT_JSON" -mmin -2160 2>/dev/null)" ]; then
        port=(--port "$PORT_JSON")
    else
        echo "Hasil cek port dari luar tidak ada atau lebih dari 36 jam." >> "$pesan"
    fi
fi
python3 "$S/rekap_jaringan.py" --inventaris "$INVENTARIS" --bukti "$ini/bukti" "${port[@]}" \
    --user-sah "$USER_SAH" --out "$ini/rekap.md" --json "$ini/rekap.json" > "$ini/rekap.log" 2>&1
[ -s "$ini/rekap.json" ] || echo "GAGAL membuat rekap: $(tail -n 1 "$ini/rekap.log")" >> "$pesan"

if [ -s "$ini/rekap.json" ]; then
    if [ -n "$lama" ]; then
        python3 "$S/bandingkan_sapuan.py" --lama "$(dirname "$lama")" --baru "$ini" > "$ini/beda.txt" 2>&1 \
            || { echo "PERUBAHAN SEJAK SAPUAN TERAKHIR"; cat "$ini/beda.txt"; } >> "$pesan"
    else
        echo "Sapuan pertama selesai. Baca rekap.md di server." >> "$pesan"
    fi
fi
python3 "$S/cek_advisory.py" --status "$KERJA/status-advisory.json" --inventaris "$INVENTARIS" \
    > "$ini/advisory.txt" 2>&1 || { echo "KERENTANAN BARU"; cat "$ini/advisory.txt"; } >> "$pesan"

if [ -s "$pesan" ]; then
    if [ -n "${KIRIM:-}" ]; then
        "$KIRIM" < "$pesan" || { echo "GAGAL mengirim notifikasi." >&2; cat "$pesan"; exit 2; }
    else
        cat "$pesan"
    fi
    exit 1
fi
echo "Tidak ada perubahan."
