# Penilaian bersama Owner

Perintah di bawah dijalankan dari root engine. Setelah Owner menyetujui
bahan yang dilihat, catat melalui `owner-approve --project PROYEK TAHAP
--code KODE`. Agen memakai kode secara internal.

## 1. Lembar karakter dan foto produk

Engine mewajibkan delapan panel terpisah. Empat tampak badan harus
memperlihatkan seluruh tubuh dari puncak kepala sampai telapak kaki.
Empat tampak kepala diambil dekat dengan seluruh kepala hingga pangkal
leher terlihat. Kedua kelompok memuat depan, samping kiri, samping
kanan dan belakang.

Gunakan `01_TIER0/SHEET_PLAN.json` untuk menambah panel sesuai karakter.
Contoh `{"CHAR_001":["aksesori-jam-tangan","detail-bekas-luka","ekspresi-tertawa"]}`.
Periksa foto acuan dan naskah. Sertakan detail aksesori yang dipakai dan
ciri atau barang yang melekat. Pilih ekspresi dan pose yang dibutuhkan
video. Engine memasukkan delapan panel wajib walau daftar tambahan kosong.

```sh
python3 ENGINE/sajagat.py sheet-plan --project PROYEK CHAR_001
python3 ENGINE/sajagat.py sheet-build --project PROYEK CHAR_001 --palette '#533821' '#CA9750' '#D5B768'
python3 ENGINE/sajagat.py owner-review --project PROYEK characters --out Lembar-Karakter.zip
```

Buat masing-masing panel dari potret acuan, lalu jalankan sheet-build.
Tunjukkan satu PNG lembar untuk setiap karakter. Periksa agar seluruh
badan masuk frame di empat tampak badan, kepala terpisah di empat tampak
kepala, serta identitas dan aksesori cocok. Jika proyek tanpa karakter,
tunjukkan foto asli produk.

## 2. Storyboard dan videoboard

Isi `06_HANDOFF/PENILAIAN.json` memakai contoh di
`TEMPLATES/PENILAIAN.example.json`. `scenes` mengelompokkan semua ID
potongan sesuai urutan. `scene_panels` memuat enam objek `path` dan
`note` untuk setiap nomor adegan. Simpan gambar di
`02_STORYBOARD/PANELS`. Isi `scene_references` bila ada gambar Owner di
`02_STORYBOARD/REFERENCES`. Isi pemeriksaan potongan dan produk.
Tandai `speaker_closeup` setelah melihat frame pembuka dan papan dialog
untuk adegan yang memuat beberapa karakter.

```sh
python3 ENGINE/sajagat.py owner-review --project PROYEK boards --out Semua-Papan-Adegan.zip
```

Tunjukkan `STORYBOARD-ADEGAN-01.png` dan semua nomor berikutnya, serta
`VIDEOBOARD.png`. Tunjukkan `CTA-PREVIEW.png` bila ada.

## 3. Satu video contoh pembuka

```sh
python3 ENGINE/sajagat.py build-preview --project PROYEK
python3 ENGINE/sajagat.py owner-review --project PROYEK first-video --out Contoh-Pembuka.zip
```

Isi `first_video` dan `product_first_video` untuk potongan dalam contoh.
Untuk iklan profesional tambahkan pemeriksaan cahaya, framing, ritme
dan audio di `professional_first_video`. Periksa kecocokan asli dengan
papan dan keluwesan gerak. Tunjukkan satu MP4 contoh dalam paket review.
Persetujuan membuka prompt untuk potongan tersisa. Perubahan bahan
memerlukan contoh dan persetujuan baru.
