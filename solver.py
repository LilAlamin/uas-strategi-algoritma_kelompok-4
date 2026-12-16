"""
Core Solver for SK-07: Penjadwalan Slot Ujian & Pengawas Mata Kuliah Tanpa Bentrok
Strategi: Backtracking (Constraint Satisfaction Problem / Graph Coloring)
Pembanding: Naive Brute Force (Enumerasi Penuh k^n)
"""

from dataclasses import dataclass, field
import random
import time
from typing import Dict, List, Optional, Tuple


@dataclass
class Course:
    id: str
    name: str
    lecturer: str
    supervisor: str = ""


@dataclass
class TraceStep:
    step_no: int
    depth: int
    course_id: str
    session: int
    action: str  # "TRY", "ASSIGN", "PRUNE", "BACKTRACK", "SOLVED"
    reason: str
    assignment_snapshot: Dict[str, int]


@dataclass
class SolveResult:
    found: bool
    assignment: Dict[str, int]
    runtime_ms: float
    nodes_visited: int
    nodes_pruned: int
    total_search_space: int
    pruning_percentage: float
    backtracks: int
    traces: List[TraceStep] = field(default_factory=list)
    timed_out: bool = False


def build_adjacency(courses: List[Course], conflicts: List[Tuple[str, str]]) -> Dict[str, set]:
    """Membangun adjacency list graf konflik dari daftar mata kuliah dan sisi konflik."""
    adj: Dict[str, set] = {c.id: set() for c in courses}
    # Konflik implisit: dosen pengampu sama
    for i in range(len(courses)):
        for j in range(i + 1, len(courses)):
            if courses[i].lecturer.strip().lower() == courses[j].lecturer.strip().lower():
                adj[courses[i].id].add(courses[j].id)
                adj[courses[j].id].add(courses[i].id)
    # Konflik eksplisit: irisan mahasiswa pengulang / bentrok lainnya
    for u, v in conflicts:
        if u in adj and v in adj and u != v:
            adj[u].add(v)
            adj[v].add(u)
    return adj


def is_safe(course_id: str, session: int, assignment: Dict[str, int], adj: Dict[str, set]) -> Tuple[bool, Optional[str]]:
    """Bounding function: cek apakah penempatan mata kuliah pada sesi tertentu bebas bentrok."""
    for neighbor in adj[course_id]:
        if assignment.get(neighbor) == session:
            return False, neighbor
    return True, None


def solve_backtracking(
    courses: List[Course],
    conflicts: List[Tuple[str, str]],
    num_sessions: int = 3,
    record_trace: bool = True,
    max_trace_steps: int = 2000,
) -> SolveResult:
    """Menyelesaikan penjadwalan ujian menggunakan Backtracking (Graph Coloring)."""
    adj = build_adjacency(courses, conflicts)
    course_ids = [c.id for c in courses]
    n = len(course_ids)

    assignment: Dict[str, int] = {}
    traces: List[TraceStep] = []
    stats = {
        "nodes_visited": 0,
        "nodes_pruned": 0,
        "backtracks": 0,
        "step_no": 0,
    }

    def log_trace(depth: int, cid: str, session: int, action: str, reason: str) -> None:
        if not record_trace or len(traces) >= max_trace_steps:
            return
        stats["step_no"] += 1
        traces.append(
            TraceStep(
                step_no=stats["step_no"],
                depth=depth,
                course_id=cid,
                session=session,
                action=action,
                reason=reason,
                assignment_snapshot=dict(assignment),
            )
        )

    def backtrack(idx: int) -> bool:
        if idx == n:
            log_trace(idx, "ALL", 0, "SOLVED", "Semua mata kuliah berhasil dijadwalkan tanpa bentrok.")
            return True

        cid = course_ids[idx]
        for s in range(1, num_sessions + 1):
            stats["nodes_visited"] += 1
            safe, conflict_with = is_safe(cid, s, assignment, adj)
            if safe:
                assignment[cid] = s
                log_trace(idx, cid, s, "ASSIGN", f"{cid} -> Sesi {s} (aman, tidak bentrok)")
                if backtrack(idx + 1):
                    return True
                # Backtrack
                del assignment[cid]
                stats["backtracks"] += 1
                log_trace(idx, cid, s, "BACKTRACK", f"Mundur dari {cid} = Sesi {s} karena cabang berikutnya buntu")
            else:
                stats["nodes_pruned"] += 1
                log_trace(idx, cid, s, "PRUNE", f"Pangkas {cid} = Sesi {s} (bentrok dengan {conflict_with})")
        return False

    t0 = time.perf_counter()
    found = backtrack(0)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    # Total ruang pencarian teoretis (internal + leaf nodes pada pohon k-ary)
    # Untuk konsistensi perbandingan jumlah simpul pohon penuh: sum_{i=1..n} k^i
    total_space = sum(num_sessions ** i for i in range(1, n + 1)) if n <= 25 else (num_sessions ** n)
    # Persentase simpul yang tidak perlu dieksplorasi dibanding ruang pencarian penuh
    if total_space > 0:
        pruning_pct = max(0.0, (1.0 - (stats["nodes_visited"] / total_space)) * 100.0)
    else:
        pruning_pct = 0.0

    return SolveResult(
        found=found,
        assignment=assignment if found else {},
        runtime_ms=elapsed_ms,
        nodes_visited=stats["nodes_visited"],
        nodes_pruned=stats["nodes_pruned"],
        total_search_space=total_space,
        pruning_percentage=pruning_pct,
        backtracks=stats["backtracks"],
        traces=traces,
    )


def solve_brute_force(
    courses: List[Course],
    conflicts: List[Tuple[str, str]],
    num_sessions: int = 3,
    timeout_sec: float = 2.0,
) -> SolveResult:
    """
    Pendekatan Naif (Brute Force):
    Membangkitkan seluruh kombinasi penugasan sesi (k^n) tanpa pruning di simpul internal,
    lalu memvalidasi seluruh kendala pada simpul daun.
    """
    adj = build_adjacency(courses, conflicts)
    course_ids = [c.id for c in courses]
    n = len(course_ids)
    assignment: Dict[str, int] = {}
    stats = {"nodes_visited": 0, "timed_out": False}
    t0 = time.perf_counter()

    def is_valid_complete() -> bool:
        for u in course_ids:
            for v in adj[u]:
                if assignment[u] == assignment[v]:
                    return False
        return True

    def enumerate_all(idx: int) -> bool:
        if stats["nodes_visited"] % 5000 == 0 and (time.perf_counter() - t0) > timeout_sec:
            stats["timed_out"] = True
            return False
        if idx == n:
            return is_valid_complete()
        cid = course_ids[idx]
        for s in range(1, num_sessions + 1):
            stats["nodes_visited"] += 1
            assignment[cid] = s
            if enumerate_all(idx + 1):
                return True
            if stats["timed_out"]:
                return False
        return False

    found = enumerate_all(0)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    total_space = sum(num_sessions ** i for i in range(1, n + 1))

    return SolveResult(
        found=found,
        assignment=dict(assignment) if found else {},
        runtime_ms=elapsed_ms,
        nodes_visited=stats["nodes_visited"],
        nodes_pruned=0,
        total_search_space=total_space,
        pruning_percentage=0.0,
        backtracks=0,
        traces=[],
        timed_out=stats["timed_out"],
    )


def get_small_dataset() -> Tuple[List[Course], List[Tuple[str, str]], int]:
    """
    Dataset Skala Kecil (n = 6, k = 3) untuk SK-07.
    Dirancang agar memiliki konflik dosen dan mahasiswa pengulang yang memicu
    pruning & backtracking secara nyata.
    """
    courses = [
        Course("MK1", "Strategi Algoritma", "Bu Retno", "Pengawas A"),
        Course("MK2", "Struktur Data", "Pak Budi", "Pengawas B"),
        Course("MK3", "Basis Data", "Bu Sari", "Pengawas C"),
        Course("MK4", "Sistem Operasi", "Pak Budi", "Pengawas D"),
        Course("MK5", "Jaringan Komputer", "Pak Andi", "Pengawas E"),
        Course("MK6", "Pemrograman Web", "Bu Sari", "Pengawas F"),
    ]
    # Konflik eksplisit (irisan mahasiswa pengulang); konflik dosen (MK2-MK4, MK3-MK6) otomatis terdeteksi
    conflicts = [
        ("MK1", "MK2"),
        ("MK1", "MK3"),
        ("MK1", "MK6"),
        ("MK2", "MK3"),
        ("MK3", "MK5"),
        ("MK4", "MK5"),
        ("MK5", "MK6"),
    ]
    return courses, conflicts, 3


def generate_benchmark_dataset(n: int, k: int = 3, seed: int = 42) -> Tuple[List[Course], List[Tuple[str, str]], int]:
    """
    Menghasilkan dataset skala besar yang dijamin memiliki solusi valid untuk k sesi
    (menggunakan konstruksi k-partite agar validasi k-coloring selalu feasible)
    sekaligus cukup padat konflik untuk menguji performa Backtracking vs Brute Force.
    """
    rng = random.Random(seed + n)
    lecturers = [f"Dosen_{(i % max(4, n // 2)) + 1}" for i in range(n)]
    # Pastikan dosen yang sama berada di partisi sesi berbeda agar tetap k-colorable
    true_group = [i % k for i in range(n)]
    courses = [
        Course(
            id=f"MK{i+1}",
            name=f"Mata Kuliah {i+1}",
            lecturer=f"Dosen_{true_group[i]}_{i // k if (i // k) > 0 else 0}",
            supervisor=f"Pengawas_{(i % 8) + 1}",
        )
        for i in range(n)
    ]
    # Buat beberapa dosen sama di partisi berbeda (aman terhadap k-coloring)
    for i in range(n):
        courses[i].lecturer = f"Dosen_{(i // k) + 1}"

    conflicts: List[Tuple[str, str]] = []
    # Tambahkan sisi antar partisi berbeda dengan probabilitas ~0.45
    for i in range(n):
        for j in range(i + 1, n):
            if true_group[i] != true_group[j] and rng.random() < 0.45:
                conflicts.append((courses[i].id, courses[j].id))

    return courses, conflicts, k
