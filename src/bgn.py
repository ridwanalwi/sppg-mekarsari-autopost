"""Mengambil daftar berita dan isi artikel dari bgn.go.id."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; sppg-autopost/1.0)"}

BULAN = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6,
    "juli": 7, "agustus": 8, "september": 9, "oktober": 10, "november": 11, "desember": 12,
}


@dataclass
class Berita:
    url: str
    judul: str
    tanggal: date | None
    kategori: str
    gambar: str | None = None
    paragraf: list[str] = field(default_factory=list)

    @property
    def isi(self) -> str:
        return "\n\n".join(self.paragraf)


def _get(url: str) -> str:
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    r.encoding = "utf-8"
    return r.text


def _parse_tanggal(teks: str) -> date | None:
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", teks)
    if not m:
        return None
    bulan = BULAN.get(m.group(2).lower())
    if not bulan:
        return None
    return date(int(m.group(3)), bulan, int(m.group(1)))


def daftar_berita(url_kategori: str) -> list[Berita]:
    """Ambil daftar berita (judul, tanggal, url) dari satu halaman kategori."""
    soup = BeautifulSoup(_get(url_kategori), "html.parser")
    kategori = url_kategori.rstrip("/").rsplit("/", 1)[-1]
    hasil: dict[str, Berita] = {}
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        # Kartu berita memakai href relatif berupa slug panjang
        if href.startswith(("http", "/", "#")) or len(href) < 20 or not re.fullmatch(r"[a-z0-9-]+", href):
            continue
        url = urljoin(url_kategori, href)
        teks = a.get_text(" ", strip=True)
        judul_el = a.find(["h2", "h3", "h4"])
        judul = judul_el.get_text(" ", strip=True) if judul_el else teks
        if url not in hasil:
            hasil[url] = Berita(url=url, judul=judul, tanggal=_parse_tanggal(teks), kategori=kategori)
    return list(hasil.values())


def ambil_artikel(b: Berita) -> Berita:
    """Lengkapi Berita dengan judul resmi, gambar utama, dan paragraf isi."""
    soup = BeautifulSoup(_get(b.url), "html.parser")
    h1 = soup.find("h1")
    if h1:
        b.judul = re.sub(r"\s+", " ", h1.get_text(" ", strip=True))
    og = soup.find("meta", property="og:image")
    if og and og.get("content"):
        b.gambar = og["content"]
    konten = soup.select_one("section.prose") or soup.find("article")
    if konten:
        paragraf = []
        for p in konten.find_all("p"):
            t = re.sub(r"\s+", " ", p.get_text(" ", strip=True))
            if len(t) > 30:
                paragraf.append(t)
        b.paragraf = paragraf
    if b.tanggal is None:
        b.tanggal = _parse_tanggal(soup.get_text(" ", strip=True)[:3000])
    return b


def kota_berita(b: Berita) -> str:
    """Kota di awal paragraf pertama (dateline), mis. 'Jakarta – Badan Gizi ...' -> 'Jakarta'."""
    if not b.paragraf:
        return ""
    m = re.match(r"^\s*([^–—\-]{2,40}?)\s*[–—\-]", b.paragraf[0])
    return m.group(1).strip() if m else ""


def berita_terbaru(sumber: list[str], sudah_dipakai: set[str], maks_umur_hari: int,
                   hari_ini: date | None = None, kota: list[str] | None = None) -> Berita | None:
    """Pilih berita terbaru yang belum pernah dibuatkan draft.
    Bila `kota` diisi, hanya berita dengan dateline kota tersebut yang dipilih."""
    hari_ini = hari_ini or date.today()
    kandidat: list[Berita] = []
    for url in sumber:
        try:
            kandidat += daftar_berita(url)
        except requests.RequestException as e:
            print(f"[peringatan] gagal membaca {url}: {e}")
    kandidat = [
        b for b in kandidat
        if b.url not in sudah_dipakai
        and b.tanggal is not None
        and (hari_ini - b.tanggal).days <= maks_umur_hari
    ]
    kandidat.sort(key=lambda b: b.tanggal, reverse=True)
    for b in kandidat:
        b = ambil_artikel(b)
        if len(b.paragraf) < 2:
            continue
        if kota and kota_berita(b).lower() not in {k.lower() for k in kota}:
            print(f"[lewati] bukan berita pusat ({kota_berita(b) or '?'}): {b.judul}")
            continue
        return b
    return None
