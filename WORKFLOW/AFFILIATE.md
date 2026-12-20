# Alur produksi affiliate

## Brief dan lembar karakter

Buka kontrak di root ZIP. Gunakan `affiliate-check` untuk memeriksa foto
produk asli dan pilihan Owner. Pilih `style: ugc` untuk review amatir atau
`style: professional` untuk iklan profesional. Pilih portrait 1080×1920
atau landscape 1920×1080. Pilihan `speech` adalah `silent`, `on_camera`,
`narration`, atau `both`. Narasi selalu Bahasa Indonesia. Untuk dialog
gunakan bahasa yang diminta Owner.

**Durasi bawaan 20–30 detik, maksimal 30** — paket ini memakai
generator video Muse, jadi durasi langsung memakan kuota limit
harian. Bila Owner tidak menyebut durasi, buat target 30 detik
(4–6 adegan × ±5 detik: hook, masalah/demo, manfaat, bukti, CTA)
atau 20 detik untuk review ringkas. Lebih dari 30 detik hanya bila
Owner eksplisit meminta. Lihat [DURATION_PLANNING.md](DURATION_PLANNING.md).

Tulis naskah dengan aksi, manfaat produk yang bisa dibuktikan dan CTA
jika diminta. Untuk karakter, buat potret dan satu lembar per karakter berisi empat tampak badan kepala sampai
kaki, empat tampak dekat kepala, serta aksesori dan ekspresi yang dipakai. Untuk produk tanpa karakter, tunjukkan
foto produk. Dapatkan persetujuan tahap `characters`.

## Papan adegan

Kelompokkan potongan render sebagai adegan cerita. Buat enam gambar
berurutan per adegan dari pembuka sampai akhir. Papan Owner dapat menjadi
referensi. Simpan keenam gambar per adegan terpisah dari frame pembuka
generator. Lihat [data papan](OWNER_REVIEW.md).

`owner-review boards` mengeluarkan satu PNG 2×3 untuk setiap adegan dan
satu `VIDEOBOARD.png` yang memuat satu kartu per adegan. Tunjukkan semua
gambar itu sebelum meminta persetujuan papan. Pada iklan profesional
tunjukkan juga preview CTA jika diminta.

## Contoh dan master

Gunakan `next-video --native-ready` setelah memastikan generator native
aktif. Render hanya potongan pembuka yang diizinkan. Gunakan foto produk
dan potret sebagai acuan sesuai slot alat. Kirim frame pembuka tunggal
per potongan. Jika ada beberapa pembicara, gunakan close-up terpisah
untuk setiap giliran. Baca [serah-terima render](RENDER_HANDOFF.md).

Simpan klip native asli dan catat bukti. Jalankan `build-preview` untuk
merakit satu contoh pembuka minimal lima detik. Tonton dengan suara dan
cek karakter, produk, akting dan gerak kamera, kata serta gerak bibir.
Gunakan `owner-review first-video` untuk menampilkan satu MP4 contoh dan
papan pembanding. Tunggu persetujuan. Jika perlu mengulang, pakai
`next-video --native-ready --preview` untuk membuka ulang potongan contoh.

Sesudah contoh disetujui, jalankan `next-video --native-ready` untuk
potongan tersisa. `verify-native` memeriksa sumber dan catatan seluruh
potongan. `finish-video` merakit master dari klip native dan musik yang
diminta. Untuk iklan profesional, engine juga memasang CTA yang telah
disetujui pada penutup. Tonton dan dengarkan master sebelum dikirim.

Simpan musik di `00_BRIEF/MUSIC` bila diminta. Isi `music_requested: true`
dan catat `path` serta `sha256` di objek `music`.

- Buat musik orisinal secara native jika sesi mendukungnya. Isi
  `origin: NATIVE_GENERATED`, `generator`, `job_ref`,
  `original_music: true` dan `usage_allowed: true` setelah diperiksa.
  Buat musik latar orisinal sesuai brief dan sisakan ruang untuk suara.
- Jika alat tidak bisa membuat musik, isi `origin: LICENSED_FALLBACK`,
  `native_unavailable_reason`, `source` dan `license` berupa `CC0`
  atau `PUBLIC_DOMAIN`. Periksa bahwa izin mencakup rekaman itu.

Bila Owner tidak meminta musik, gunakan `false` dan `null`. Simpan
musik terpisah dari klip video native agar levelnya bisa diatur dan
dialog tetap jelas.
