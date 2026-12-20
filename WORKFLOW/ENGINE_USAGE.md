# Perintah engine

Gunakan Python 3, Pillow 10.1+ serta FFmpeg dengan ffprobe dan libx264.

- `init`, `affiliate-check`, `scaffold-scenes`, `scaffold-prompts`
  menyiapkan proyek, timeline dan rencana render.
- `sheet-plan` dan `sheet-build` memilih dan merakit gambar karakter.
- `owner-review` dan `owner-approve` mengelola tiga tahap persetujuan.
- `next-video --native-ready` mengeluarkan prompt potongan yang boleh
  dirender. `--preview` hanya mengeluarkan potongan pembuka.
- `build-preview` merakit contoh dari MP4 asli.
- `verify-native` memeriksa klip asli dan bukti. `finish-video` merakit
  master akhir. `finish-pro` hanya berlaku pada jalur profesional.
- `package` membuat ZIP blueprint tanpa video produksi.

Tambahkan `--project PROYEK` pada perintah yang memerlukan proyek.
