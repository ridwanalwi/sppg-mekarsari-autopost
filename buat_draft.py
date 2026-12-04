"""Langkah 1 (otomatis tiap pagi): ambil berita BGN terbaru -> naskah -> gambar carousel -> folder drafts/.

Pakai:  python buat_draft.py            (berita terbaru yang belum pernah dipakai)
        python buat_draft.py --url URL  (paksa memakai satu berita tertentu)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import config
from src.bgn import Berita, ambil_artikel, berita_terbaru
from src.naskah import susun_naskah
from src.slide import render

ROOT = Path(__file__).resolve().parent
RIWAYAT = ROOT / "data" / "riwayat.json"
WIB = timezone(timedelta(hours=7))


def baca_riwayat() -> list[dict]:
    if RIWAYAT.exists():
        return json.loads(RIWAYAT.read_text(encoding="utf-8"))
    return []


def simpan_riwayat(data: list[dict]) -> None:
    RIWAYAT.parent.mkdir(parents=True, exist_ok=True)
    RIWAYAT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def set_output(nama: str, nilai: str) -> None:
    """Kirim nilai ke langkah GitHub Actions berikutnya."""
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{nama}={nilai}\n")


def tulis_isi_issue(meta: dict) -> None:
    """Di GitHub Actions: siapkan judul & isi Issue persetujuan (pratinjau gambar + caption)."""
    temp = os.environ.get("RUNNER_TEMP")
    repo = os.environ.get("GITHUB_REPOSITORY")
    cabang = os.environ.get("GITHUB_REF_NAME", "main")
    if not (temp and repo):
        return
    dasar = f"https://raw.githubusercontent.com/{repo}/{cabang}/drafts/{meta['id']}"
    gambar = "\n".join(f'<img src="{dasar}/{g}" width="260">' for g in meta["gambar"])
    b = meta["berita"]
    isi = f"""## Draft carousel {meta['id']}

**Berita:** [{b['judul']}]({b['url']}) ({b['tanggal']})
**Naskah dibuat dengan:** `{meta['naskah'].get('dibuat_dengan')}`

{gambar}

### Caption
```
{meta['naskah']['caption_lengkap']}
```

---
### Cara menyetujui
- Balas komentar **`/posting`**: carousel ini langsung diposting ke Instagram.
- Balas komentar **`/batal`**: draft dibatalkan, tidak diposting.

Mau mengubah teks? Edit `drafts/{meta['id']}/caption.txt` di GitHub sebelum komentar `/posting`.
Untuk mengubah isi slide, lihat bagian "Revisi" di PANDUAN.md.
"""
    Path(temp, "issue_body.md").write_text(isi, encoding="utf-8")
    Path(temp, "issue_title.txt").write_text(
        f"Draft IG {meta['id']}: {meta['naskah']['judul_cover']}", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", help="URL berita BGN tertentu")
    ap.add_argument("--naskah", help="File JSON naskah buatan sendiri (lewati AI). Wajib bersama --url")
    args = ap.parse_args()
    if args.naskah and not args.url:
        ap.error("--naskah harus dipakai bersama --url")

    riwayat = baca_riwayat()
    hari_ini = datetime.now(WIB).date()

    naskah_manual = json.loads(Path(args.naskah).read_text(encoding="utf-8")) if args.naskah else None
    info = (naskah_manual or {}).get("berita")
    if info:
        # Sumber di luar bgn.go.id (mis. reel Instagram BGN): judul & tanggal diambil dari file naskah
        berita = Berita(url=args.url, judul=info["judul"], tanggal=date.fromisoformat(info["tanggal"]),
                        kategori="lainnya", gambar=info.get("gambar"))
    elif args.url:
        kategori = args.url.rstrip("/").split("/")[-2]
        berita = ambil_artikel(Berita(url=args.url, judul="", tanggal=None, kategori=kategori))
    else:
        dipakai = {r["url"] for r in riwayat}
        kota = config.KOTA_PUSAT if getattr(config, "HANYA_BGN_PUSAT", False) else None
        berita = berita_terbaru(config.SUMBER_BGN, dipakai, config.MAKS_UMUR_BERITA_HARI, hari_ini, kota)

    if berita is None:
        print("Tidak ada berita BGN baru yang belum dipakai. Tidak membuat draft hari ini.")
        set_output("ada_draft", "false")
        return 0

    print(f"Berita dipilih: {berita.judul}\n{berita.url}")
    if naskah_manual:
        naskah = susun_naskah(berita, naskah_jadi=naskah_manual)
    else:
        naskah = susun_naskah(berita)

    id_draft = hari_ini.isoformat()
    folder = ROOT / "drafts" / id_draft
    n = 2
    while folder.exists():  # kalau dijalankan lebih dari sekali sehari
        id_draft = f"{hari_ini.isoformat()}-{n}"
        folder = ROOT / "drafts" / id_draft
        n += 1

    gambar = render(naskah, berita, folder)
    meta = {
        "id": id_draft,
        "status": "menunggu_persetujuan",
        "berita": {"url": berita.url, "judul": berita.judul,
                   "tanggal": berita.tanggal.isoformat() if berita.tanggal else None,
                   "gambar": berita.gambar},
        "naskah": naskah,
        "gambar": [g.name for g in gambar],
        "dibuat": datetime.now(WIB).isoformat(timespec="seconds"),
    }
    (folder / "draft.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "caption.txt").write_text(naskah["caption_lengkap"], encoding="utf-8")

    riwayat.append({"url": berita.url, "draft": id_draft, "tanggal_draft": hari_ini.isoformat()})
    simpan_riwayat(riwayat)

    print(f"Draft tersimpan di drafts/{id_draft} ({len(gambar)} slide)")
    tulis_isi_issue(meta)
    set_output("ada_draft", "true")
    set_output("id_draft", id_draft)
    set_output("judul", naskah["judul_cover"].replace("\n", " "))
    return 0


if __name__ == "__main__":
    sys.exit(main())
