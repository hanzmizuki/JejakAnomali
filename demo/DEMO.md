# Skrip Demo JejakAnomali

Semua fail ada dalam [`demo/files/`](files/). Semua teks untuk copy-paste ada dalam
[`files/mesej_demo.txt`](files/mesej_demo.txt). Setiap keputusan di bawah **dah diuji
dengan app sebenar**, dan `tests/test_demo_cases.py` akan gagal kalau ada yang berubah.

> Nama, nombor dan domain semuanya rekaan. Domain scam sengaja dibuat palsu.

---

## 0. Persediaan (5 minit sebelum naik pentas)

1. Hidupkan server **dengan `--reload`**. Tanpa `--reload`, server terus guna kod lama:
   ```powershell
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
   ```
2. Semak semua case masih betul (patut keluar **19/19**):
   ```powershell
   python -m demo.make_demo --check
   ```
3. Semak AI dan Spamhaus berfungsi (perlu internet + API key dalam `.env`). Patut keluar
   **"AI sedia untuk demo."** dan **"Spamhaus sedia untuk demo."**:
   ```powershell
   python -m demo.make_demo --live
   ```
   Kalau baru ubah `.env`, **restart server**. `--reload` tak baca semula `.env`.
   Kalau Spamhaus "tidak dapat disemak": Wi-Fi tempat itu guna DNS awam (8.8.8.8 / 1.1.1.1)
   yang Spamhaus sekat. Guna hotspot telefon.
4. Buka `http://127.0.0.1:8000` dan tekan **Ctrl+Shift+R** supaya tiada fail lama dalam cache.
5. **Tetapan → Padam data** supaya Sejarah bermula kosong.
6. Buka `demo/files/` dalam File Explorer, sedia untuk drag & drop.
7. Pilihan: buka gambar QR pada telefon lain dan imbas dengan kamera laptop.

---

## 1. Halaman utama (30 saat)

- Tunjuk tajuk, 4 kad fungsi, dan butang **Kena scam? 997**.
- **Cakap:** "Mesej ragu-ragu? Tampal, kami beritahu dalam bahasa mudah: penipuan atau tidak, kenapa, dan apa perlu buat."

## 2. Mesej (2 minit): mula dengan yang paling biasa

Pergi **Semak → Mesej**. Copy dari `mesej_demo.txt`.

| # | Mesej | Keputusan | Apa nak tunjuk |
|---|---|---|---|
| M1 | Maybank "akaun disekat dalam 24 jam" + `maybank2u-secure.top` | 🔴 **Penipuan! 85** | Bahagian mesej yang ditanda, 3 sebab, butang Semak Mule & 997 |
| M6 | SMS **TAC sebenar** Maybank | ✅ **Selamat 4** | **Paling penting:** app tak tuduh SMS bank betul. Tanda "jangan kongsi TAC" dikenal sebagai amaran bank, bukan permintaan |
| M3 | "Mak, ni nombor baru adik… transfer RM800… jangan call" | 🟠 **Berkemungkinan 55** | Tiada link langsung pun dikesan. Tunjuk sebab "nombor baru + minta wang" |
| M2 | Macau scam "akaun selamat… jangan beritahu keluarga" | 🟠 **Berkemungkinan 62** | Corak tempatan: IPD, akaun keldai, akaun selamat |

Simpan untuk soalan juri: **M4** job scam (🟠 55), **M5** kad kahwin `.apk` (🟠 62), **M7** notis LHDN sebenar (✅ 0).

**Cakap:** "Penipu guna format bank sebenar macam 'RM0 Maybank'. Kami tak cuma cari perkataan. Kami lihat gabungan: domain palsu + desakan + minta kod."

## 3. Pautan (1 minit): kes sebenar yang dilaporkan

**Semak → Pautan**

| # | Pautan | Keputusan |
|---|---|---|
| L1 | `https://tng-h18.rewardh5.web.id/` | 🔴 **Penipuan! 80** |
| L2 | Pautan Money Packet TNG **sebenar** (`cdn.tngdigital.com.my/…`) | ✅ **Selamat 0** |

Kalau ada masa: **L3** `maybank2u-secure.web.app` (🔴 80) dan **L4** laman Maybank2u sebenar (✅ 0).

Skrol ke kad **"Siapa yang semak"**. Untuk L1, baris Spamhaus tunjuk **"1 domain disemak · tidak disenaraikan"**.
Kemudian semak **H1** `https://dbltest.com/`: 🟠 **Berkemungkinan 55**, baris Spamhaus merah
**"dbltest.com disenaraikan: spam"**. (Ini domain ujian rasmi Spamhaus, sentiasa disenaraikan.)

**Cakap:** "Setiap pautan kami semak dengan **Spamhaus**, senarai hitam domain antarabangsa. Tapi perasan:
link TNG palsu tadi **tidak** ada dalam Spamhaus. Laman penipuan baharu belum dilaporkan sesiapa.
Sebab itu rule kami yang tangkap dia, bukan senarai hitam."

**Cakap:** "Money Packet sebenar hanya di `cdn.tngdigital.com.my`. Yang ini di `.web.id`, hosting percuma yang sesiapa boleh buat dalam 2 minit. Kami tunjuk 'domain sebenar' supaya pengguna nampak sendiri."

## 4. Kod QR (2 minit): kekuatan utama

**Semak → Kod QR**, kemudian drag gambar dari `demo/files/`:

| # | Fail | Keputusan |
|---|---|---|
| Q1 | `qr_fake_tng_packet.png` | 🔴 **Penipuan! 80**. Link dalam QR ditunjuk sebagai teks selamat (`hxxps://…[.]web[.]id`) |
| Q2 | `qr_real_tng_packet.png` | ✅ **Selamat 0** |
| Q3 | `qr_duitnow_ok.png` | Kad pembayaran: **Penerima KEDAI MAKAN ALI · MYR 12.50 · Checksum sah** |
| Q4 | `qr_duitnow_tampered.png` | Kad pembayaran: **Checksum TIDAK sah**, penerima **ZAKI TRADING SB**, amaran merah **"Jangan bayar"** |

**Cakap untuk Q3 → Q4:** "Penipu tampal pelekat QR sendiri atas QR kedai. Kami baca nama penerima **sebelum** anda bayar, dan semak checksum. Kalau QR diubah, checksum rosak dan kami beri amaran."

## 5. Screenshot (1 minit): untuk orang tua

**Semak → Screenshot**, kemudian drag gambar:

| # | Fail | Keputusan |
|---|---|---|
| S1 | `shot_whatsapp_job.png` | 🟠 **Berkemungkinan 55** (kerja part-time) |
| S2 | `shot_sms_parcel.png` | 🔴 **Penipuan! ~81** (Pos Laju palsu) |

**Cakap:** "Mak ayah tak perlu copy-paste. Ambil screenshot, muat naik. Teks dibaca **dalam telefon sendiri** dan gambar tak dihantar ke server."
(Kali pertama, OCR ambil beberapa saat untuk muat.)

## 6. E-mel `.eml` (30 saat)

**Semak → Mesej → Fail e-mel (.eml)**, kemudian pilih `email_maybank_palsu.eml`.
Keputusan: 🔴 **Penipuan! 100**. Paparan nama "Maybank2u" tapi SPF/DKIM/DMARC gagal, dan Reply-To pergi ke domain lain.

## 7. AI tangkap scam yang rule terlepas (1–2 minit)

Tampal mesej ini (scam sewa rumah). Rule kami **belum** kenal corak ini:

```
Rumah sewa RM800 sebulan dekat LRT. Deposit 1 bulan sahaja. Berminat? Perlu bank in deposit dulu sebelum viewing untuk tempah, lepas tu barulah boleh datang tengok rumah minggu depan.
```

Butang tunjuk **"Menyemak dengan AI…"** 2–5 saat. Keputusan: 🟡 **Berhati-hati, 30**.

- Kad **"Siapa yang semak"**: Peraturan **Skor 0**, Spamhaus **tiada pautan**, AI **Penipuan · ~85–93%**.
- Kad **"Pendapat AI"**: penjelasan dan tanda yang AI jumpa (contoh: "Minta deposit sebelum viewing").

**Cakap:** "Tiga lapisan buat keputusan bersama: **rule** kami (laju, sama setiap kali, boleh diterangkan),
**Spamhaus** untuk pautan, dan **AI** untuk scam jenis baharu. Kami hadkan AI dengan ketat:"
- **Data peribadi dibuang dulu** (telefon, IC, akaun, kod) sebelum dihantar ke AI.
- **AI cuma boleh naikkan amaran, tak boleh turunkan.** Kalau penipu tulis "mesej ini selamat" dalam mesej, amaran rule kekal.
- **AI gagal atau lambat (lebih 8 saat)?** App terus guna keputusan rule.

**Kemudian, "Keputusan salah?"** Buka panel itu, pilih **Penipuan**, tick setuju, tekan **Hantar laporan**.
Tunjuk kotak **"Ini sahaja yang disimpan"**: nombor telefon, IC, akaun dan kod dibuang dulu.

**Cakap (jujur):** "AI cuma beri kuning. Laporan macam ni masuk ke dataset kami, dan kami tulis rule supaya
lain kali jadi merah. Pada mesej baharu yang kami tak pernah guna untuk latih, rule sahaja tangkap separuh;
dengan AI, kesemua 7 scam yang rule terlepas ditangkap. Pada 62 mesej sebenar, AI tak beri amaran palsu."
(Semak nombor terkini dengan `python -m tools.evaluate tests/corpus/holdout.jsonl --ai` sebelum demo.)

**Kalau juri tanya "kenapa tak guna AI sahaja?"** AI boleh silap, keputusannya berubah-ubah, dan perlu internet
serta kos. Rule jadi asas yang stabil, dan AI tambah liputan.

> Kalau AI tak jawab masa demo (internet putus), baris AI tunjuk "Tidak tersedia sekarang". Cakap:
> "Ini sebab rule kekal sebagai hakim: app masih berfungsi tanpa AI." Teruskan ke langkah 8.

## 8. Belajar → Kuiz (1 minit)

**Belajar → "Penipuan atau Bukan?" → Mula**. Jawab 2–3 soalan dan tunjuk penanda bernombor + penjelasan.
**Cakap:** "Bukan cuma alat. Kami ajar orang kenal tanda-tanda sendiri, dan boleh kongsi kuiz dengan keluarga."

## 9. Sejarah & Tetapan (30 saat)

- **Sejarah**: semua semakan tadi ada di sini. Disimpan **dalam pelayar sahaja**.
- **Tetapan**: tekan **Aa** ke A++ (tulisan besar untuk warga emas), tukar tema terang/gelap, tukar **BM ↔ EN**.

## 10. Mod Pro (1 minit): untuk IT / SOC

**Mod Pro → Muat naik CSV / log**, kemudian pilih `log_serangan_akaun.csv`. Atau tekan **Muat contoh log**.
Keputusan: **brute_force.burst** (6 cubaan gagal) → **brute_force.takeover** (berjaya masuk) → **travel.off_hours** (pukul 2 pagi), ditunjuk sebagai garis masa insiden.

---

## Kalau ada yang tak jalan masa demo

| Masalah | Sebab biasa | Buat |
|---|---|---|
| Link palsu keluar "selamat" | Server lama tanpa `--reload` | Restart server (langkah 0.1), kemudian Ctrl+Shift+R |
| Paparan lama / tak berubah | Cache pelayar | Ctrl+Shift+R |
| Screenshot lambat | OCR baru muat kali pertama | Tunggu 5–10 saat. Lepas tu laju |
| Keputusan lain dari jadual ni | Rule berubah lepas skrip ditulis | `python -m demo.make_demo` untuk lihat nombor terkini |
| Baris AI tiada / "Tidak tersedia" | Tiada API key, server dihidupkan sebelum `.env` diubah, atau tiada internet | Semak `.env`, restart server, kemudian `python -m demo.make_demo --live` |
| Mesej sewa rumah masih "selamat" | AI lambat (lebih 8 saat) / rule kini sudah tangkap mesej tu | Cuba sekali lagi. Kalau rule dah tangkap, guna scam lain yang masih terlepas |
| Spamhaus "tidak dapat disemak" | Wi-Fi guna DNS awam (Google / Cloudflare) yang Spamhaus sekat | Tukar ke hotspot telefon. App tetap jalan guna rule + AI |
