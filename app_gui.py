"""
Aplikasi GUI Python (Tkinter) untuk UAS Strategi Algoritma — SK-07
Topik: Penjadwalan Slot Ujian & Pengawas Mata Kuliah Tanpa Bentrok
Strategi: Backtracking (CSP / Graph Coloring) vs Naive Brute Force

Dilengkapi:
- Banner Penjelasan Dinamis (bahasa sederhana untuk presentasi)
- Mode Simulasi Step-by-Step Interaktif pada Graf Konflik (Play/Pause/Step/Slider)
- Pembedaan Visual Sisi Konflik (Dosen Sama vs Irisan Mahasiswa vs Keduanya)
- Skenario Demo Cepat & Editor Live Demo untuk tanya jawab dosen

Jalankan dengan:
    /opt/homebrew/bin/python3.14 app_gui.py
"""

import math
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Dict, List, Optional, Tuple

from solver import (
    Course,
    SolveResult,
    TraceStep,
    build_adjacency,
    generate_benchmark_dataset,
    get_small_dataset,
    solve_backtracking,
    solve_brute_force,
)

SESSION_COLORS = [
    "#3B82F6",  # Sesi 1: Biru
    "#10B981",  # Sesi 2: Hijau
    "#F59E0B",  # Sesi 3: Oranye
    "#8B5CF6",  # Sesi 4: Ungu
    "#EC4899",  # Sesi 5: Pink
    "#06B6D4",  # Sesi 6: Cyan
]

SIM_ACTION_COLORS = {
    "ASSIGN": "#10B981",
    "PRUNE": "#EF4444",
    "BACKTRACK": "#F59E0B",
    "SOLVED": "#2563EB",
}


class ExamSchedulerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("SK-07: Penjadwalan Slot Ujian Tanpa Bentrok — Backtracking (Graph Coloring)")
        self.root.geometry("1320x860")
        self.root.minsize(1120, 720)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.courses: List[Course] = []
        self.conflicts: List[Tuple[str, str]] = []
        self.num_sessions_var = tk.IntVar(value=3)
        self.preset_var = tk.StringVar(value="Skala Kecil (n=6)")
        self.last_bt_result: Optional[SolveResult] = None
        self.last_bf_result: Optional[SolveResult] = None
        self.benchmark_rows: List[dict] = []

        # Simulation state
        self.sim_index: int = -1  # -1 = tampilkan hasil akhir penuh
        self.sim_playing: bool = False
        self.sim_after_id: Optional[str] = None
        self.sim_speed_ms: int = 650
        self.sim_speed_var = tk.StringVar(value="1x")
        self.sim_status_var = tk.StringVar(value="Mode: Hasil Akhir")
        self._updating_slider: bool = False
        self._last_banner_wrap: int = 0
        self._cached_adj: Dict[str, set] = {}
        self._cached_edge_types: Dict[Tuple[str, str], str] = {}

        # Dynamic left-panel headers
        self.courses_header_var = tk.StringVar(value="Daftar Mata Kuliah & Pengawas")
        self.conflicts_header_var = tk.StringVar(value="Daftar Konflik")

        self._configure_styles()
        self._build_ui()
        self._load_preset("Skala Kecil (n=6)")

    def _on_close(self) -> None:
        self._stop_simulation_timer()
        self.root.destroy()

    def _configure_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Header.TLabel", font=("Helvetica", 15, "bold"), foreground="#1E293B")
        style.configure("Subheader.TLabel", font=("Helvetica", 10), foreground="#475569")
        style.configure("MetricVal.TLabel", font=("Helvetica", 13, "bold"), foreground="#0F172A")
        style.configure("Primary.TButton", font=("Helvetica", 10, "bold"))
        style.configure("Hint.TLabel", font=("Helvetica", 9, "italic"), foreground="#64748B")

    def _build_ui(self) -> None:
        # Top Header Bar
        header_frame = ttk.Frame(self.root, padding=(14, 10))
        header_frame.pack(fill=tk.X)

        title_box = ttk.Frame(header_frame)
        title_box.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(
            title_box,
            text="SK-07: Penjadwalan Slot Ujian & Pengawas Tanpa Bentrok",
            style="Header.TLabel",
        ).pack(anchor=tk.W)
        ttk.Label(
            title_box,
            text="Strategi Algoritma Backtracking (CSP / Graph Coloring) | Visualisasi Interaktif & Benchmark vs Brute Force",
            style="Subheader.TLabel",
        ).pack(anchor=tk.W)

        # Control Bar
        ctrl_frame = ttk.LabelFrame(self.root, text="Kontrol Eksperimen & Live Demo", padding=(12, 8))
        ctrl_frame.pack(fill=tk.X, padx=14, pady=(0, 8))

        ttk.Label(ctrl_frame, text="Dataset:").pack(side=tk.LEFT, padx=(0, 4))
        preset_cb = ttk.Combobox(
            ctrl_frame,
            textvariable=self.preset_var,
            state="readonly",
            width=22,
            values=[
                "Skala Kecil (n=6)",
                "Skala Besar 1 (n=15)",
                "Skala Besar 2 (n=20)",
                "Uji Skalabilitas (n=25)",
            ],
        )
        preset_cb.pack(side=tk.LEFT, padx=(0, 10))
        preset_cb.bind("<<ComboboxSelected>>", lambda e: self._load_preset(self.preset_var.get()))

        ttk.Label(ctrl_frame, text="Jumlah Sesi (k):").pack(side=tk.LEFT, padx=(0, 4))
        k_spin = ttk.Spinbox(ctrl_frame, from_=2, to=6, textvariable=self.num_sessions_var, width=4)
        k_spin.pack(side=tk.LEFT, padx=(0, 12))

        ttk.Button(
            ctrl_frame,
            text="Jalankan Backtracking",
            style="Primary.TButton",
            command=self._run_backtracking,
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            ctrl_frame,
            text="Bandingkan vs Brute Force",
            command=self._run_compare_bf,
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            ctrl_frame,
            text="Benchmark Penuh (n=6,15,20,25)",
            command=self._run_full_benchmark,
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            ctrl_frame,
            text="Reset Dataset",
            command=lambda: self._load_preset(self.preset_var.get()),
        ).pack(side=tk.RIGHT, padx=4)

        # Main Split Pane
        paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 12))

        # Left Panel
        left_panel = ttk.Frame(paned, width=430)
        paned.add(left_panel, weight=1)
        self._build_left_panel(left_panel)

        # Right Panel
        right_panel = ttk.Frame(paned)
        paned.add(right_panel, weight=2)
        self._build_right_panel(right_panel)

    def _build_left_panel(self, parent: ttk.Frame) -> None:
        # Quick Demo Scenario Bar
        demo_lf = ttk.LabelFrame(parent, text="Skenario Demo Cepat (Untuk Presentasi)", padding=(8, 6))
        demo_lf.pack(fill=tk.X, pady=(0, 8))
        ttk.Button(
            demo_lf,
            text="Demo Optimal (n=6)",
            command=self._load_clean_demo,
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ttk.Button(
            demo_lf,
            text="Demo Gagal (K4)",
            command=self._load_conflict_fail_demo,
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

        # Courses Section
        self.course_lf = ttk.LabelFrame(parent, text="Daftar Mata Kuliah & Pengawas", padding=8)
        self.course_lf.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        cols = ("id", "name", "lecturer", "supervisor", "session")
        self.course_tree = ttk.Treeview(self.course_lf, columns=cols, show="headings", height=8)
        self.course_tree.heading("id", text="ID")
        self.course_tree.heading("name", text="Mata Kuliah")
        self.course_tree.heading("lecturer", text="Dosen")
        self.course_tree.heading("supervisor", text="Pengawas")
        self.course_tree.heading("session", text="Sesi")

        self.course_tree.column("id", width=48, anchor=tk.CENTER)
        self.course_tree.column("name", width=128)
        self.course_tree.column("lecturer", width=85)
        self.course_tree.column("supervisor", width=80)
        self.course_tree.column("session", width=52, anchor=tk.CENTER)

        self.course_tree.tag_configure("shared_lecturer", background="#FEF3C7", foreground="#92400E")
        self.course_tree.tag_configure("evenrow", background="#FFFFFF")
        self.course_tree.tag_configure("oddrow", background="#F8FAFC")

        c_scroll = ttk.Scrollbar(self.course_lf, orient=tk.VERTICAL, command=self.course_tree.yview)
        self.course_tree.configure(yscrollcommand=c_scroll.set)
        self.course_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        ttk.Label(
            self.course_lf,
            text="*Baris kuning = dosen sama (otomatis konflik di graf).",
            style="Hint.TLabel",
        ).pack(anchor=tk.W, pady=(3, 0))

        # Add/Remove Course Form
        add_cf = ttk.Frame(self.course_lf, padding=(0, 4, 0, 0))
        add_cf.pack(fill=tk.X)

        self.new_id_var = tk.StringVar()
        self.new_name_var = tk.StringVar()
        self.new_lect_var = tk.StringVar()
        self.new_sup_var = tk.StringVar()

        row1 = ttk.Frame(add_cf)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="ID:", width=5).pack(side=tk.LEFT)
        ttk.Entry(row1, textvariable=self.new_id_var, width=7).pack(side=tk.LEFT, padx=(0, 2))
        ttk.Button(row1, text="Auto", width=5, command=self._fill_next_id).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Label(row1, text="Nama MK:").pack(side=tk.LEFT)
        ttk.Entry(row1, textvariable=self.new_name_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

        row2 = ttk.Frame(add_cf)
        row2.pack(fill=tk.X, pady=2)
        ttk.Label(row2, text="Dosen:", width=6).pack(side=tk.LEFT)
        ttk.Entry(row2, textvariable=self.new_lect_var, width=14).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Label(row2, text="Pengawas:").pack(side=tk.LEFT)
        ttk.Entry(row2, textvariable=self.new_sup_var, width=14).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

        row3 = ttk.Frame(add_cf)
        row3.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(row3, text="+ Tambah MK", command=self._add_course).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(row3, text="Hapus MK Terpilih", command=self._remove_course).pack(side=tk.LEFT)

        # Conflicts Section
        self.conf_lf = ttk.LabelFrame(parent, text="Daftar Konflik", padding=8)
        self.conf_lf.pack(fill=tk.BOTH, expand=True)

        self.conflict_list = tk.Listbox(self.conf_lf, height=6, font=("Menlo", 10))
        self.conflict_list.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            self.conf_lf,
            text="*Pilih konflik irisan mahasiswa lalu klik Hapus untuk uji sensitivitas.",
            style="Hint.TLabel",
        ).pack(anchor=tk.W, pady=(3, 0))

        conf_form = ttk.Frame(self.conf_lf, padding=(0, 4, 0, 0))
        conf_form.pack(fill=tk.X)
        self.conf_u_var = tk.StringVar()
        self.conf_v_var = tk.StringVar()
        ttk.Label(conf_form, text="MK 1:").pack(side=tk.LEFT)
        self.conf_u_cb = ttk.Combobox(conf_form, textvariable=self.conf_u_var, width=5, state="readonly")
        self.conf_u_cb.pack(side=tk.LEFT, padx=(2, 4))
        ttk.Label(conf_form, text="MK 2:").pack(side=tk.LEFT)
        self.conf_v_cb = ttk.Combobox(conf_form, textvariable=self.conf_v_var, width=5, state="readonly")
        self.conf_v_cb.pack(side=tk.LEFT, padx=(2, 4))
        ttk.Button(conf_form, text="+ Konflik", width=8, command=self._add_conflict).pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(conf_form, text="Hapus", width=6, command=self._remove_conflict).pack(side=tk.LEFT)

    def _build_right_panel(self, parent: ttk.Frame) -> None:
        # Summary Metrics Bar
        metrics_frame = ttk.Frame(parent)
        metrics_frame.pack(fill=tk.X, pady=(0, 6))

        self.metric_vars = {
            "status": tk.StringVar(value="-"),
            "runtime": tk.StringVar(value="-"),
            "visited": tk.StringVar(value="-"),
            "pruned": tk.StringVar(value="-"),
            "backtracks": tk.StringVar(value="-"),
            "pruning_pct": tk.StringVar(value="-"),
        }
        cards = [
            ("Status Solusi", "status"),
            ("Runtime (ms)", "runtime"),
            ("Simpul Dikunjungi", "visited"),
            ("Cabang Dipangkas", "pruned"),
            ("Backtracks", "backtracks"),
            ("Efisiensi Pruning", "pruning_pct"),
        ]
        for title, key in cards:
            card = ttk.LabelFrame(metrics_frame, text=title, padding=(8, 4))
            card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=3)
            ttk.Label(card, textvariable=self.metric_vars[key], style="MetricVal.TLabel").pack(anchor=tk.CENTER)

        # Dynamic Plain-Language Explanation Banner
        self.banner_frame = tk.Frame(parent, bg="#EFF6FF", highlightthickness=1, highlightbackground="#BFDBFE")
        self.banner_frame.pack(fill=tk.X, padx=3, pady=(0, 8))

        self.banner_accent = tk.Frame(self.banner_frame, bg="#3B82F6", width=6)
        self.banner_accent.pack(side=tk.LEFT, fill=tk.Y)

        self.banner_inner = tk.Frame(self.banner_frame, bg="#EFF6FF", padx=10, pady=6)
        self.banner_inner.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.banner_title_lbl = tk.Label(
            self.banner_inner,
            text="Ringkasan Hasil",
            font=("Helvetica", 10, "bold"),
            bg="#EFF6FF",
            fg="#1E3A8A",
            anchor=tk.W,
        )
        self.banner_title_lbl.pack(fill=tk.X)

        self.banner_body_lbl = tk.Label(
            self.banner_inner,
            text="Klik 'Jalankan Backtracking' untuk melihat jadwal optimal dan penjelasannya.",
            font=("Helvetica", 10),
            bg="#EFF6FF",
            fg="#1E293B",
            justify=tk.LEFT,
            anchor=tk.NW,
            height=2,
        )
        self.banner_body_lbl.pack(fill=tk.X)
        self.banner_inner.bind("<Configure>", self._on_banner_resize)

        # Notebook
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Tab 1: Graph Visualization + Interactive Simulation Controls
        self.tab_graph = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.tab_graph, text="Graf Konflik & Simulasi")

        sim_bar = ttk.Frame(self.tab_graph, padding=(0, 0, 0, 6))
        sim_bar.pack(fill=tk.X)

        self.play_btn = ttk.Button(sim_bar, text="▶ Play", width=8, command=self._toggle_play)
        self.play_btn.pack(side=tk.LEFT, padx=(0, 3))
        ttk.Button(sim_bar, text="◀ Mundur", width=9, command=self._sim_prev).pack(side=tk.LEFT, padx=2)
        ttk.Button(sim_bar, text="Maju ▶", width=8, command=self._sim_next).pack(side=tk.LEFT, padx=2)
        ttk.Button(sim_bar, text="↺ Hasil Akhir", width=11, command=self._sim_reset_final).pack(side=tk.LEFT, padx=(2, 8))

        ttk.Label(sim_bar, text="Kecepatan:").pack(side=tk.LEFT)
        speed_cb = ttk.Combobox(
            sim_bar,
            textvariable=self.sim_speed_var,
            state="readonly",
            width=5,
            values=["0.5x", "1x", "2x", "4x"],
        )
        speed_cb.pack(side=tk.LEFT, padx=(4, 10))
        speed_cb.bind("<<ComboboxSelected>>", self._on_speed_change)

        self.sim_scale = ttk.Scale(sim_bar, from_=0, to=0, orient=tk.HORIZONTAL, command=self._on_sim_slider_move)
        self.sim_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        ttk.Label(sim_bar, textvariable=self.sim_status_var, width=26, anchor=tk.E).pack(side=tk.RIGHT)

        self.graph_canvas = tk.Canvas(
            self.tab_graph, bg="#FFFFFF", highlightthickness=1, highlightbackground="#CBD5E1"
        )
        self.graph_canvas.pack(fill=tk.BOTH, expand=True)
        self.graph_canvas.bind("<Configure>", lambda e: self._draw_graph())

        # Tab 2: Schedule Result
        self.tab_schedule = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.tab_schedule, text="Jadwal Sesi Ujian")
        self.schedule_text = tk.Text(self.tab_schedule, font=("Menlo", 11), wrap=tk.WORD, bg="#F8FAFC")
        self.schedule_text.pack(fill=tk.BOTH, expand=True)

        # Tab 3: Step-by-Step Trace
        self.tab_trace = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.tab_trace, text="Tracing Step-by-Step")
        tcols = ("step", "depth", "action", "course", "session", "reason")
        self.trace_tree = ttk.Treeview(self.tab_trace, columns=tcols, show="headings")
        self.trace_tree.heading("step", text="No")
        self.trace_tree.heading("depth", text="Depth")
        self.trace_tree.heading("action", text="Aksi")
        self.trace_tree.heading("course", text="MK")
        self.trace_tree.heading("session", text="Sesi")
        self.trace_tree.heading("reason", text="Keterangan / Keputusan")

        self.trace_tree.column("step", width=45, anchor=tk.CENTER)
        self.trace_tree.column("depth", width=55, anchor=tk.CENTER)
        self.trace_tree.column("action", width=95, anchor=tk.CENTER)
        self.trace_tree.column("course", width=65, anchor=tk.CENTER)
        self.trace_tree.column("session", width=55, anchor=tk.CENTER)
        self.trace_tree.column("reason", width=440)

        self.trace_tree.tag_configure("ASSIGN", background="#ECFDF5", foreground="#065F46")
        self.trace_tree.tag_configure("PRUNE", background="#FEF2F2", foreground="#991B1B")
        self.trace_tree.tag_configure("BACKTRACK", background="#FFFBEB", foreground="#92400E")
        self.trace_tree.tag_configure("SOLVED", background="#EFF6FF", foreground="#1E40AF")

        self.trace_tree.bind("<<TreeviewSelect>>", self._on_trace_row_selected)

        t_scroll = ttk.Scrollbar(self.tab_trace, orient=tk.VERTICAL, command=self.trace_tree.yview)
        self.trace_tree.configure(yscrollcommand=t_scroll.set)
        self.trace_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        t_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Tab 4: Benchmark & Comparison Chart
        self.tab_bench = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.tab_bench, text="Benchmark & Kompleksitas")

        bcols = ("n", "bt_time", "bf_time", "bt_nodes", "bf_nodes", "pruning", "status")
        self.bench_tree = ttk.Treeview(self.tab_bench, columns=bcols, show="headings", height=6)
        for col, title, w in [
            ("n", "Dataset (n)", 90),
            ("bt_time", "Backtracking (ms)", 130),
            ("bf_time", "Brute Force (ms)", 140),
            ("bt_nodes", "Simpul BT", 100),
            ("bf_nodes", "Simpul BF", 110),
            ("pruning", "Pruning (%)", 100),
            ("status", "Status", 90),
        ]:
            self.bench_tree.heading(col, text=title)
            self.bench_tree.column(col, width=w, anchor=tk.CENTER)
        self.bench_tree.pack(fill=tk.X, pady=(0, 8))

        self.bench_canvas = tk.Canvas(
            self.tab_bench, bg="#FFFFFF", highlightthickness=1, highlightbackground="#CBD5E1"
        )
        self.bench_canvas.pack(fill=tk.BOTH, expand=True)
        self.bench_canvas.bind("<Configure>", lambda e: self._draw_benchmark_chart())

    # --- Quick Demo Scenarios & Data Management ---
    def _load_clean_demo(self) -> None:
        self.preset_var.set("Skala Kecil (n=6)")
        self._load_preset("Skala Kecil (n=6)")
        self.notebook.select(self.tab_graph)

    def _load_conflict_fail_demo(self) -> None:
        """Memuat contoh kasus bentrok (K4 pada k=3) untuk mendemonstrasikan Tidak Ada Solusi."""
        self._stop_simulation_timer()
        self.courses = [
            Course("MK1", "Strategi Algoritma", "Bu Retno", "Pengawas A"),
            Course("MK2", "Struktur Data", "Pak Budi", "Pengawas B"),
            Course("MK3", "Basis Data", "Bu Sari", "Pengawas C"),
            Course("MK4", "Sistem Operasi", "Pak Budi", "Pengawas D"),
            Course("MK5", "Jaringan Komputer", "Bu Sari", "Pengawas E"),
        ]
        # MK1..MK4 saling terhubung semua (MK2-MK4 juga dosen sama Pak Budi) -> butuh minimal k=4
        # MK3-MK5 juga punya dosen sama + irisan mahasiswa -> garis ungu
        self.conflicts = [
            ("MK1", "MK2"),
            ("MK1", "MK3"),
            ("MK1", "MK4"),
            ("MK2", "MK3"),
            ("MK3", "MK4"),
            ("MK3", "MK5"),
        ]
        self.num_sessions_var.set(3)
        self.last_bt_result = None
        self.last_bf_result = None
        self._refresh_lists()
        self._run_backtracking()
        self.notebook.select(self.tab_graph)

    def _load_preset(self, name: str) -> None:
        self._stop_simulation_timer()
        if "n=6" in name:
            courses, conflicts, k = get_small_dataset()
        elif "n=15" in name:
            courses, conflicts, k = generate_benchmark_dataset(15, k=3, seed=42)
        elif "n=20" in name:
            courses, conflicts, k = generate_benchmark_dataset(20, k=3, seed=42)
        else:
            courses, conflicts, k = generate_benchmark_dataset(25, k=3, seed=42)

        self.courses = courses
        self.conflicts = conflicts
        self.num_sessions_var.set(k)
        self.last_bt_result = None
        self.last_bf_result = None
        self._refresh_lists()
        self._run_backtracking()

    def _next_course_id(self) -> str:
        nums = []
        for c in self.courses:
            if c.id.upper().startswith("MK") and c.id[2:].isdigit():
                nums.append(int(c.id[2:]))
        nxt = max(nums) + 1 if nums else len(self.courses) + 1
        return f"MK{nxt}"

    def _fill_next_id(self) -> None:
        self.new_id_var.set(self._next_course_id())

    def _refresh_lists(self) -> None:
        assignment = self.last_bt_result.assignment if self.last_bt_result else {}
        lecturer_counts: Dict[str, int] = {}
        for c in self.courses:
            key = c.lecturer.strip().lower()
            lecturer_counts[key] = lecturer_counts.get(key, 0) + 1

        for item in self.course_tree.get_children():
            self.course_tree.delete(item)
        for idx, c in enumerate(self.courses):
            ses = f"Sesi {assignment[c.id]}" if c.id in assignment else "-"
            is_shared = lecturer_counts.get(c.lecturer.strip().lower(), 0) > 1
            tag = "shared_lecturer" if is_shared else ("evenrow" if idx % 2 == 0 else "oddrow")
            self.course_tree.insert("", tk.END, values=(c.id, c.name, c.lecturer, c.supervisor, ses), tags=(tag,))

        ids = [c.id for c in self.courses]
        self.conf_u_cb["values"] = ids
        self.conf_v_cb["values"] = ids
        if ids and (not self.conf_u_var.get() or self.conf_u_var.get() not in ids):
            self.conf_u_var.set(ids[0])
        if len(ids) > 1 and (not self.conf_v_var.get() or self.conf_v_var.get() not in ids):
            self.conf_v_var.set(ids[1])

        self.conflict_list.delete(0, tk.END)
        for u, v in self.conflicts:
            self.conflict_list.insert(tk.END, f"{u}  <-->  {v}  (Irisan Mahasiswa)")

        dosen_pairs = 0
        for i in range(len(self.courses)):
            for j in range(i + 1, len(self.courses)):
                if self.courses[i].lecturer.strip().lower() == self.courses[j].lecturer.strip().lower():
                    dosen_pairs += 1
                    self.conflict_list.insert(
                        tk.END,
                        f"{self.courses[i].id}  <-->  {self.courses[j].id}  (Dosen Sama: {self.courses[i].lecturer})",
                    )

        self._cached_adj = build_adjacency(self.courses, self.conflicts)
        self._cached_edge_types = self._classify_conflict_edges()
        total_edges = sum(len(v) for v in self._cached_adj.values()) // 2
        self.course_lf.configure(text=f"Daftar Mata Kuliah & Pengawas ({len(self.courses)} MK)")
        self.conf_lf.configure(text=f"Daftar Konflik ({len(self.conflicts)} Mahasiswa | {total_edges} Total Sisi Graf)")

        existing_ids = {c.id for c in self.courses}
        if not self.new_id_var.get().strip() or self.new_id_var.get().strip().upper() in existing_ids:
            self.new_id_var.set(self._next_course_id())

    def _add_course(self) -> None:
        self._stop_simulation_timer()
        cid = self.new_id_var.get().strip().upper()
        cname = self.new_name_var.get().strip()
        lect = self.new_lect_var.get().strip()
        sup = self.new_sup_var.get().strip() or "Pengawas Baru"
        if not cid or not cname or not lect:
            messagebox.showwarning("Input Kurang", "ID, Nama MK, dan Dosen harus diisi.")
            return
        if any(c.id == cid for c in self.courses):
            messagebox.showwarning("Duplikat", f"ID {cid} sudah ada.")
            return
        self.courses.append(Course(cid, cname, lect, sup))
        self.new_id_var.set("")
        self.new_name_var.set("")
        self.new_lect_var.set("")
        self.new_sup_var.set("")
        self.last_bt_result = None
        self.sim_index = -1
        self._refresh_lists()
        self._draw_graph()

    def _remove_course(self) -> None:
        sel = self.course_tree.selection()
        if not sel:
            return
        self._stop_simulation_timer()
        cid = self.course_tree.item(sel[0], "values")[0]
        self.courses = [c for c in self.courses if c.id != cid]
        self.conflicts = [(u, v) for u, v in self.conflicts if u != cid and v != cid]
        self.last_bt_result = None
        self.sim_index = -1
        self._refresh_lists()
        self._draw_graph()

    def _add_conflict(self) -> None:
        u = self.conf_u_var.get().strip()
        v = self.conf_v_var.get().strip()
        if not u or not v or u == v:
            messagebox.showwarning("Konflik Tidak Valid", "Pilih dua mata kuliah yang berbeda.")
            return
        pair = (u, v)
        if pair in self.conflicts or (v, u) in self.conflicts:
            return
        self._stop_simulation_timer()
        self.conflicts.append(pair)
        self.last_bt_result = None
        self.sim_index = -1
        self._refresh_lists()
        self._draw_graph()

    def _remove_conflict(self) -> None:
        idx = self.conflict_list.curselection()
        if not idx:
            return
        sel_idx = idx[0]
        if sel_idx < len(self.conflicts):
            self._stop_simulation_timer()
            self.conflicts.pop(sel_idx)
            self.last_bt_result = None
            self.sim_index = -1
            self._refresh_lists()
            self._draw_graph()
        else:
            messagebox.showinfo("Konflik Otomatis", "Konflik dosen sama dibuat otomatis dari nama dosen.")

    # --- Solvers & Actions ---
    def _run_backtracking(self) -> None:
        self._stop_simulation_timer()
        k = self.num_sessions_var.get()
        res = solve_backtracking(self.courses, self.conflicts, num_sessions=k, record_trace=True)
        self.last_bt_result = res
        self.sim_index = -1

        self.metric_vars["status"].set("Optimal" if res.found else "Tidak Ada Solusi")
        self.metric_vars["runtime"].set(f"{res.runtime_ms:.4f} ms")
        self.metric_vars["visited"].set(f"{res.nodes_visited:,}")
        self.metric_vars["pruned"].set(f"{res.nodes_pruned:,}")
        self.metric_vars["backtracks"].set(f"{res.backtracks:,}")
        self.metric_vars["pruning_pct"].set(f"{res.pruning_percentage:.2f}%")

        self._configure_sim_controls()
        self._refresh_lists()
        self._update_banner()
        self._draw_graph()
        self._update_schedule_tab()
        self._update_trace_tab()

    def _run_compare_bf(self) -> None:
        self._run_backtracking()
        k = self.num_sessions_var.get()
        bf_res = solve_brute_force(self.courses, self.conflicts, num_sessions=k, timeout_sec=1.5)
        self.last_bf_result = bf_res
        bt_res = self.last_bt_result

        bf_time = "Timeout (>1500 ms)" if bf_res.timed_out else f"{bf_res.runtime_ms:.4f} ms"
        bf_nodes = f">{bf_res.nodes_visited:,}" if bf_res.timed_out else f"{bf_res.nodes_visited:,}"
        msg = (
            f"Perbandingan pada n = {len(self.courses)}, k = {k}:\n\n"
            f"1. Backtracking (Graph Coloring):\n"
            f"   - Status: {'Optimal' if bt_res.found else 'Tidak Ada Solusi'}\n"
            f"   - Runtime: {bt_res.runtime_ms:.4f} ms\n"
            f"   - Simpul Dikunjungi: {bt_res.nodes_visited:,}\n"
            f"   - Efisiensi Pruning: {bt_res.pruning_percentage:.4f}%\n\n"
            f"2. Naive Brute Force (Enumerasi k^n):\n"
            f"   - Runtime: {bf_time}\n"
            f"   - Simpul Dikunjungi: {bf_nodes}"
        )
        messagebox.showinfo("Hasil Perbandingan Backtracking vs Brute Force", msg)

    def _run_full_benchmark(self) -> None:
        self.benchmark_rows.clear()
        for item in self.bench_tree.get_children():
            self.bench_tree.delete(item)

        for n in [6, 15, 20, 25]:
            if n == 6:
                ds_c, ds_conf, ds_k = get_small_dataset()
            else:
                ds_c, ds_conf, ds_k = generate_benchmark_dataset(n, k=3, seed=42)

            res_bt = solve_backtracking(ds_c, ds_conf, ds_k, record_trace=False)
            res_bf = solve_brute_force(ds_c, ds_conf, ds_k, timeout_sec=1.5)

            bf_time_str = "Timeout (>1500)" if res_bf.timed_out else f"{res_bf.runtime_ms:.4f}"
            bf_nodes_str = f">{res_bf.nodes_visited:,}" if res_bf.timed_out else f"{res_bf.nodes_visited:,}"
            status = "Optimal" if res_bt.found else "No Sol"

            self.bench_tree.insert(
                "",
                tk.END,
                values=(
                    f"n = {n}",
                    f"{res_bt.runtime_ms:.4f}",
                    bf_time_str,
                    f"{res_bt.nodes_visited:,}",
                    bf_nodes_str,
                    f"{res_bt.pruning_percentage:.4f}%",
                    status,
                ),
            )
            self.benchmark_rows.append(
                {
                    "n": n,
                    "bt_ms": res_bt.runtime_ms,
                    "bf_ms": 1500.0 if res_bf.timed_out else res_bf.runtime_ms,
                    "bf_timeout": res_bf.timed_out,
                    "bt_nodes": res_bt.nodes_visited,
                    "bf_nodes": res_bf.nodes_visited,
                }
            )

        self.notebook.select(self.tab_bench)
        self._draw_benchmark_chart()

    # --- Dynamic Explanation Banner ---
    def _on_banner_resize(self, event) -> None:
        new_wrap = max(240, event.width - 24)
        if abs(new_wrap - self._last_banner_wrap) > 6:
            self._last_banner_wrap = new_wrap
            self.banner_body_lbl.configure(wraplength=new_wrap)

    def _set_banner_style(self, bg: str, border: str, accent: str, title_fg: str, title: str, body: str) -> None:
        self.banner_frame.configure(bg=bg, highlightbackground=border)
        self.banner_accent.configure(bg=accent)
        self.banner_inner.configure(bg=bg)
        self.banner_title_lbl.configure(bg=bg, fg=title_fg, text=title)
        self.banner_body_lbl.configure(bg=bg, text=body)

    def _update_banner(self) -> None:
        res = self.last_bt_result
        if not res:
            self._set_banner_style(
                "#EFF6FF", "#BFDBFE", "#3B82F6", "#1E3A8A",
                "Siap Menjalankan Algoritma",
                "Klik 'Jalankan Backtracking' untuk mencari jadwal bebas bentrok.",
            )
            return

        if 0 <= self.sim_index < len(res.traces):
            st = res.traces[self.sim_index]
            ses_txt = f"Sesi {st.session}" if st.session > 0 else "-"
            self._set_banner_style(
                "#EFF6FF", "#BFDBFE", SIM_ACTION_COLORS.get(st.action, "#3B82F6"), "#1E3A8A",
                f"Mode Simulasi — Langkah {self.sim_index + 1}/{len(res.traces)} [{st.action}]",
                f"Fokus pada {st.course_id} ({ses_txt}, depth={st.depth}): {st.reason}",
            )
            return

        if res.found:
            saved = max(0, res.total_search_space - res.nodes_visited)
            self._set_banner_style(
                "#ECFDF5", "#A7F3D0", "#10B981", "#065F46",
                f"Jadwal Optimal Ditemukan ({len(self.courses)} MK dalam {self.num_sessions_var.get()} Sesi)",
                f"Dari total {res.total_search_space:,} kemungkinan ruang pencarian, Backtracking hanya mengecek "
                f"{res.nodes_visited:,} simpul (menghemat {saved:,} langkah / efisiensi pruning {res.pruning_percentage:.2f}%) "
                f"dengan {res.backtracks}x backtrack dalam {res.runtime_ms:.4f} ms.",
            )
        else:
            k = self.num_sessions_var.get()
            self._set_banner_style(
                "#FEF2F2", "#FECACA", "#EF4444", "#991B1B",
                f"Tidak Ada Solusi untuk k = {k} Sesi",
                f"Terdapat kelompok mata kuliah yang saling bentrok lebih banyak dari {k} sesi yang tersedia "
                f"(misalnya 4 MK saling terhubung semua pada k=3). Coba naikkan Jumlah Sesi (k) menjadi {min(6, k + 1)} "
                f"atau hapus salah satu konflik mahasiswa di panel kiri.",
            )

    # --- Simulation Controls ---
    def _configure_sim_controls(self) -> None:
        traces = self.last_bt_result.traces if self.last_bt_result else []
        self._updating_slider = True
        try:
            if traces:
                self.sim_scale.configure(from_=0, to=len(traces) - 1)
                self.sim_scale.set(len(traces) - 1 if self.sim_index == -1 else self.sim_index)
            else:
                self.sim_scale.configure(from_=0, to=0)
                self.sim_scale.set(0)
        finally:
            self._updating_slider = False
        self._update_sim_status_label()

    def _update_sim_status_label(self) -> None:
        traces = self.last_bt_result.traces if self.last_bt_result else []
        if not traces or self.sim_index < 0:
            self.sim_status_var.set(f"Mode: Hasil Akhir ({len(traces)} langkah)")
        else:
            st = traces[self.sim_index]
            self.sim_status_var.set(f"Langkah {self.sim_index + 1}/{len(traces)} | {st.action}")

    def _stop_simulation_timer(self) -> None:
        if self.sim_after_id is not None:
            try:
                self.root.after_cancel(self.sim_after_id)
            except tk.TclError:
                pass
            self.sim_after_id = None
        self.sim_playing = False
        if hasattr(self, "play_btn"):
            self.play_btn.configure(text="▶ Play")

    def _on_speed_change(self, _event=None) -> None:
        mapping = {"0.5x": 1100, "1x": 650, "2x": 320, "4x": 140}
        self.sim_speed_ms = mapping.get(self.sim_speed_var.get(), 650)

    def _toggle_play(self) -> None:
        traces = self.last_bt_result.traces if self.last_bt_result else []
        if not traces:
            return
        if self.sim_playing:
            self._stop_simulation_timer()
            return
        if self.sim_index < 0 or self.sim_index >= len(traces) - 1:
            self.sim_index = 0
        self.sim_playing = True
        self.play_btn.configure(text="⏸ Pause")
        self._apply_sim_step()
        self.sim_after_id = self.root.after(self.sim_speed_ms, self._sim_tick)

    def _sim_tick(self) -> None:
        if not self.sim_playing:
            return
        traces = self.last_bt_result.traces if self.last_bt_result else []
        if self.sim_index + 1 < len(traces):
            self.sim_index += 1
            self._apply_sim_step()
            self.sim_after_id = self.root.after(self.sim_speed_ms, self._sim_tick)
        else:
            self._stop_simulation_timer()

    def _sim_next(self) -> None:
        traces = self.last_bt_result.traces if self.last_bt_result else []
        if not traces:
            return
        self._stop_simulation_timer()
        if self.sim_index < 0:
            self.sim_index = 0
        elif self.sim_index < len(traces) - 1:
            self.sim_index += 1
        self._apply_sim_step()

    def _sim_prev(self) -> None:
        traces = self.last_bt_result.traces if self.last_bt_result else []
        if not traces:
            return
        self._stop_simulation_timer()
        if self.sim_index < 0:
            self.sim_index = len(traces) - 1
        elif self.sim_index > 0:
            self.sim_index -= 1
        self._apply_sim_step()

    def _sim_reset_final(self) -> None:
        self._stop_simulation_timer()
        self.sim_index = -1
        self._configure_sim_controls()
        self._update_banner()
        self._draw_graph()

    def _on_sim_slider_move(self, value: str) -> None:
        if self._updating_slider:
            return
        traces = self.last_bt_result.traces if self.last_bt_result else []
        if not traces:
            return
        self._stop_simulation_timer()
        idx = max(0, min(len(traces) - 1, int(round(float(value)))))
        if idx != self.sim_index:
            self.sim_index = idx
            self._apply_sim_step(from_slider=True)

    def _apply_sim_step(self, from_slider: bool = False) -> None:
        traces = self.last_bt_result.traces if self.last_bt_result else []
        if not traces or self.sim_index < 0 or self.sim_index >= len(traces):
            return
        if not from_slider:
            self._updating_slider = True
            try:
                self.sim_scale.set(self.sim_index)
            finally:
                self._updating_slider = False
        self._update_sim_status_label()
        self._update_banner()
        self._draw_graph()
        self._sync_trace_selection()

    def _sync_trace_selection(self) -> None:
        items = self.trace_tree.get_children()
        if 0 <= self.sim_index < len(items):
            item = items[self.sim_index]
            current = self.trace_tree.selection()
            if current == (item,):
                return
            self.trace_tree.selection_set(item)
            self.trace_tree.focus(item)
            self.trace_tree.see(item)

    def _on_trace_row_selected(self, _event=None) -> None:
        sel = self.trace_tree.selection()
        if not sel:
            return
        idx = self.trace_tree.index(sel[0])
        # Guard utama: jika baris yang dipilih memang sudah langkah aktif, abaikan!
        # Ini mencegah infinite event loop karena <<TreeviewSelect>> di Tk 9.1 bersifat asinkron.
        if idx == self.sim_index:
            return
        traces = self.last_bt_result.traces if self.last_bt_result else []
        if 0 <= idx < len(traces):
            self._stop_simulation_timer()
            self.sim_index = idx
            self._apply_sim_step()

    # --- Conflict Graph Classification & Visualizations ---
    def _classify_conflict_edges(self) -> Dict[Tuple[str, str], str]:
        """Mengklasifikasikan tiap sisi konflik menjadi 'student', 'lecturer', atau 'both'."""
        edge_types: Dict[Tuple[str, str], str] = {}
        for u, v in self.conflicts:
            if u != v:
                edge = tuple(sorted((u, v)))
                edge_types[edge] = "student"

        for i in range(len(self.courses)):
            for j in range(i + 1, len(self.courses)):
                if self.courses[i].lecturer.strip().lower() == self.courses[j].lecturer.strip().lower():
                    edge = tuple(sorted((self.courses[i].id, self.courses[j].id)))
                    if edge in edge_types and edge_types[edge] == "student":
                        edge_types[edge] = "both"
                    else:
                        edge_types[edge] = "lecturer"
        return edge_types

    def _draw_graph(self) -> None:
        c = self.graph_canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if w <= 1 or h <= 1:
            self.root.after(40, self._draw_graph)
            return

        c.delete("all")
        n = len(self.courses)
        if n == 0:
            c.create_text(w / 2, h / 2, text="Belum ada mata kuliah.", fill="#64748B")
            return

        cx, cy = w / 2, h / 2 + 8
        radius = min(w, h) * (0.31 if n <= 12 else 0.36)
        pos: Dict[str, Tuple[float, float]] = {}
        angles: Dict[str, float] = {}
        for i, course in enumerate(self.courses):
            angle = (2 * math.pi * i / n) - (math.pi / 2)
            angles[course.id] = angle
            pos[course.id] = (cx + radius * math.cos(angle), cy + radius * math.sin(angle))

        # Active step vs final assignment
        active_step: Optional[TraceStep] = None
        if self.last_bt_result and 0 <= self.sim_index < len(self.last_bt_result.traces):
            active_step = self.last_bt_result.traces[self.sim_index]
            assignment = active_step.assignment_snapshot
        elif self.last_bt_result:
            assignment = self.last_bt_result.assignment
        else:
            assignment = {}

        # Draw classified edges (cached for smooth & lightweight animation)
        edge_types = self._cached_edge_types or self._classify_conflict_edges()
        for (u, v), etype in edge_types.items():
            if u not in pos or v not in pos:
                continue
            x1, y1 = pos[u]
            x2, y2 = pos[v]
            if etype == "lecturer":
                c.create_line(x1, y1, x2, y2, fill="#EF4444", width=2.2)
            elif etype == "both":
                c.create_line(x1, y1, x2, y2, fill="#8B5CF6", width=2.8)
            else:
                c.create_line(x1, y1, x2, y2, fill="#64748B", width=1.6, dash=(6, 4))

        # Highlight conflicting edge during PRUNE simulation step
        prune_conflict_node: Optional[str] = None
        if active_step and active_step.action == "PRUNE" and active_step.course_id in pos:
            adj = self._cached_adj or build_adjacency(self.courses, self.conflicts)
            for nb in sorted(adj.get(active_step.course_id, set())):
                if assignment.get(nb) == active_step.session:
                    prune_conflict_node = nb
                    break
            if prune_conflict_node and prune_conflict_node in pos:
                x1, y1 = pos[active_step.course_id]
                x2, y2 = pos[prune_conflict_node]
                c.create_line(x1, y1, x2, y2, fill="#DC2626", width=4.5)

        node_r = 25 if n <= 10 else (20 if n <= 16 else 15)

        for course in self.courses:
            x, y = pos[course.id]
            ses = assignment.get(course.id)
            fill_col = SESSION_COLORS[(ses - 1) % len(SESSION_COLORS)] if ses else "#E2E8F0"
            text_col = "#FFFFFF" if ses else "#1E293B"

            # Halo ring for active simulation node or conflicting neighbor
            if active_step and active_step.course_id == course.id:
                ring_col = SIM_ACTION_COLORS.get(active_step.action, "#2563EB")
                c.create_oval(
                    x - node_r - 6, y - node_r - 6, x + node_r + 6, y + node_r + 6,
                    outline=ring_col, width=3.5
                )
            elif prune_conflict_node == course.id:
                c.create_oval(
                    x - node_r - 5, y - node_r - 5, x + node_r + 5, y + node_r + 5,
                    outline="#DC2626", width=2.5, dash=(4, 3)
                )

            c.create_oval(
                x - node_r, y - node_r, x + node_r, y + node_r,
                fill=fill_col, outline="#1E293B", width=1.8
            )

            ses_lbl = f"S{ses}" if ses else "-"
            if n <= 14:
                c.create_text(x, y - 5, text=course.id, fill=text_col, font=("Helvetica", 9, "bold"))
                c.create_text(x, y + 8, text=ses_lbl, fill=text_col, font=("Helvetica", 8))
            else:
                c.create_text(x, y, text=course.id, fill=text_col, font=("Helvetica", 7, "bold"))

            # Short course name outside node for small graphs
            if n <= 10:
                ang = angles[course.id]
                lx = x + (node_r + 24) * math.cos(ang)
                ly = y + (node_r + 22) * math.sin(ang)
                short_name = course.name if len(course.name) <= 16 else course.name[:14] + ".."
                txt_id = c.create_text(lx, ly, text=short_name, fill="#334155", font=("Helvetica", 8))
                bbox = c.bbox(txt_id)
                if bbox:
                    bg_id = c.create_rectangle(
                        bbox[0] - 3, bbox[1] - 1, bbox[2] + 3, bbox[3] + 1,
                        fill="#FFFFFF", outline=""
                    )
                    c.tag_lower(bg_id, txt_id)

        self._draw_graph_legends(c, w, h, active_step)

    def _draw_graph_legends(self, c: tk.Canvas, w: int, h: int, active_step: Optional[TraceStep]) -> None:
        # Top-Left: Session colors
        k = self.num_sessions_var.get()
        lx, ly = 14, 14
        c.create_text(lx, ly, text="Sesi Ujian (Warna):", anchor=tk.W, font=("Helvetica", 9, "bold"), fill="#1E293B")
        for s in range(1, k + 1):
            col = SESSION_COLORS[(s - 1) % len(SESSION_COLORS)]
            yy = ly + 17 * s
            c.create_oval(lx, yy - 5, lx + 10, yy + 5, fill=col, outline="#1E293B")
            c.create_text(lx + 16, yy, text=f"Sesi {s} (S{s})", anchor=tk.W, font=("Helvetica", 9), fill="#334155")

        # Top-Right: Edge conflict types
        rx = w - 195
        ry = 14
        c.create_text(rx, ry, text="Jenis Konflik (Garis):", anchor=tk.W, font=("Helvetica", 9, "bold"), fill="#1E293B")
        for idx, (label, col, dash) in enumerate([
            ("Dosen Sama", "#EF4444", ()),
            ("Irisan Mahasiswa", "#64748B", (5, 3)),
            ("Dosen + Mahasiswa", "#8B5CF6", ()),
        ], start=1):
            yy = ry + 17 * idx
            if dash:
                c.create_line(rx, yy, rx + 20, yy, fill=col, width=2, dash=dash)
            else:
                c.create_line(rx, yy, rx + 20, yy, fill=col, width=2.4)
            c.create_text(rx + 26, yy, text=label, anchor=tk.W, font=("Helvetica", 9), fill="#334155")

        # Bottom-Right: Simulation ring legend (only when simulating)
        if active_step is not None:
            bx = w - 185
            by = h - 84
            c.create_text(bx, by, text="Ring Simulasi:", anchor=tk.W, font=("Helvetica", 9, "bold"), fill="#1E293B")
            for idx, (act, lbl) in enumerate([
                ("ASSIGN", "ASSIGN (Masuk Sesi)"),
                ("PRUNE", "PRUNE (Bentrok)"),
                ("BACKTRACK", "BACKTRACK (Mundur)"),
                ("SOLVED", "SOLVED (Selesai)"),
            ], start=1):
                yy = by + 16 * idx
                c.create_oval(bx, yy - 5, bx + 10, yy + 5, outline=SIM_ACTION_COLORS[act], width=2.5)
                c.create_text(bx + 16, yy, text=lbl, anchor=tk.W, font=("Helvetica", 8), fill="#334155")

    def _update_schedule_tab(self) -> None:
        self.schedule_text.delete("1.0", tk.END)
        res = self.last_bt_result
        if not res:
            return
        if not res.found:
            self.schedule_text.insert(
                tk.END,
                f"TIDAK DITEMUKAN SOLUSI VALID untuk {len(self.courses)} mata kuliah dengan k = {self.num_sessions_var.get()} sesi.\n"
                f"Saran: Tambah jumlah sesi (k) atau kurangi konflik.\n",
            )
            return

        k = self.num_sessions_var.get()
        lines = [
            f"=== JADWAL UJIAN OPTIMAL TANPA BENTROK (n={len(self.courses)}, k={k}) ===",
            f"Runtime: {res.runtime_ms:.4f} ms | Simpul Dikunjungi: {res.nodes_visited} | Pruning: {res.pruning_percentage:.2f}%\n",
        ]
        for s in range(1, k + 1):
            lines.append(f"[ SESI {s} ]")
            items = [c for c in self.courses if res.assignment.get(c.id) == s]
            if not items:
                lines.append("  (Kosong)")
            for c in items:
                lines.append(f"  - {c.id:<5} | {c.name:<24} | Dosen: {c.lecturer:<14} | Pengawas: {c.supervisor}")
            lines.append("")
        self.schedule_text.insert(tk.END, "\n".join(lines))

    def _update_trace_tab(self) -> None:
        for item in self.trace_tree.get_children():
            self.trace_tree.delete(item)
        if not self.last_bt_result:
            return
        for t in self.last_bt_result.traces:
            ses_str = f"Sesi {t.session}" if t.session > 0 else "-"
            self.trace_tree.insert(
                "",
                tk.END,
                values=(t.step_no, t.depth, t.action, t.course_id, ses_str, t.reason),
                tags=(t.action,),
            )

    def _draw_benchmark_chart(self) -> None:
        c = self.bench_canvas
        c.delete("all")
        w = max(450, c.winfo_width())
        h = max(250, c.winfo_height())

        if not self.benchmark_rows:
            c.create_text(
                w / 2, h / 2,
                text="Klik 'Benchmark Penuh (n=6,15,20,25)' untuk menjalankan uji empiris & menampilkan grafik.",
                fill="#64748B", font=("Helvetica", 11),
            )
            return

        pad_l, pad_r, pad_t, pad_b = 70, 30, 40, 50
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        c.create_text(w / 2, 18, text="Perbandingan Runtime (ms): Backtracking vs Naive Brute Force", font=("Helvetica", 11, "bold"), fill="#1E293B")
        c.create_line(pad_l, pad_t, pad_l, pad_t + plot_h, fill="#475569", width=1.5)
        c.create_line(pad_l, pad_t + plot_h, pad_l + plot_w, pad_t + plot_h, fill="#475569", width=1.5)

        max_val = max(max(r["bt_ms"], r["bf_ms"]) for r in self.benchmark_rows)
        max_val = max(max_val, 1.0)

        group_w = plot_w / len(self.benchmark_rows)
        bar_w = min(38, group_w * 0.28)

        for idx, r in enumerate(self.benchmark_rows):
            gx = pad_l + group_w * (idx + 0.5)
            bt_h = (r["bt_ms"] / max_val) * (plot_h - 15)
            bf_h = (r["bf_ms"] / max_val) * (plot_h - 15)

            c.create_rectangle(
                gx - bar_w - 3, pad_t + plot_h - max(bt_h, 3),
                gx - 3, pad_t + plot_h,
                fill="#3B82F6", outline="#1D4ED8"
            )
            c.create_text(gx - bar_w / 2 - 3, pad_t + plot_h - max(bt_h, 3) - 10, text=f"{r['bt_ms']:.2f}", font=("Helvetica", 8), fill="#1D4ED8")

            c.create_rectangle(
                gx + 3, pad_t + plot_h - max(bf_h, 3),
                gx + bar_w + 3, pad_t + plot_h,
                fill="#EF4444", outline="#B91C1C"
            )
            bf_lbl = ">1500*" if r["bf_timeout"] else f"{r['bf_ms']:.2f}"
            c.create_text(gx + bar_w / 2 + 3, pad_t + plot_h - max(bf_h, 3) - 10, text=bf_lbl, font=("Helvetica", 8), fill="#B91C1C")

            c.create_text(gx, pad_t + plot_h + 16, text=f"n = {r['n']}", font=("Helvetica", 9, "bold"), fill="#1E293B")

        c.create_rectangle(pad_l + 10, pad_t + 6, pad_l + 22, pad_t + 18, fill="#3B82F6", outline="#1D4ED8")
        c.create_text(pad_l + 28, pad_t + 12, text="Backtracking (ms)", anchor=tk.W, font=("Helvetica", 9), fill="#1E293B")
        c.create_rectangle(pad_l + 150, pad_t + 6, pad_l + 162, pad_t + 18, fill="#EF4444", outline="#B91C1C")
        c.create_text(pad_l + 168, pad_t + 12, text="Brute Force (ms) (*Timeout > 1500 ms)", anchor=tk.W, font=("Helvetica", 9), fill="#1E293B")


def main() -> None:
    root = tk.Tk()
    ExamSchedulerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
