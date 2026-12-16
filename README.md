# UAS Strategi Algoritma — Studi Kasus SK-07 (Kelompok 4)

**Penjadwalan Slot Ujian & Pengawas Mata Kuliah Tanpa Bentrok**  
Pendekatan Strategi: **Backtracking (Constraint Satisfaction Problem / Graph Coloring)**  
Program Studi Informatika (S1) — Universitas Tiga Serangkai (Semester Gasal 2026/2027)

## Struktur File
- `solver.py` — Algoritma inti `solve_backtracking`, fungsi pembatas `is_safe`, pembanding `solve_brute_force`, serta pembangkit dataset uji ($n = 6, 15, 20, 25$).
- `app_gui.py` — Aplikasi GUI desktop interaktif (Python `tkinter` + `ttk` + `Canvas`, tanpa dependensi eksternal) dilengkapi:
  - Visualisasi Graf Konflik (pembedaan garis Dosen Sama, Irisan Mahasiswa, dan Keduanya)
  - Mode Simulasi Step-by-Step Interaktif (`Play / Pause / Maju / Mundur / Slider`)
  - Banner Penjelasan Dinamis & Skenario Demo Cepat (`Demo Optimal`, `Demo Gagal K4`)
  - Editor Live Demo untuk input uji baru & Grafik Benchmark vs Brute Force
- `benchmark.py` — Skrip CLI untuk verifikasi *tracing* manual ($n = 6, k = 3$) dan *benchmark* empiris ($n = 6, 15, 20, 25$).
- `SLIDES_SK07.md` — Outline materi presentasi kelompok.
- `LAPORAN_SK07.md` — Ringkasan laporan analisis proyek.

## Cara Menjalankan Program

### Prasyarat
- Python 3.9+ (hanya menggunakan pustaka standar bawaan Python, tanpa `pip install`).

### Menjalankan Aplikasi GUI
```bash
# Windows
python app_gui.py

# macOS / Linux
python3 app_gui.py
```
*(Catatan macOS Homebrew Python: jika muncul `No module named '_tkinter'`, jalankan `brew install python-tk` terlebih dahulu.)*

### Menjalankan Benchmark & Verifikasi Tracing (CLI)
```bash
python3 benchmark.py
```
