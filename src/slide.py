"""Merender naskah carousel menjadi gambar JPEG 1080x1350 (rasio 4:5) dengan Playwright."""
from __future__ import annotations

import base64
import html
import io
from functools import lru_cache
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

import config

W, H = 1080, 1350
ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "assets" / "logo.png"

BULAN_ID = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
            "Agustus", "September", "Oktober", "November", "Desember"]


def _e(s: str) -> str:
    return html.escape(s or "")


@lru_cache(maxsize=2)
def _logo_b64(putih: bool) -> str:
    """Logo asli, atau versi untuk latar gelap: bagian hitam/abu netral diubah jadi putih,
    warna lain (hijau, merah, navy, dll.) tetap seperti aslinya."""
    if not putih:
        return base64.b64encode(LOGO.read_bytes()).decode()
    im = Image.open(LOGO).convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            terang, gelap = max(r, g, b), min(r, g, b)
            if terang < 110 and terang - gelap < 40:  # hitam / abu tua yang netral
                px[x, y] = (255, 255, 255, a)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _logo_html(putih: bool) -> str:
    if not LOGO.exists():
        return ""
    return f'<img class="logo" src="data:image/png;base64,{_logo_b64(putih)}">'


def _css() -> str:
    c = config.WARNA
    return f"""
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:{W}px; height:{H}px; overflow:hidden; }}
body {{ font-family:'Plus Jakarta Sans', sans-serif; color:{c['teks']}; background:{c['utama']}; }}
.slide {{ position:relative; width:{W}px; height:{H}px; padding:84px 84px 72px; display:flex; flex-direction:column; }}
.topbar {{ display:flex; align-items:center; justify-content:space-between; font-weight:700; font-size:26px; letter-spacing:.5px; }}
.akun {{ display:flex; align-items:center; gap:16px; }}
.logobar {{ display:flex; }}
.logo {{ height:74px; width:auto; display:block; }}
.nama {{ font-size:27px; font-weight:800; letter-spacing:.3px; text-align:right; white-space:nowrap; }}
.hal {{ font-weight:700; }}
.footer {{ margin-top:auto; display:flex; justify-content:space-between; align-items:flex-end; font-size:24px; color:{c['teks_redup']}; font-weight:500; }}
.geser {{ color:{c['aksen']}; font-weight:700; }}
.pill {{ display:inline-block; background:{c['aksen']}; color:{c['utama']}; font-weight:800; font-size:26px; letter-spacing:2px; padding:12px 24px; border-radius:999px; }}

/* Cover */
.cover {{ padding:0; }}
.cover .bg {{ position:absolute; inset:0; background-size:cover; background-position:center; }}
.cover .shade {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(11,37,69,.55) 0%, rgba(11,37,69,.15) 30%, rgba(11,37,69,.85) 62%, {c['utama']} 88%); }}
.cover .inner {{ position:relative; height:100%; padding:84px 84px 72px; display:flex; flex-direction:column; }}
.cover .judul {{ margin-top:auto; font-size:76px; line-height:1.08; font-weight:800; letter-spacing:-1px; text-wrap:balance; }}
.cover .garis {{ width:120px; height:10px; background:{c['aksen']}; border-radius:6px; margin:36px 0 28px; }}
.cover .tgl {{ font-size:28px; color:{c['teks_redup']}; font-weight:600; margin-bottom:56px; }}
.cover .footer {{ margin-top:0; }}
.cover .polos-bg {{ position:absolute; inset:0; background:radial-gradient(circle at 85% 20%, #1E4A8A 0%, {c['utama']} 60%); }}
.cover .deko {{ position:absolute; pointer-events:none; }}
.cover .pb1 {{ width:620px; height:620px; border-radius:50%; background:rgba(96,165,250,.22); right:-180px; top:120px; }}
.cover .pb2 {{ width:110px; height:110px; border-radius:50%; border:18px solid {c['aksen']}; right:110px; top:210px; opacity:.9; }}
.cover .pb3 {{ width:260px; height:160px; left:70px; top:250px; opacity:.25;
  background-image:radial-gradient({c['aksen']} 5px, transparent 6px); background-size:40px 40px; }}
.cover .pik {{ width:170px; height:170px; border-radius:50%; background:#FFFFFF; display:flex; align-items:center; justify-content:center;
  font-size:96px; box-shadow:0 20px 50px rgba(0,0,0,.25); }}
.cover .ilus {{ right:20px; top:150px; width:700px; height:auto; }}
.cover .pik1 {{ right:300px; top:300px; transform:rotate(-8deg); }}
.cover .pik2 {{ right:110px; top:430px; transform:rotate(7deg); width:200px; height:200px; font-size:112px; }}
.cover .pik3 {{ right:380px; top:520px; transform:rotate(4deg); width:140px; height:140px; font-size:78px; }}
.cover .topbar {{ text-shadow:0 2px 12px rgba(0,0,0,.5); }}

/* Slide terang & ceria (isi + penutup). Warna aksen per slide lewat variabel --a, --on, --soft */
.ceria {{ background:#FFF8EC; color:{c['utama']}; overflow:hidden; }}
.ceria > *:not(.deko) {{ position:relative; z-index:2; }}
.ceria .deko {{ position:absolute; z-index:1; pointer-events:none; }}
.ceria .b1 {{ width:560px; height:560px; border-radius:50%; background:var(--soft); right:-200px; top:150px; }}
.ceria .b2 {{ width:300px; height:300px; border-radius:50%; background:var(--soft); left:-130px; bottom:120px; opacity:.8; }}
.ceria .b3 {{ width:90px; height:90px; border-radius:50%; border:16px solid var(--a); right:120px; top:250px; opacity:.85; }}
.ceria .dots {{ width:240px; height:120px; right:70px; bottom:150px; opacity:.4;
  background-image:radial-gradient(var(--a) 5px, transparent 6px); background-size:40px 40px; }}
.ceria .s1 {{ right:96px; bottom:380px; font-size:56px; color:var(--a); transform:rotate(14deg); }}
.ceria .s2 {{ left:470px; top:200px; font-size:34px; color:{c['aksen']}; }}
.ceria .s3 {{ right:380px; bottom:250px; font-size:28px; color:var(--a); opacity:.8; }}
.ceria .nama {{ color:{c['utama']}; }}
.ceria .footer {{ color:#6B7A90; font-weight:600; align-items:center; }}
.ceria .geser {{ color:var(--a-gelap); }}

.isi .kepala {{ margin-top:auto; display:flex; align-items:center; gap:26px; }}
.isi .badge {{ width:132px; height:132px; border-radius:40px; background:var(--a); color:var(--on);
  display:flex; align-items:center; justify-content:center; font-size:66px; font-weight:800;
  transform:rotate(-7deg); box-shadow:0 16px 32px var(--bayang); }}
.isi .ikon {{ width:112px; height:112px; border-radius:50%; background:#FFFFFF; display:flex; align-items:center;
  justify-content:center; font-size:62px; box-shadow:0 12px 30px rgba(11,37,69,.12); transform:rotate(6deg); }}
.isi .judul {{ margin-top:40px; font-size:62px; line-height:1.14; font-weight:800; letter-spacing:-.5px; text-wrap:balance; }}
.isi .judul span {{ background:linear-gradient(transparent 64%, var(--soft) 64%, var(--soft) 94%, transparent 94%); padding:0 6px; margin:0 -6px;
  -webkit-box-decoration-break:clone; box-decoration-break:clone; }}
.isi .kartu {{ margin-top:40px; background:#FFFFFF; border-radius:40px; padding:46px 50px; border-left:14px solid var(--a);
  box-shadow:0 24px 60px rgba(11,37,69,.10); }}
.isi .teks {{ font-size:38px; line-height:1.5; font-weight:500; color:#2F3E57; text-wrap:pretty; }}

.titik {{ display:inline-flex; gap:10px; align-items:center; margin-right:22px; vertical-align:middle; }}
.titik i {{ width:12px; height:12px; border-radius:6px; background:#D5DCE6; display:block; }}
.titik i.on {{ width:38px; background:var(--a); }}

/* Penutup */
.tutup .label {{ margin-top:auto; align-self:flex-start; background:var(--a); color:var(--on); font-size:28px; font-weight:800;
  letter-spacing:3px; padding:14px 28px; border-radius:999px; transform:rotate(-3deg); }}
.tutup .poin {{ margin-top:36px; font-size:64px; line-height:1.16; font-weight:800; letter-spacing:-.5px; text-wrap:balance; }}
.tutup .ajak {{ margin-top:auto; margin-bottom:48px; background:{c['utama']}; color:{c['teks']}; border-radius:36px; padding:42px 46px;
  font-size:34px; line-height:1.4; font-weight:600; display:flex; gap:28px; align-items:center; box-shadow:0 24px 60px rgba(11,37,69,.18); }}
.tutup .ajak .em {{ font-size:72px; }}
.tutup .ajak b {{ color:{c['aksen']}; }}
"""


# Palet ceria bergiliran per slide: (aksen, teks di atas aksen, aksen lembut, aksen gelap)
PALET = [
    ("#FFB800", "#0B2545", "#FFE7A3", "#B07F00"),  # kuning matahari
    ("#14B8A6", "#FFFFFF", "#BDEFE8", "#0E8C7E"),  # hijau tosca
    ("#FF6B6B", "#FFFFFF", "#FFD3D3", "#D94848"),  # coral
    ("#3B82F6", "#FFFFFF", "#CFE0FD", "#2563EB"),  # biru langit
    ("#8B5CF6", "#FFFFFF", "#E2D6FD", "#6D3FE0"),  # ungu lembut
    ("#F97316", "#FFFFFF", "#FED7B5", "#C2560C"),  # oranye
]
IKON_CADANGAN = ["📢", "🍱", "🤝", "📈", "✅", "🏫"]


def _gaya_palet(i: int) -> str:
    a, on, soft, gelap = PALET[i % len(PALET)]
    return f"--a:{a};--on:{on};--soft:{soft};--a-gelap:{gelap};--bayang:{a}55"


DEKO = ("<div class='deko b1'></div><div class='deko b2'></div><div class='deko b3'></div>"
        "<div class='deko dots'></div><div class='deko s1'>✦</div><div class='deko s2'>✦</div><div class='deko s3'>●</div>")


def _titik(aktif: int, total: int) -> str:
    return "<span class='titik'>" + "".join(
        f"<i class='{'on' if n == aktif else ''}'></i>" for n in range(1, total + 1)) + "</span>"


def _halaman(isi: str, kelas: str, gaya: str = "") -> str:
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{_css()}</style></head>"
            f"<body><div class='slide {kelas}' style='{gaya}'>{isi}</div></body></html>")


def _topbar(latar_gelap: bool) -> str:
    """Atas: logo di kiri, nama SPPG di kanan."""
    logo = _logo_html(putih=latar_gelap)
    kiri = f"<div class='logobar'>{logo}</div>" if logo else "<div></div>"
    return f"<div class='topbar'>{kiri}<span class='nama'>{_e(config.NAMA_AKUN)}</span></div>"


def _sumber(sumber: str, tambahan: str = "") -> str:
    return f"<span>Sumber: {_e(sumber)}{tambahan}</span>"


def _kanan_bawah(no: int, total: int, geser: bool = True) -> str:
    g = " &nbsp;<span class='geser'>Geser →</span>" if geser else ""
    return f"<span><span class='hal'>{no}/{total}</span>{g}</span>"


def bangun_html(naskah: dict, berita) -> list[str]:
    slides = naskah["slides"]
    total = len(slides) + 2
    sumber = naskah.get("sumber") or "bgn.go.id"
    tgl = berita.tanggal
    tgl_teks = f"{tgl.day} {BULAN_ID[tgl.month]} {tgl.year}" if tgl else ""
    halaman = []

    # Cover tanpa foto bila foto berita tidak ada / kurang layak (naskah: "cover_tanpa_foto": true)
    pakai_foto = bool(berita.gambar) and not naskah.get("cover_tanpa_foto")
    ilus = naskah.get("cover_ilustrasi")
    if ilus and (ROOT / ilus).exists():
        data = base64.b64encode((ROOT / ilus).read_bytes()).decode()
        latar = ("<div class='polos-bg'></div><div class='deko pb1'></div><div class='deko pb3'></div>"
                 f"<img class='deko ilus' src='data:image/svg+xml;base64,{data}'>")
    elif pakai_foto:
        latar = f"<div class='bg' style=\"background-image:url('{_e(berita.gambar)}')\"></div><div class='shade'></div>"
    else:
        ikon = [s.get("ikon") for s in slides if s.get("ikon")][:3] or ["🍱", "🏫", "✅"]
        latar = ("<div class='polos-bg'></div><div class='deko pb1'></div><div class='deko pb2'></div><div class='deko pb3'></div>"
                 + "".join(f"<div class='deko pik pik{n}'>{_e(k)}</div>" for n, k in enumerate(ikon, 1)))
    halaman.append(_halaman(
        f"{latar}<div class='inner'>"
        f"{_topbar(latar_gelap=True)}"
        f"<div class='judul'><span class='pill' style='font-size:26px;margin-bottom:32px'>{_e(naskah['label_cover'].upper())}</span><br><br>{_e(naskah['judul_cover'])}</div>"
        f"<div class='garis'></div><div class='tgl'>{_e(tgl_teks)}</div>"
        f"<div class='footer'>{_sumber(sumber)}{_kanan_bawah(1, total)}</div></div>",
        "cover",
    ))

    for i, s in enumerate(slides, start=1):
        ikon = (s.get("ikon") or IKON_CADANGAN[(i - 1) % len(IKON_CADANGAN)]).strip()
        halaman.append(_halaman(
            f"{DEKO}{_topbar(latar_gelap=False)}"
            f"<div class='kepala'><div class='badge'>{i}</div><div class='ikon'>{_e(ikon)}</div></div>"
            f"<div class='judul'><span>{_e(s['judul'])}</span></div>"
            f"<div class='kartu'><div class='teks'>{_e(s['isi'])}</div></div>"
            f"<div class='footer'>{_sumber(sumber)}<span>{_titik(i + 1, total)}<span class='geser'>Geser →</span></span></div>",
            "ceria isi", _gaya_palet(i - 1),
        ))

    ajak = ('<b>@' + _e(config.HANDLE_IG) + '</b>') if config.HANDLE_IG else '<b>akun kami</b>'
    halaman.append(_halaman(
        f"{DEKO}{_topbar(latar_gelap=False)}"
        f"<div class='label'>POIN PENTING</div><div class='poin'>{_e(naskah['poin_penting'])}</div>"
        f"<div class='ajak'><span class='em'>🥗</span><span>Ikuti {ajak} untuk info terbaru Program Makan Bergizi Gratis setiap hari. Bagikan ke keluarga &amp; teman!</span></div>"
        f"<div class='footer'>{_sumber(sumber, (' · ' + _e(tgl_teks)) if len(sumber) <= 20 else '')}{_titik(total, total)}</div>",
        "ceria tutup", _gaya_palet(0),
    ))
    return halaman


def _sesuaikan_ukuran_teks(page) -> None:
    """Kecilkan font isi bila teks terlalu panjang sehingga melewati footer."""
    page.evaluate("""() => {
      const s = document.querySelector('.slide');
      const f = document.querySelector('.footer');
      const t = document.querySelector('.teks, .poin, .cover .judul');
      if (!s || !f || !t) return;
      let size = parseFloat(getComputedStyle(t).fontSize);
      let guard = 0;
      while (s.scrollHeight > s.clientHeight + 1 && size > 24 && guard++ < 40) {
        size -= 2; t.style.fontSize = size + 'px';
      }
    }""")


def render(naskah: dict, berita, folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    hasil = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for i, doc in enumerate(bangun_html(naskah, berita), start=1):
            page.set_content(doc, wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            _sesuaikan_ukuran_teks(page)
            out = folder / f"slide_{i:02d}.jpg"
            page.screenshot(path=str(out), type="jpeg", quality=92)
            hasil.append(out)
        browser.close()
    return hasil
