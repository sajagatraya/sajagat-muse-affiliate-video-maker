# SAJAGAT Affiliate Video Maker 2.0.1

**⬇️ [Download di sini](https://github.com/pribadimartabat2/sajagat-muse-affiliate-video-maker/archive/refs/heads/main.zip)**

Unduh file ZIP dari tautan di atas, lalu berikan/unggah file ZIP itu ke Muse dan minta Muse memasang serta memakainya mengikuti bagian **Cara Menggunakan dengan Muse** di README ini.

**Nama resmi:** SAJAGAT Affiliate Video Maker 2.0.1

**Jenis:** PROGRAM / aplikasi — punya mesin Python sendiri (`ENGINE/`) yang menjalankan produksi video afiliasi; dokumen-dokumen di paket ini adalah manual pengoperasiannya.

**Fungsi:** Menyiapkan dan menjalankan produksi video afiliasi — jalur review amatir dan jalur iklan profesional. Alurnya: menyusun naskah, membuat lembar karakter, membuat papan storyboard 2×3 untuk tiap adegan dan satu videoboard keseluruhan, meminta persetujuan Owner (termasuk contoh pembuka minimal lima detik), merender setiap potongan melalui generator native image-to-video yang tersedia pada sesi agen, lalu menyusun master, mencampur musik bila diminta, dan menambahkan CTA pada klip yang sudah dirender.

## Isi Paket

| Isi | Untuk apa |
|---|---|
| `AGENTS.md` | Titik masuk program — buka ini pertama kali; merangkum seluruh alur produksi |
| `ENGINE/` | Mesin Python-nya: CLI `sajagat.py` plus modul `affiliate.py`, `owner.py`, `professional.py`, `render.py`, `sheets.py`, `native_media.py`, `videoboard.py` |
| `WORKFLOW/` | Manual alur kerja: `AFFILIATE.md` (alur produksi), pipeline, perencanaan durasi, pemakaian engine, review Owner, serah-terima render |
| `GOVERNANCE/` | Aturan yang mengikat: dialog & gerakan mulut, pemotongan dialog, asal-usul & batas kemampuan |
| `PRODUCTION_CONTRACT.md` | Kontrak produksi yang harus dipatuhi setiap pekerjaan |
| `TEMPLATES/` | Template siap isi: brief, register & lembar karakter, ledger kontinuitas/dialog, timeline adegan, storyboard, konfigurasi proyek |
| `EXAMPLES/` | Contoh hasil: papan videoboard afiliasi (6 gambar) dan satu foto uji |
| `TESTS/` | Pengujian engine (`test_affiliate.py`) |
| `PACKAGING/` | Aturan kelengkapan dan spesifikasi ZIP proyek |
| `README.md` | Penjelasan paket (isi asli ada di bawah bagian ini) |
| `HANDOFF.md`, `CHANGELOG.md`, `SHA256SUMS.txt` | Serah-terima, catatan perubahan, dan daftar hash keutuhan paket |

## Cara Menggunakan dengan Muse

1. Unduh ZIP paket ini (tombol download di atas), lalu berikan/unggah file ZIP itu ke Muse.
2. Minta Muse mulai dari `AGENTS.md` — itu titik masuk resmi paket ini. Dari sana Muse diarahkan ke alur produksi `WORKFLOW/AFFILIATE.md`, kontrak `PRODUCTION_CONTRACT.md`, dan `HANDOFF.md`. CLI programnya ada di `ENGINE/sajagat.py`. Paket ini tidak menulis langkah instalasi terpisah di luar alur itu; Muse mengikuti dokumen paketnya sendiri.
3. Sampaikan produk dan jalur yang Anda mau (review amatir atau iklan profesional), termasuk dialog, narasi, dan musik. Muse akan menyusun naskah, membuat lembar karakter dan papan storyboard, menunjukkannya kepada Anda untuk persetujuan, membuat contoh pembuka minimal 5 detik, dan hanya melanjutkan setelah Anda menyetujui.

Contoh permintaan yang bisa Anda ketik ke Muse:

- *"Pakai SAJAGAT Affiliate Video Maker ini. Buka AGENTS.md dulu, lalu siapkan video review amatir untuk produk [nama produk saya]: susun naskahnya dan buat lembar karakternya, tunjukkan ke saya sebelum lanjut."*
- *"Pakai program ini untuk membuat iklan profesional produk [nama produk saya]. Ikuti kontrak produksinya, buat papan storyboard 2×3 tiap adegan dan contoh pembuka 5 detik untuk saya setujui."*

---

# SAJAGAT Affiliate Video Maker 2.0.1

Paket governance dan engine untuk review amatir dan iklan profesional.
Mulai dari [AGENTS.md](AGENTS.md). Paket menyiapkan lembar karakter,
papan 2×3 untuk tiap adegan, satu videoboard keseluruhan, dan alur
persetujuan contoh pembuka minimal lima detik. Agen merender setiap
potongan melalui generator native image-to-video yang tersedia.

Penyusunan master, pencampuran musik bila diminta, dan CTA dilakukan
pada klip yang sudah dirender. Detail penggunaan ada di
[WORKFLOW/AFFILIATE.md](WORKFLOW/AFFILIATE.md).
