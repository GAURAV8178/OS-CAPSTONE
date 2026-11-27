# OS Resource-Management Simulator (Python + Bash Capstone)

An integrated simulator of four core operating-system resource-management functions with
a single menu-driven entry point, automatic comparison tables, charts, logs and a 43-case test suite.

| Module | Algorithms | Key metrics |
|---|---|---|
| **CPU Scheduling** | FCFS, SJF, SRTF, Priority, Round Robin | waiting / turnaround / response time, CPU %, throughput, context switches, Gantt |
| **Memory** | FIFO, LRU, Optimal, Clock page replacement; First/Best/Worst-Fit allocation | faults, hit ratio, Belady's anomaly, internal fragmentation, utilization |
| **Deadlock** | Banker's safety + resource-request, deadlock detection | safe sequence, grant/deny reason, deadlocked set |
| **Storage** | FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK | total head movement, average seek, head path |
| **Reporting / Bash** | ASCII tables, CSV/JSON, 7 PNG charts, traces | `sysinfo.sh`, `gen_workload.sh`, `run_all.sh`, `run_tests.sh` |

## 1. Requirements
* Python 3.8+ (tested on 3.12). Optional: `matplotlib` for charts (`pip install -r requirements.txt`).
  Without it the program still runs; charts are skipped with a message.
* Bash is optional. On Windows install Git for Windows (Git Bash) or use WSL. If Bash is missing the
  Python fallback is used automatically - nothing breaks.

## 2. Run in VS Code (quick start)
1. `File > Open Folder...` and choose this `os_capstone` folder.
2. Open the terminal (`Ctrl + ~`) and run:
   ```
   pip install -r requirements.txt
   python main.py
   ```
   (use `python3` on Mac/Linux). The interactive menu appears.
3. Or press **F5** and pick a ready-made configuration (Menu / Full Analysis / Unit Tests).

## 3. Commands
```
python main.py                  # interactive menu
python main.py all              # everything: charts + traces + CSV/JSON in outputs/
python main.py scheduler --quantum 4 --file data/processes.csv
python main.py memory --file data/belady_refs.json
python main.py deadlock --file data/banker.json
python main.py storage --file data/disk.json
python main.py sysinfo          # host info collected by Bash
python main.py all --no-charts  # skip matplotlib
python -m unittest discover -s tests -v     # tests
bash scripts/run_all.sh         # tests + analysis in one go (Git Bash / Linux / Mac)
bash scripts/gen_workload.sh 8 42   # random workload CSV from Bash
python scripts/make_screenshots.py  # regenerate outputs/screenshots/*.png
```

## 4. Project layout
```
main.py                 menu + CLI, orchestrates all modules
modules/scheduler.py    CPU scheduling        modules/memory.py     paging + allocation
modules/deadlock.py     Banker's/detection    modules/storage.py    disk scheduling
modules/reporting.py    tables, CSV/JSON, charts
modules/validators.py   input validation      modules/logger.py     logs/activity.log
modules/bash_bridge.py  Python <-> Bash (with fallback)
scripts/                sysinfo.sh gen_workload.sh run_all.sh run_tests.sh setup.sh make_screenshots.py
data/                   sample inputs (processes.csv, page_refs.json, belady_refs.json, memory.json, banker.json, disk.json)
tests/                  43 unit + integration tests
outputs/                charts/, traces/, screenshots/, *.csv, *.json  (generated evidence)
docs/REPORT.md          concise technical report
```

## 5. Input formats
* `processes.csv`: header `pid,arrival,burst,priority` (priority optional; lower number = higher priority).
* `page_refs.json`: `{"reference_string":[...], "frames":[2,3,4]}`; `memory.json`: `{"partitions":[...], "requests":[...]}` (KB).
* `banker.json`: `allocation`, `max`, `available`, optional `request {process, resources}` and detection matrices.
* `disk.json`: `head`, `disk_size`, `direction` (up/down), `requests`.

## 6. Reliability features
Every input is validated (type, range, shape, duplicates, empty/missing/corrupt files); errors print a clear
`ERROR:` line with exit code 2 and no traceback. All actions and errors are logged to `logs/activity.log`
(rotating). Edge cases handled: idle CPU gaps, single process, quantum > burst, 1 frame, frames > pages,
duplicate disk requests, head at boundary, unsafe/invalid Banker's states.

## 7. Design notes / conventions
* Scheduling uses integer time units; SRTF is simulated per tick; ties break by arrival then PID.
* C-SCAN / C-LOOK count the return jump as head movement; SCAN/C-SCAN go to the physical disk end, LOOK/C-LOOK only to the last request.
* Fixed-partition allocation: one process per partition; internal fragmentation = partition - process size.
* Results verified against textbook values (e.g. FIFO/LRU/OPT = 15/12/9 faults; disk totals 640/236/331/382/299/322).
