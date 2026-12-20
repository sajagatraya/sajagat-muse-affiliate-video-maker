# SAJAGAT Affiliate Video Maker 2.1.0

Buka [alur produksi](WORKFLOW/AFFILIATE.md), [kontrak](PRODUCTION_CONTRACT.md)
dan [handoff](HANDOFF.md). CLI ada di `ENGINE/sajagat.py`.

0. **Durasi bawaan 20–30 detik — hemat kuota generator.** Paket ini
   merender lewat generator video Muse, jadi durasi = kuota limit
   harian yang terpakai. Bila Owner tidak menyebut durasi, targetnya
   **30 detik maksimal** (4–6 adegan/potongan render × ±5 detik:
   hook, masalah/demo, manfaat, bukti, CTA) atau **20 detik** untuk
   yang ringkas. Jangan membuat bawaan 60 detik/1 menit. Durasi lebih
   panjang hanya bila Owner eksplisit memintanya.
1. Konfirmasi produk, format, durasi (bawaan 20–30 detik di atas), format, jalur review amatir atau iklan profesional,
   dialog, narasi dan musik. Susun naskah. Buat lembar karakter lebih dulu
   jika ada karakter. Buat satu PNG per karakter berisi empat tampak
   seluruh badan dari puncak kepala sampai telapak kaki dan empat tampak
   dekat kepala. Kedua kelompok memuat depan, kiri, kanan dan belakang.
   Sertakan detail aksesori atau ciri yang melekat serta ekspresi yang
   dipakai di video. Tunjukkan lembar dan foto produk kepada Owner.
2. Buat enam gambar berbeda untuk setiap adegan. Rakit masing-masing
   menjadi storyboard 2 kolom × 3 baris dan buat satu videoboard ringkas
   semua adegan. Pakai papan Owner sebagai referensi bila tersedia.
   Tunjukkan papan, lalu catat persetujuan.
3. Gunakan generator video native yang tersedia pada sesi agen.
   Buat semua potongan dari gambar pembuka yang disetujui.
   Dilarang menyimulasikan video dengan animasi gambar diam, slideshow,
   pan/zoom pada foto, atau klip yang tidak berasal dari job native.
   Gunakan prompt potongan dan frame pembuka saat render. Beri Muse atau
   generator native lain ruang mengatur akting, kamera dan ritme.
4. Untuk adegan dengan beberapa pembicara, buat potongan close-up hanya
   wajah penutur setiap giliran. Dialog dibuat dengan audio native.
   Bila Owner meminta narasi luar gambar, gunakan suara native yang
   profesional, realistis dan berbahasa Indonesia. Bila Owner meminta
   musik, buat musik orisinal dengan kemampuan native yang tersedia.
   Gunakan track berlisensi dari luar jika kemampuan native tidak tersedia.
5. Gunakan `build-preview` dan kirim satu contoh pembuka minimal 5 detik.
   Jika potongan awal pendek, gabungkan dengan potongan berurutan.
   Setelah Owner menyetujui video itu, lanjutkan render dan gunakan
   `finish-video` untuk merakit master. Tonton hasil sebelum mengirim.

Catat keputusan yang benar-benar diberikan Owner. Periksa identitas
karakter, produk, ucapan dan gerak bibir dari media aktual.
