# SAJAGAT Affiliate Video Maker 2.0.1

Masuk dari `AGENTS.md`. Paket ini memuat governance dan engine.

## Perbaikan 2.0.1

Baseline 2.0.0 `libfile_726f66dda880819196b9695fca30f587`, SHA256
`25345b9369a0f0537ec641de29abc80a78f972f60c5de8c0a2c9503e795733c2`.
2.0.0 meminta dua tampak badan secara default dan tidak punya tampak
kepala terpisah. 2.0.1 mewajibkan delapan tampak. Empat badan utuh dari
puncak kepala sampai telapak kaki dan empat close-up kepala. Setiap
kelompok memuat depan, kiri, kanan dan belakang. Satu PNG dibuat untuk
setiap karakter. Agen memilih detail aksesori dan ciri dari acuan serta
ekspresi dari naskah. Engine memeriksa kelengkapan, file dan hash.
Framing dan kemiripan orang diperiksa saat melihat gambar.

Untuk migrasi, buka `sheet-plan` di versi baru dan gunakan kembali panel
badan lama yang masih cocok. Lengkapi panel yang kurang lalu jalankan
`sheet-build --replace` untuk masing-masing karakter. Tinjau lembar
sebelum mencatat persetujuan baru. Bukti atau persetujuan yang terikat
pada lembar lama harus ditinjau ulang. Simpan proyek sebelum migrasi
untuk rollback bersama ZIP 2.0.0.

Tes regresi meliputi rencana panel badan dan kepala, detail opsional,
dua lembar untuk dua karakter, serta penolakan build dan review saat
satu gambar kepala hilang. Suite lokal mencakup 24 tes dengan fixture.
Generator gambar eksternal belum dijalankan untuk patch ini.

## Konteks rilis 2.0.0

Baseline kandidat 1.0.5 `libfile_7b12fac3a9cc81918703ec7d95a05454`,
SHA256 `e211599cab696372714c080eea406a87b293b9c5897c7e9812be9541c000b4bf`.
PAMUNGKAS ONE CURRENT 0.4.8 dipakai dengan hash terverifikasi dan
kit-check 215 berkas tanpa isu.

## Kontrak dan perubahan

- Lembar karakter dibuat sebelum review papan. Ketentuan tampak
  pada 2.0.1 dijelaskan di bagian perbaikan.
- Review menghasilkan satu papan 2 kolom × 3 baris per adegan dan
  satu ringkasan semua adegan. Kelompok adegan berbeda dari potongan
  render. Referensi Owner disimpan terpisah.
- Generator native dipakai di kedua jalur untuk setiap potongan.
  Close-up wajib pada giliran dialog di adegan beberapa karakter.
  Pada adegan solo, gunakan framing yang menjaga bibir terlihat dan
  sesuai aksi. Narasi yang diminta tetap native dan Bahasa Indonesia.
- `build-preview` merakit satu video minimal 5 detik dari awal timeline.
  Jika adegan awal pendek, pakai potongan berurutan hingga cukup.
  `finish-video` merakit master dari klip asli. Penilaian contoh
  mengikat hash video, sumber, gambar pembuka dan persetujuan papan.
- Musik yang diminta dibuat native jika kemampuan ada. Track dari luar
  hanya menjadi pengganti dengan alasan dan bukti CC0 atau public domain.
  Musik dipasang saat perakitan contoh dan master. CTA profesional tetap
  dipasang pada klip yang sudah dirender.

## Bukti dan batas

Suite CLI dan media lokal mencakup 23 tes. Fixture menguji pemilihan
panel, papan, contoh tepat 5 detik, gabungan adegan pendek, penguncian
render berikutnya, video statis dan MP4 manual, hash klip, dialog,
narasi, musik dan finishing kedua jalur. Fixture lokal hanya dipakai
untuk tes engine.

Engine memeriksa durasi, dimensi, track, contoh frame dan keterkaitan
berkas. Tinjau job asli untuk memastikan video benar-benar dihasilkan
dari frame yang dikirim. Pemeriksaan otomatis tidak membuktikan bahwa
klip bebas dari manipulasi foto atau bahwa bahasa dan bibir sudah tepat.
Uji native aktual dengan akun Owner belum dilakukan. Mulai dengan satu
contoh pembuka yang memakai pilihan musik Owner. Bandingkan karakter,
kamera, aksi, kata dan produk dengan semua papan yang disetujui.

## Migrasi dan rollback

Cadangkan proyek. Lembar lama dapat dirakit ulang sesuai panel yang
dibutuhkan. Isi enam panel tiap adegan dan review ulang papan. Ubah
narasi `POST` lama menjadi `NATIVE_NARRATION`. Isi bukti asli tiap
potongan dan buat ulang contoh melalui `build-preview`. Pertahankan
media lama dan gunakan ZIP resmi 1.0.4 atau kandidat 1.0.5 dengan
salinan proyek sebelum perubahan untuk rollback.
