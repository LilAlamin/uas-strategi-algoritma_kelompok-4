# Outline Slide Presentasi UAS Strategi Algoritma — SK-07
*(Maksimal 12 Slide — Disusun untuk 3 Anggota Kelompok, Alokasi 15 Menit Presentasi + 5 Menit Live Demo & Tanya Jawab)*

---

## Slide 1: Halaman Judul (Cover)
- **Judul:** SK-07: Penjadwalan Slot Ujian & Pengawas Mata Kuliah Tanpa Bentrok
- **Pendekatan:** Strategi Backtracking (CSP / Graph Coloring)
- **Mata Kuliah:** Strategi Algoritma (253A23W18) — Semester 3
- **Dosen Pengampu:** Retno Tri Vulandari, S.Si., M.Si
- **Anggota Kelompok:** [Nama & NIM Anggota 1, 2, 3] — Universitas Tiga Serangkai

## Slide 2: Latar Belakang & Rumusan Masalah *(Anggota 1)*
- Tantangan penjadwalan ujian: keterbatasan $k = 3$ sesi, bentrok dosen pengampu & irisan mahasiswa pengulang.
- Mengapa manual / coba-coba rawan bentrok dan tidak skalabel.
- 3 Rumusan Masalah: Pemodelan CSP/Graph Coloring, Tracing Manual + Persentase Pruning, Implementasi GUI & Analisis Kompleksitas.

## Slide 3: Formulasi Matematis CSP / Graph Coloring *(Anggota 1)*
- **Variabel:** $X = \{X_1, \dots, X_n\}$ (Mata Kuliah)
- **Domain:** $D = \{1, 2, \dots, k\}$ (Sesi Ujian, $k = 3$)
- **Kendala:** $X_i \neq X_j$ untuk setiap $(X_i, X_j) \in E$ (Dosen sama / Irisan mahasiswa)
- **Bounding Function:** `is_safe(X_i, s)` memangkas cabang secara dini (*pruning*).

## Slide 4: Justifikasi Pemilihan Strategi Backtracking *(Anggota 1)*
- **vs Brute Force:** Menghindari enumerasi $k^n$ (pada $n=20$, $3^{20} \approx 3{,}48 \times 10^9$ daun).
- **vs Greedy Coloring:** Greedy satu lintasan bisa gagal memenuhi batas $k = 3$ sesi; Backtracking menjamin solusi valid ditemukan jika ada.

## Slide 5: Dataset Uji Skala Kecil ($n = 6, k = 3$) *(Anggota 2)*
- Tabel 6 Mata Kuliah (`MK1`–`MK6`), Dosen, Pengawas, dan daftar konflik graf.
- Visualisasi Graf Konflik (tampilkan screenshot dari tab *Graf Konflik* GUI).

## Slide 6: Penelusuran Manual / Tracing Step-by-Step *(Anggota 2)*
- Ringkasan langkah 1–21 (ASSIGN, PRUNE, BACKTRACK, SOLVED).
- Highlight momen **Backtrack** pada `MK6` (S1, S2, S3 semua bentrok -> mundur ke `MK5` dan `MK4`).

## Slide 7: State-Space Tree & Perhitungan Pruning *(Anggota 2)*
- Diagram pohon status (*State-Space Tree*) dengan penandaan cabang *Pruned* & *Backtrack*.
- **Total Ruang Pencarian:** $\sum_{i=1}^{6} 3^i = 1.092$ simpul.
- **Simpul Dievaluasi:** $18$ simpul ($10$ *pruned*, $2$ *backtrack*).
- **Efisiensi Pruning:** $(1 - 18/1092) \times 100\% = \mathbf{98{,}35\%}$.
- **Solusi Optimal:** Sesi 1 (`MK1, MK5`), Sesi 2 (`MK2, MK6`), Sesi 3 (`MK3, MK4`).

## Slide 8: Arsitektur & Fitur Program GUI Python *(Anggota 3)*
- Dibangun dengan Python 3 (`tkinter` + `ttk` + `Canvas`, zero external dependencies).
- Fitur utama: Editor Live Demo (tambah/hapus MK & konflik), Visualisasi Graf Berwarna, Tabel Jadwal & Pengawas, Log Tracing Real-time, dan Benchmark Grafik.

## Slide 9: Hasil Uji Empiris & Analisis Big-O *(Anggota 3)*
- Tabel Benchmark ($n = 6, 15, 20, 25$):
  - $n=6$: BT `0,0172 ms` vs BF `0,0906 ms` (Pruning `98,35%`)
  - $n=15$: BT `0,0293 ms` vs BF `1562,90 ms` (Pruning `99,9999%`)
  - $n=20$: BT `0,0481 ms` vs BF `Timeout >2000 ms`
  - $n=25$: BT `0,0503 ms` vs BF `Timeout >2000 ms`
- Kompleksitas Waktu: Worst-case $O(k^n \cdot \deg(V))$, Average-case jauh lebih cepat berkat *pruning*. Ruang: $O(V + E)$.

## Slide 10: Kesimpulan & Demo Langsung *(Seluruh Anggota)*
- Ringkasan 3 poin kesimpulan utama.
- **Sesi Live Demo:** Menjalankan `app_gui.py` dengan input uji baru dari dosen penguji!
