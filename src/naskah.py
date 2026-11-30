"""Menyusun naskah carousel (judul cover, isi tiap slide, caption) dari satu berita BGN."""
from __future__ import annotations

import json
import os
import re

import config
from src.bgn import Berita

SKEMA = {
    "type": "object",
    "properties": {
        "judul_cover": {"type": "string"},
        "label_cover": {"type": "string"},
        "slides": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "judul": {"type": "string"},
                    "isi": {"type": "string"},
                    "ikon": {"type": "string"},
                },
                "required": ["judul", "isi", "ikon"],
                "additionalProperties": False,
            },
        },
        "poin_penting": {"type": "string"},
        "caption": {"type": "string"},
        "hashtag": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["judul_cover", "label_cover", "slides", "poin_penting", "caption", "hashtag"],
    "additionalProperties": False,
}

SYSTEM = f"""Kamu adalah admin media sosial {config.NAMA_AKUN}, satuan pelayanan Program Makan Bergizi Gratis (MBG) di bawah Badan Gizi Nasional (BGN).
Tugasmu mengubah satu berita resmi BGN menjadi naskah carousel Instagram berbahasa Indonesia yang mudah dipahami orang tua siswa, guru, dan masyarakat umum.

Aturan isi:
- Setia pada berita. Jangan menambah fakta, angka, nama, atau kutipan yang tidak ada di berita. Kalau ragu, lebih baik tidak ditulis.
- Tulis ulang dengan kalimat sendiri (ringkas, jelas, ramah). Jangan menyalin paragraf utuh.
- Nama orang dan jabatan ditulis persis seperti di berita.
- Nada: informatif, positif, resmi tapi hangat. Tanpa opini politik dan tanpa klaim berlebihan.

Aturan format:
- judul_cover: maksimal 10 kata, menarik tapi tidak clickbait.
- label_cover: 1-3 kata kategori, mis. "INFO BGN", "SIARAN PERS", "PENGUMUMAN".
- slides: 4 sampai 6 slide isi. Tiap judul maksimal 7 kata. Tiap isi 25-45 kata, boleh 2-3 kalimat pendek.
  Urutan: apa yang terjadi -> detail penting -> dampak/manfaat -> apa artinya bagi penerima manfaat MBG.
  Tiap slide punya "ikon": tepat SATU emoji ceria yang mewakili isinya (mis. 🍱 🥗 🤝 📋 🏫 👨‍🍳 📈 ✅ 🌾 💡). Hindari emoji bendera, wajah sedih, atau simbol politik.
- poin_penting: satu kalimat kesimpulan, maksimal 20 kata, untuk slide penutup.
- caption: 60-130 kata, paragraf pendek, boleh 1-3 emoji. Akhiri dengan baris "Sumber: bgn.go.id". Jangan taruh hashtag di caption.
- hashtag: 3-5 hashtag tambahan yang relevan dengan topik berita (di luar hashtag tetap akun).
"""


def _pakai_claude(b: Berita) -> dict:
    import anthropic

    client = anthropic.Anthropic()
    pesan = (
        f"Kategori: {b.kategori}\nTanggal: {b.tanggal}\nJudul: {b.judul}\nURL: {b.url}\n\n"
        f"Isi berita:\n{b.isi}"
    )
    resp = client.beta.messages.create(
        model=config.MODEL_CLAUDE,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={
            "effort": "medium",
            "format": {"type": "json_schema", "schema": SKEMA},
        },
        system=SYSTEM,
        messages=[{"role": "user", "content": pesan}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"Claude menolak meringkas berita ini ({resp.stop_details}).")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("Jawaban Claude terpotong (max_tokens).")
    teks = next(blk.text for blk in resp.content if blk.type == "text")
    return json.loads(teks)


def _potong_kata(teks: str, maks: int) -> str:
    kata = teks.split()
    return teks if len(kata) <= maks else " ".join(kata[:maks]).rstrip(",.;:") + "…"


def _tanpa_ai(b: Berita) -> dict:
    """Cadangan tanpa AI: ambil kalimat pembuka dari paragraf-paragraf awal."""
    slides = []
    for p in b.paragraf[:5]:
        kalimat = re.split(r"(?<=[.!?])\s+", p)
        isi = _potong_kata(" ".join(kalimat[:2]), 45)
        slides.append({"judul": _potong_kata(kalimat[0], 7), "isi": isi, "ikon": ""})
    return {
        "judul_cover": _potong_kata(b.judul, 12),
        "label_cover": "SIARAN PERS" if b.kategori == "siaran-pers" else "INFO BGN",
        "slides": slides,
        "poin_penting": "Baca berita lengkapnya di situs resmi Badan Gizi Nasional.",
        "caption": f"{b.judul}\n\n{_potong_kata(b.paragraf[0], 60)}\n\nSumber: bgn.go.id",
        "hashtag": [],
    }


def susun_naskah(b: Berita, naskah_jadi: dict | None = None) -> dict:
    if naskah_jadi is not None:
        data = dict(naskah_jadi)
        data.setdefault("dibuat_dengan", "manual")
        data.setdefault("hashtag", [])
    elif os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        data = _pakai_claude(b)
        data["dibuat_dengan"] = config.MODEL_CLAUDE
    else:
        print("[info] ANTHROPIC_API_KEY tidak ada, memakai mode tanpa AI.")
        data = _tanpa_ai(b)
        data["dibuat_dengan"] = "tanpa-ai"

    tag = []
    for t in config.HASHTAG_TETAP + data.get("hashtag", []):
        t = "#" + t.lstrip("#").replace(" ", "")
        if t.lower() not in {x.lower() for x in tag}:
            tag.append(t)
    data["caption_lengkap"] = f"{data['caption'].strip()}\n\n{' '.join(tag)}"
    return data
