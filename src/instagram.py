"""Posting carousel ke Instagram lewat Instagram Graph API (akun Business/Creator yang terhubung ke Facebook Page).

Alur resmi Meta:
1. Buat container untuk tiap gambar (is_carousel_item=true)
2. Buat container CAROUSEL berisi semua anak + caption
3. Tunggu status FINISHED
4. media_publish
Gambar harus berupa URL publik JPEG.
"""
from __future__ import annotations

import time

import requests

import config

BASE = f"https://graph.facebook.com/{config.GRAPH_API_VERSION}"


class GagalPosting(RuntimeError):
    pass


def _cek(r: requests.Response) -> dict:
    try:
        data = r.json()
    except ValueError:
        raise GagalPosting(f"Respon tidak valid dari Instagram (HTTP {r.status_code})")
    if r.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        raise GagalPosting(f"Instagram menolak: {err.get('message', data)} (kode {err.get('code')})")
    return data


def _tunggu_siap(container_id: str, token: str, batas_detik: int = 300) -> None:
    mulai = time.time()
    while True:
        data = _cek(requests.get(f"{BASE}/{container_id}",
                                 params={"fields": "status_code,status", "access_token": token}, timeout=30))
        status = data.get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise GagalPosting(f"Container {container_id} gagal diproses: {data.get('status')}")
        if time.time() - mulai > batas_detik:
            raise GagalPosting(f"Container {container_id} belum siap setelah {batas_detik} detik")
        time.sleep(5)


def posting_carousel(ig_user_id: str, token: str, url_gambar: list[str], caption: str) -> dict:
    if not 2 <= len(url_gambar) <= 10:
        raise GagalPosting("Carousel Instagram harus berisi 2 sampai 10 gambar.")

    anak = []
    for url in url_gambar:
        data = _cek(requests.post(f"{BASE}/{ig_user_id}/media", data={
            "image_url": url, "is_carousel_item": "true", "access_token": token}, timeout=60))
        anak.append(data["id"])
    for cid in anak:
        _tunggu_siap(cid, token)

    carousel = _cek(requests.post(f"{BASE}/{ig_user_id}/media", data={
        "media_type": "CAROUSEL", "children": ",".join(anak), "caption": caption,
        "access_token": token}, timeout=60))
    _tunggu_siap(carousel["id"], token)

    hasil = _cek(requests.post(f"{BASE}/{ig_user_id}/media_publish", data={
        "creation_id": carousel["id"], "access_token": token}, timeout=60))
    media_id = hasil["id"]

    info = _cek(requests.get(f"{BASE}/{media_id}",
                             params={"fields": "permalink", "access_token": token}, timeout=30))
    return {"media_id": media_id, "permalink": info.get("permalink")}


def cek_akun(ig_user_id: str, token: str) -> dict:
    """Dipakai untuk uji koneksi: mengembalikan username akun IG."""
    return _cek(requests.get(f"{BASE}/{ig_user_id}",
                             params={"fields": "username,name", "access_token": token}, timeout=30))
