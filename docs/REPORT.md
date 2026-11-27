# Capstone Report - OS Resource-Management Simulator

## 1. Problem and Objective
Operating systems must share CPU, memory, devices and storage safely and efficiently. This project builds one
integrated Python + Bash application that simulates four resource-management functions, compares competing
algorithms on common datasets, and presents the results as tables, charts and logs.

## 2. Architecture (Phase 1)
`main.py` (menu/CLI) -> `modules/{scheduler,memory,deadlock,storage}` -> `modules/reporting` (tables/CSV/JSON/charts).
Cross-cutting: `validators` (input safety), `logger` (audit trail), `bash_bridge` (calls `scripts/*.sh`, falls back to Python).
Data flow: **input file or typed input -> validation -> algorithm -> result dicts/dataclasses -> report + trace + chart + log**.
Core data structures: `Process` / `ScheduleResult` dataclasses, gantt list of `(pid,start,end)`, deque (FIFO, RR),
matrices as lists of lists (Banker's), sorted split lists (disk SCAN family).

## 3. Implementation (Phase 2)
Four modules, 20 algorithms, one menu. Bash integration: `sysinfo.sh` (live CPU/memory/disk/process data),
`gen_workload.sh` (random workloads with a seed), `run_all.sh` / `run_tests.sh` (orchestration).

## 4. Results and Analysis (Phase 3)
**CPU scheduling** (6 processes, RR q=3; `outputs/charts/scheduler_metrics.png`):

| Algorithm | Avg WT | Avg TAT | Avg RT | Context switches |
|---|---|---|---|---|
| FCFS | 13.17 | 18.83 | 13.17 | 5 |
| SJF | 10.00 | 15.67 | 10.00 | 5 |
| SRTF | **8.50** | **14.17** | **5.67** | 6 |
| Priority | 12.67 | 18.33 | 12.67 | 5 |
| RR (q=3) | 17.83 | 23.50 | **5.67** | 12 |

*Observations:* SRTF minimises waiting/turnaround (it is provably optimal for average waiting time) at the cost of one extra
context switch and potential starvation of long jobs. Round Robin matches SRTF on response time (interactive fairness) but has the
worst waiting/turnaround and 12 switches - overhead grows as the quantum shrinks. FCFS suffers from the convoy effect (P1 = 8 units blocks all).

**Page replacement** (28 references, `outputs/charts/page_faults.png`): at 3 frames FIFO 23, LRU 20, Optimal 15, Clock 22 faults.
Optimal is always the lower bound; LRU beats FIFO at small frame counts; Clock approximates LRU cheaply. The dataset
`belady_refs.json` reproduces **Belady's anomaly** (FIFO: 9 faults with 3 frames, 10 with 4), which LRU/Optimal never show (stack algorithms).

**Memory allocation** (partitions 100/500/200/300/600, requests 212/417/112/426): Best-Fit placed all 4 processes (68.65% utilization,
433 KB internal fragmentation) while First-Fit and Worst-Fit each failed to place one (43.59%) - Worst-Fit consumed the large partition early.

**Deadlock:** the textbook state is SAFE with sequence P1->P3->P4->P0->P2; P1's request (1,0,2) is granted; the detection scenario
reports a deadlock among P1-P4.

**Disk scheduling** (head 53, 200 cylinders): FCFS 640, SSTF 236, LOOK 299, C-LOOK 322, SCAN 331, C-SCAN 382 cylinders.
SSTF cuts movement by 63% versus FCFS but can starve distant requests; LOOK/C-LOOK beat SCAN/C-SCAN by not travelling to the disk edge;
the circular variants give more uniform waiting time.

## 5. Testing and Reliability (Phase 4)
43 automated tests (`outputs/traces/test_results.txt`, all passing): textbook known-answer tests, invalid input (non-numeric,
negative, duplicate IDs, mismatched matrices, bad JSON/CSV, missing files, out-of-range disk requests), boundary cases (idle gap,
single process, 1 frame, frames > pages, quantum > burst), and end-to-end CLI tests confirming clean errors (exit code 2, no traceback).
All activity is logged to `logs/activity.log`.

## 6. Limitations and Future Work
Time is discrete; no I/O bursts or multi-level feedback queues; partitions are fixed; the memory simulator does not model TLBs.
Possible extensions: MLFQ, paging with address translation, file-system allocation (contiguous/linked/indexed), a GUI dashboard.

## 7. Conclusion
The project demonstrates that no single algorithm wins on every metric: each OS policy trades throughput, fairness, overhead and
starvation risk. The integrated simulator makes these trade-offs measurable and repeatable.
