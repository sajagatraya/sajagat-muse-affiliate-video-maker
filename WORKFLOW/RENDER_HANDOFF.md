# Serah-terima render native

Gunakan generator image-to-video native sesi agen. Di Muse, gunakan
Muse Video. Jika menggunakan platform native lain, isi
`native_generator` di brief dengan identitas alat aktif. Konfirmasi
akses yang nyata, lalu jalankan `next-video --native-ready`.
Hentikan render bila kemampuan native yang diperlukan tidak tersedia.

## Masukan per potongan

- Simpan gambar pembuka di `03_PROMPTS/START_FRAMES/SCnnn.png` atau JPG/WebP.
  Catat path dan SHA256 dalam `RENDER_PLAN.json`. Gunakan gambar tunggal.
  Kolase papan dan lembar karakter dipakai sebagai rujukan manusia.
- Isi `cast` sesuai orang yang terlihat dan sama dengan continuity
  ledger. Untuk dialog, satu baris per giliran dan hanya penutur
  terlihat. Jika adegan memuat beberapa karakter, gunakan close-up. Gunakan `performance_direction` opsional untuk akting
  dan gerak kamera alami. Pakai `visual_direction` untuk mode lain.
- Bagi dialog dan narasi ke potongan berbeda. Ledger menyimpan kata
  yang diucapkan, pembicara dan waktu. Pastikan baris selesai sebelum cut.

| Mode | Kontrak |
| --- | --- |
| `NATIVE_SOLO` | Satu penutur, dialog native, bibir terlihat. Close-up wajib di adegan beberapa karakter. |
| `NATIVE_NARRATION` | Satu baris `NARRATOR` native dalam Bahasa Indonesia. Gambar produk tanpa karakter. |
| `SILENT` | Tanpa ucapan. Hasil video tetap berasal dari generator native. |

## Bukti per potongan

Simpan file asli di `07_VIDEO/MUSE_RAW/SCnnn.mp4`. Nama folder berlaku
untuk semua generator. Jangan timpa klip asli dengan hasil edit.
Dalam `muse_renders` pada `06_HANDOFF/PENILAIAN.json`, catat:

- `generator` sesuai dispatch, `job_ref` yang dapat diperiksa,
  `image_sha256` dari frame yang benar-benar dikirim, dan `source_sha256`
  dari MP4 asli.
- `native_image_to_video`, `motion_verified`, `music_absent` bernilai
  `true` setelah memeriksa job dan memutar klip.
- Jika ada ucapan, isi `audio_source: NATIVE_ORIGINAL`, `speaker_id`
  sesuai ledger dan `heard_text` dari kata yang terdengar.
- Untuk dialog, catat `speaker_visible`, `lip_sync` dan
  `mouth_still_outside_dialogue`. Ekspresi alami boleh. Periksa bahwa
  tidak ada artikulasi tambahan di luar dialog. Untuk adegan dengan beberapa karakter,
  catat juga `speaker_closeup`.
- Untuk narasi, catat `narrator_offscreen`, `indonesian_narration` dan
  `professional_voice` setelah mendengar bahasa, pelafalan dan tempo.

Engine memeriksa berkas, hash, durasi, orientasi, contoh frame dan
keberadaan audio. Catatan harus berasal dari pemutaran dan job yang
benar-benar terlihat. Pengujian lokal tidak bisa mengautentikasi job
eksternal atau menentukan sendiri apakah video adalah simulasi dari
gambar diam. Tolak hasil yang terlihat seperti itu saat meninjau job.
