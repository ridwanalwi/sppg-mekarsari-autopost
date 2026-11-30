"""Langkah 2 (setelah kamu setujui): posting satu draft ke Instagram.

Pakai:  python posting.py 2026-12-01        (posting draft tanggal itu)
        python posting.py --cek-akun        (uji token & ID akun, tidak memposting apa pun)

Butuh environment variable:
  IG_USER_ID        ID akun Instagram Business
  IG_ACCESS_TOKEN   token akses Meta Graph API
  URL_GAMBAR_DASAR  alamat publik folder drafts/, mis.
                    https://raw.githubusercontent.com/<user>/<repo>/main/drafts
                    (diisi otomatis oleh GitHub Actions)
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.instagram import GagalPosting, cek_akun, posting_carousel

ROOT = Path(__file__).resolve().parent
WIB = timezone(timedelta(hours=7))


def _env(nama: str) -> str:
    v = os.environ.get(nama, "").strip()
    if not v:
        sys.exit(f"Environment variable {nama} belum diisi.")
    return v


def main() -> int:
    if len(sys.argv) < 2:
        sys.exit(__doc__)

    ig_user_id = _env("IG_USER_ID")
    token = _env("IG_ACCESS_TOKEN")

    if sys.argv[1] == "--cek-akun":
        info = cek_akun(ig_user_id, token)
        print(f"Terhubung ke akun Instagram: @{info.get('username')} ({info.get('name')})")
        return 0

    id_draft = sys.argv[1]
    folder = ROOT / "drafts" / id_draft
    meta_path = folder / "draft.json"
    if not meta_path.exists():
        sys.exit(f"Draft {id_draft} tidak ditemukan.")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("status") == "terposting":
        print(f"Draft {id_draft} sudah pernah diposting: {meta.get('permalink')}")
        return 0

    dasar = _env("URL_GAMBAR_DASAR").rstrip("/")
    urls = [f"{dasar}/{id_draft}/{nama}" for nama in meta["gambar"]]
    caption = (folder / "caption.txt").read_text(encoding="utf-8")

    try:
        hasil = posting_carousel(ig_user_id, token, urls, caption)
    except GagalPosting as e:
        print(f"GAGAL: {e}")
        return 1

    meta.update(status="terposting", media_id=hasil["media_id"], permalink=hasil["permalink"],
                diposting=datetime.now(WIB).isoformat(timespec="seconds"))
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Berhasil diposting: {hasil['permalink']}")

    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"permalink={hasil['permalink']}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
