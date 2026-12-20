# Perubahan SAJAGAT AFFILIATE VIDEO MAKER

## 2.1.0

- Durasi bawaan turun dari 60 detik menjadi **20–30 detik**
  (maksimal 30; 20 untuk review ringkas) supaya hemat kuota/limit
  generator video Muse. Adegan bawaan 4–6 potongan × ±5 detik
  (hook, masalah/demo, manfaat, bukti, CTA).
- `init` engine kini berdefault `--duration 30` dan preset `30`;
  template config contoh 30 detik. Durasi lebih panjang hanya bila
  Owner eksplisit memintanya.

## 2.0.1

- Mewajibkan empat tampak seluruh badan dari kepala sampai kaki dan
  empat tampak dekat kepala, dalam satu lembar PNG per karakter.
- Menambah panel detail aksesori dan ciri karakter sesuai kebutuhan
  serta menolak lembar yang kehilangan masukan wajib saat review.

## 2.0.0

- Lembar karakter berdasarkan sudut dan ekspresi yang dipakai.
- Enam panel per adegan dan satu videoboard keseluruhan.
- Bukti native image-to-video untuk semua potongan dan contoh minimal 5 detik.
- Close-up penutur pada adegan beberapa karakter dan narasi native Bahasa Indonesia.
- Musik orisinal native jika tersedia, dengan fallback berlisensi.
- Perakitan master kedua jalur dari klip native dan CTA profesional.

## 1.0.5

- Memberi ruang untuk akting alami dan gerak kamera di shot dialog.
  Kolom opsional `performance_direction` membawa arahan singkat ke Muse.
- Menyimpan waktu dialog dalam data penilaian dan memberi Muse ruang
  mengatur tempo ucapan dalam klip.
- Mengurangi arahan visual yang berulang. Close-up pembicara saat
  bicara, dialog native, narasi, review dan CTA tetap berlaku.

## 1.0.4

- Menambahkan alur produksi iklan profesional dengan Muse Video untuk
  seluruh potongan dan mode `NATIVE_NARRATION` untuk narasi.
- Menjaga dialog close-up dan memungkinkan narasi serta dialog native
  pada potongan terpisah dalam satu iklan.
- Menambahkan desain CTA pada paket papan, animasi CTA pada master
  portrait atau landscape melalui `finish-pro`, dan pemeriksaan
  cahaya, framing, ritme serta audio pada Adegan 1.

## 1.0.3

- Mengunci proyek berdialog ke Muse Video dan menahan dispatch sampai
  kemampuan video dengan audio native tersedia di sesi agen.
- Memisahkan dialog karakter dan narasi. Memakai close-up satu pembicara
  per giliran dan menolak dialog karakter lewat audio post.
- Memeriksa bukti klip asli, job dan observasi ucapan serta bibir sebelum
  persetujuan Adegan 1. Menambahkan `verify-muse` untuk semua potongan dialog.

## 1.0.2

- Merakit satu `VIDEOBOARD.png` multipanel dari gambar storyboard proyek.
- Memasukkan PNG di ZIP penilaian dan mengikatnya pada persetujuan Owner.
- Meminta agent menunjukkan PNG langsung sebelum render.

## 1.0.1

- Menyertakan enam contoh videoboard asli dari Owner.
- Menampilkan videoboard per potongan pada penilaian papan adegan dan
  mengikat revisinya pada persetujuan sebelum video pertama.

## 1.0.0

- Menambahkan pertanyaan awal tentang produk, arah layar, suara,
  bahasa, narasi dan gaya.
- Mendukung produk dipakai, dipegang untuk diulas, didemokan atau tampil
  sendiri, dengan foto asli sebagai acuan tetap.
- Menambahkan perbandingan produk pada papan adegan dan video awal.
- Memeriksa ukuran Full HD sebelum video Adegan 1 ditunjukkan.
