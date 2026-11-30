# Auto-posting Carousel Info BGN — SPPG Mekarsari 002

## Cara kerjanya

1. **Setiap hari pukul 05.00 WIB**, GitHub Actions mengambil berita terbaru dari bgn.go.id (Berita & Siaran Pers) yang belum pernah dipakai.
2. Claude meringkas berita itu menjadi naskah carousel: cover, 4–6 slide isi, slide "Poin Penting", dan caption.
3. Sistem membuat gambar 1080×1350 (rasio 4:5), menyimpannya di folder `drafts/`, lalu **membuka Issue di GitHub** berisi pratinjau slide dan caption. GitHub mengirim notifikasi ke HP atau email kamu.
4. Kamu membalas di Issue itu:
   - `/posting` → carousel langsung terposting ke Instagram, lalu link postingannya dibalas di Issue.
   - `/batal` → draft dibatalkan dan tidak diposting.

Kalau hari itu tidak ada berita BGN baru, sistem tidak membuat draft.

Contoh hasilnya ada di folder `contoh/hasil/`.

---

## Persiapan (sekali saja)

### 1. API key Claude (untuk meringkas berita)
1. Buka https://console.anthropic.com, lalu daftar atau masuk.
2. Isi saldo di menu **Billing**.
3. Buka menu **API Keys** → **Create Key**, lalu salin key-nya.

Perkiraan biaya: sekitar Rp1.000–1.500 per draft, atau ±Rp30.000–45.000 per bulan.
Tanpa API key sistem tetap jalan, tapi naskahnya hanya berupa potongan kalimat dari berita dan hasilnya kurang rapi.

### 2. Token Instagram (Meta Graph API)
Syarat: akun IG SPPG sudah **Business/Creator** dan **terhubung ke Facebook Page**.

> Menu Meta sering berubah. Nama menunya bisa sedikit berbeda dari panduan ini, tapi langkahnya sama.

1. Buka https://developers.facebook.com → **My Apps** → **Create App**, lalu pilih tipe **Business**.
2. Di dalam app, tambahkan produk **Instagram** (Instagram API dengan Facebook Login).
3. Buka https://business.facebook.com → **Settings** → **Users → System users** → **Add**, lalu buat dengan peran Admin.
   - Klik **Assign assets**: centang Facebook Page SPPG, akun Instagram-nya, dan app yang baru dibuat.
   - Klik **Generate new token**, pilih app tadi, set **Token expiration: Never**, lalu centang izin berikut:
     `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`, `business_management`.
   - Salin tokennya. Ini nilai **IG_ACCESS_TOKEN**.
4. Cari **IG_USER_ID** lewat https://developers.facebook.com/tools/explorer:
   - Tempel token di kolom Access Token.
   - Jalankan `me/accounts?fields=name,instagram_business_account`.
   - Angka di dalam `instagram_business_account.id` adalah **IG_USER_ID**.

### 3. Isi rahasia di GitHub
Buka repo di GitHub → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**. Buat tiga secret:

| Nama | Isi |
|---|---|
| `ANTHROPIC_API_KEY` | API key dari langkah 1 |
| `IG_USER_ID` | ID dari langkah 2.4 |
| `IG_ACCESS_TOKEN` | Token dari langkah 2.3 |

Isi secret tidak bisa dilihat siapa pun, termasuk walaupun repo-nya public.

### 4. Sesuaikan pengaturan
Edit file `config.py` di GitHub (klik ikon pensil):
- `HANDLE_IG`: username IG asli SPPG, tanpa @. Muncul di slide penutup.
- `WARNA`: warna tema slide.
- Hashtag tetap.

Logo mitra (BUMDes, Yayasan, BGN, BNSP, SLHS, HUT RI 81) sudah terpasang di **`assets/logo.png`**. Logo tampil polos di kiri atas setiap slide, dan nama SPPG ada di kanan atas. Di slide berlatar gelap (cover dan slide isi), bagian logo yang berwarna hitam otomatis diubah jadi putih supaya terbaca. Di slide penutup yang berlatar kuning, logo tampil dengan warna asli. Untuk mengganti logo, upload file PNG baru berlatar transparan dengan nama yang sama.

### 5. Uji coba pertama
1. Buka tab **Actions** → **Buat draft carousel harian** → **Run workflow**.
2. Tunggu 2–3 menit sampai Issue baru muncul di tab **Issues**.
3. Cek slide dan caption. Kalau sudah oke, balas `/posting`.

---

## Sehari-hari
- Cek notifikasi GitHub tiap pagi, lalu balas `/posting` atau `/batal`. Bisa dari aplikasi **GitHub Mobile**.
- Hanya pemilik atau kolaborator repo yang bisa memicu posting. Komentar dari orang lain diabaikan.

## Revisi
- **Caption:** buka `drafts/<tanggal>/caption.txt` di GitHub → edit → Commit, lalu balas `/posting`.
- **Isi slide:** balas `/batal`, lalu jalankan workflow **Buat draft carousel harian** secara manual dengan mengisi kolom *URL berita* (berita yang sama). Naskah baru akan dibuat ulang.
- **Ganti jam pembuatan draft:** ubah baris `cron` di `.github/workflows/buat-draft.yml`. Jamnya dalam UTC, jadi WIB dikurangi 7 jam.

## Kalau ada masalah
- Kalau posting gagal, pesan errornya dibalas otomatis di Issue.
- Error yang paling sering: token kedaluwarsa atau izin token kurang. Buat ulang token di langkah 2.3, perbarui secret `IG_ACCESS_TOKEN`, lalu balas `/posting` lagi.
- Repo harus **public** karena Instagram mengambil gambar dari alamat publik GitHub. Yang tersimpan di repo hanya gambar slide dan naskah, bukan data rahasia.
