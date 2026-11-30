"""Pengaturan utama. Ubah nilai di sini kalau perlu, tidak perlu menyentuh kode lain."""

# Nama akun yang tampil di slide
NAMA_AKUN = "SPPG Mekarsari 002"
# Handle Instagram (tanpa @), dipakai di slide penutup. ISI DENGAN USERNAME ASLI.
# Kalau dikosongkan, slide penutup menulis "Ikuti akun kami".
HANDLE_IG = ""

# Kategori berita BGN yang diambil (urutan tidak berpengaruh, yang terbaru dipilih)
SUMBER_BGN = [
    "https://www.bgn.go.id/news/berita/",
    "https://www.bgn.go.id/news/siaran-pers/",
]

# Hanya ambil berita yang terbit maksimal N hari terakhir
MAKS_UMUR_BERITA_HARI = 14

# Warna tema slide (biru navy + emas, senada identitas BGN)
WARNA = {
    "utama": "#0B2545",      # navy
    "utama_terang": "#13315C",
    "aksen": "#F2B705",      # emas
    "teks": "#FFFFFF",
    "teks_redup": "#C9D3E3",
}

# Model Claude untuk meringkas berita
MODEL_CLAUDE = "claude-opus-5-5"

HASHTAG_TETAP = [
    "#SPPGMekarsari002",
    "#MakanBergiziGratis",
    "#MBG",
    "#BadanGiziNasional",
    "#BGN",
]

# Versi Graph API Instagram
GRAPH_API_VERSION = "v21.0"
