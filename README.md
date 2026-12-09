# Sistem Verifikasi Keaslian Ijazah Berbasis Blockchain (Universitas Jenderal Soedirman)

Aplikasi web sistem keamanan data ijazah menggunakan **Custom Blockchain** dengan 3 lapis perlindungan kriptografi:
1. **SHA-256 Hash Chaining** — Setiap blok mengikat hash seluruh isi data + `previous_hash` blok sebelumnya.
2. **Proof of Work (PoW)** — Setiap blok ditambang hingga menghasilkan hash dengan awalan `000` (`difficulty = 3`).
3. **ECDSA Digital Signature (SECP256R1)** — Setiap data ijazah ditandatangani menggunakan *Private Key* universitas dan diverifikasi dengan *Public Key*.
4. **SHA-256 File Fingerprinting** — File PDF ijazah yang diterbitkan/diunggah dihitung hash SHA-256-nya agar modifikasi sekecil apa pun pada dokumen langsung terdeteksi.

## Cara Menjalankan Aplikasi (Di Laptop Sendiri maupun Setelah Clone dari GitHub)
1. Pastikan **Python 3.8+** sudah terpasang, lalu buka terminal/PowerShell di dalam folder `ijazah-blockchain`.
2. Pasang dependency (cukup sekali di laptop baru):
   ```powershell
   pip install -r requirements.txt
   ```
3. Jalankan server Flask:
   ```powershell
   python app.py
   ```
   *(Saat pertama kali dijalankan di laptop baru, aplikasi otomatis membuat kunci ECDSA, Genesis Block, dan 2 data contoh ijazah beserta PDF-nya.)*
4. Buka URL yang muncul di terminal pada browser (contoh: `http://127.0.0.1:8080`).

## Alur Demo untuk Video Presentasi
1. **Dashboard (`/`)**: Tunjukkan status blockchain `VALID`, total ijazah tercatat, dan Public Key universitas.
2. **Terbitkan Ijazah (`/terbitkan`)**: Input data mahasiswa baru $\rightarrow$ klik *Tandatangani, Mining & Catat ke Blockchain* $\rightarrow$ tunjukkan `nonce`, `hash`, `file_hash`, dan unduh file PDF ijazah yang otomatis dibuat.
3. **Verifikasi Ijazah (`/verifikasi`)**:
   - Mode 1: Cari nomor ijazah (mis. `IJZ-2026-001`) $\rightarrow$ status **IJAZAH ASLI & TERVERIFIKASI VALID**.
   - Mode 2: Unggah file PDF ijazah yang diunduh $\rightarrow$ sistem mencocokkan SHA-256 file dengan yang tercatat di blockchain.
4. **Validasi & Deteksi Perubahan Data (`/explorer`)**:
   - Awalnya seluruh blok berstatus hijau (**BLOK VALID**).
   - Klik **Simulasi Ubah Data (Tamper)** pada Blok #1 (mis. ubah IPK menjadi `4.00`) atau edit langsung `data/blockchain_data.json`.
   - Sistem langsung mendeteksi **MANIPULASI TERDETEKSI**, menunjukkan ketidaksesuaian *Hash Tersimpan vs Hash Hitung Ulang*, serta *Digital Signature* yang menjadi tidak sah.
   - Cek ulang nomor ijazah di halaman **Verifikasi** $\rightarrow$ muncul peringatan merah **DATA IJAZAH TERINDIKASI DIMANIPULASI**.
   - Klik **Pulihkan Snapshot Valid** untuk mengembalikan kondisi normal.
