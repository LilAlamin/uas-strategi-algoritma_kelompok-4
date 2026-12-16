"""
Benchmark & Verifikasi Tracing Manual untuk SK-07
Menjalankan uji coba empiris pada n = 6, 15, 20, 25 (Backtracking vs Naive Brute Force)
"""

from solver import (
    build_adjacency,
    generate_benchmark_dataset,
    get_small_dataset,
    solve_backtracking,
    solve_brute_force,
)


def main() -> None:
    print("=== VERIFIKASI DATASET SKALA KECIL (n = 6, k = 3) ===")
    courses, conflicts, k = get_small_dataset()
    adj = build_adjacency(courses, conflicts)
    for c in courses:
        print(f"  {c.id} ({c.name}, {c.lecturer}) -> Konflik: {sorted(adj[c.id])}")

    bt_res = solve_backtracking(courses, conflicts, k, record_trace=True)
    print(f"\nSolusi Backtracking Ditemukan: {bt_res.found}")
    print(f"Assignment: {bt_res.assignment}")
    print(f"Nodes Visited: {bt_res.nodes_visited}, Nodes Pruned: {bt_res.nodes_pruned}, Backtracks: {bt_res.backtracks}")
    print(f"Total Search Space (sum k^i): {bt_res.total_search_space}, Pruning Efisiensi: {bt_res.pruning_percentage:.2f}%")
    print("\n--- TRACE STEP-BY-STEP (n = 6) ---")
    for t in bt_res.traces:
        print(f"[{t.step_no:02d}] depth={t.depth} | {t.action:9s} | {t.course_id:3s} = Sesi {t.session} | {t.reason}")

    print("\n=== BENCHMARK EMPIRIS (n = 6, 15, 20, 25) ===")
    print(f"{'n':>4} | {'BT Time (ms)':>12} | {'BF Time (ms)':>14} | {'BT Nodes':>10} | {'BF Nodes':>12} | {'Pruning %':>10} | {'Status'}")
    print("-" * 85)
    for n in [6, 15, 20, 25]:
        if n == 6:
            ds_courses, ds_conf, ds_k = get_small_dataset()
        else:
            ds_courses, ds_conf, ds_k = generate_benchmark_dataset(n, k=3, seed=42)

        res_bt = solve_backtracking(ds_courses, ds_conf, ds_k, record_trace=False)
        res_bf = solve_brute_force(ds_courses, ds_conf, ds_k, timeout_sec=2.0)

        bf_time_str = f"Timeout (>2000)" if res_bf.timed_out else f"{res_bf.runtime_ms:.4f}"
        bf_nodes_str = f">{res_bf.nodes_visited}" if res_bf.timed_out else f"{res_bf.nodes_visited}"
        status = "Optimal" if res_bt.found else "No Solution"
        print(f"{n:>4} | {res_bt.runtime_ms:>12.4f} | {bf_time_str:>14} | {res_bt.nodes_visited:>10} | {bf_nodes_str:>12} | {res_bt.pruning_percentage:>9.4f}% | {status}")


if __name__ == "__main__":
    main()
