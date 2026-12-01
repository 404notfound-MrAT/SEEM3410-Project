# SEEM3410 Coffee Shop Discrete-Event Simulation

This project implements a **Discrete-Event Simulation (DES)** in Python to study the morning-peak queueing system of a Lower Manhattan coffee shop. It models customer arrivals, drink categories, barista and beverage-machine availability, queue dispatching, and alternative staffing/equipment configurations.

The experiment compares four operating configurations using 30 replications per configuration. It reports waiting time, average queue length, resource utilization, 95% confidence intervals, and estimated factorial effects.

## 1. Project Overview

The simulated operating period is **07:00 AM to 10:30 AM** (210 minutes).

- **Warm-up period:** 07:00–08:00 AM (the first 60 minutes are excluded from performance statistics).
- **Measurement period:** 08:00–10:30 AM (150 minutes).

Customers are assigned to one of two service classes:

| Class | Description | Resources required |
|---|---|---|
| Class 1 | Machine-dependent drinks | 1 Barista + 1 automatic beverage machine |
| Class 2 | Manual drinks | 1 Barista |

The model maintains two logical waiting queues:

- `Q1`: waiting Class 1 customers.
- `Q2`: waiting Class 2 customers.

### Queue Dispatching Rule

The simulation applies conditional priority and queue bypassing:

1. If a barista and a machine are both available and `Q1` is not empty, the next Class 1 customer is served.
2. Otherwise, if a barista is available and `Q2` is not empty, the next Class 2 customer can be served.
3. A Class 2 customer can therefore bypass waiting Class 1 customers when the machine resource is unavailable.

The event engine uses a **Future Event List (FEL)** implemented as a min-heap with Python's `heapq` module. It processes arrival events and service-completion events in chronological order.

## 2. Model Inputs Currently Used in the Python Script

The following values are hard-coded in the uploaded Python script:

| Input | Current setting in code |
|---|---|
| Arrival rate, 07:00–08:00 | 1.2 customers per minute |
| Arrival rate, 08:00–09:00 | 2.4 customers per minute |
| Arrival rate, 09:00–10:00 | 2.1 customers per minute |
| Arrival rate, 10:00–10:30 | 1.5 customers per minute |
| Class 1 probability | 65% |
| Class 2 probability | 35% |
| Class 1 service time | Gamma distribution, shape = 2.5 and scale = 0.5 minutes (mean = 1.25 minutes) |
| Class 2 service time | Exponential distribution, mean = 0.75 minutes |

**Important:** These are the assumptions currently implemented in this Python file. They are not the same as the alternative POS-based proportions and drink-specific preparation times described in the project report draft (23.65% / 76.35%, with specific preparation times for individual drinks). Confirm the required assumptions with the project specification and make the code and report consistent before submitting.

The script currently uses hourly arrival-rate segments. It does not read the POS dataset directly.

## 3. Experimental Design

The script runs a \(2^2\) full factorial experiment:

- **Factor A — Number of Baristas:** low = 2, high = 3.
- **Factor B — Number of Machines:** low = 1, high = 2.

| Design point | Baristas | Machines | Scenario |
|---|---:|---:|---|
| (1) | 2 | 1 | Baseline |
| a | 3 | 1 | Add one barista |
| b | 2 | 2 | Add one machine |
| ab | 3 | 2 | Add one barista and one machine |

The default experiment uses **30 replications per design point**, giving 120 simulation runs in total.

## 4. Performance Measures

The script calculates the following measures over the 150-minute measurement window:

- **Mean waiting time (`Mean_Wq`):** average time customers wait in the queue before starting service, for customers whose service starts during the measurement window.
- **Mean queue length (`Mean_Lq`):** time-weighted average number of customers waiting across `Q1` and `Q2`.
- **Barista utilization (`Utilization_Barista`):** proportion of available barista capacity occupied by service.
- **Machine utilization (`Utilization_Machine`):** proportion of available machine capacity occupied by Class 1 service.
- **Departures:** number of service completions during the measurement window.

For each design point and performance measure, the program also calculates a two-sided **95% t-confidence interval** across the 30 replications.

The factorial analysis estimates:

- Main effect of Factor A (barista staffing).
- Main effect of Factor B (machine capacity).
- Interaction effect between Factors A and B.

## 5. Requirements

- Python 3.9 or later
- NumPy
- pandas
- SciPy

Install the dependencies with:

```bash
python -m pip install numpy pandas scipy
```

## 6. How to Run

Place the Python script and this README in the same project folder. For convenience, rename the script to `des_engine_section34.py` if it has a different filename.

Run:

```bash
python des_engine_section34.py
```

The experiment uses a fixed master seed (`3410`) so that the simulation can be reproduced with the same software environment and code.

## 7. Output Files

After a successful run, the program creates three CSV files in the current working directory.

| File | Contents |
|---|---|
| `results.csv` | Replication-level results for all four design points (expected: 120 rows) |
| `summary_95CI.csv` | Mean, sample standard deviation, and 95% confidence interval for each performance measure and design point |
| `factorial_effects.csv` | Estimated A, B, and AB effects for each performance measure |

These CSV files can be opened in Excel, Google Sheets, or other data-analysis software.

## 8. Code Structure

The main class is `LowerManhattanCoffeeShopDES`.

| Method | Purpose |
|---|---|
| `draw_service_time_class1()` | Samples a Class 1 service time |
| `draw_service_time_class2()` | Samples a Class 2 service time |
| `schedule_next_arrival()` | Schedules the next customer arrival |
| `dispatch_service()` | Applies Class 1 priority and Class 2 bypassing |
| `run()` | Executes one DES replication and calculates performance measures |

The experiment functions are:

- `calculate_ci()` — calculates a t-based confidence interval.
- `calculate_factorial_effects()` — calculates the \(2^2\) factorial effects.
- `run_experiment()` — executes all design points and replications.

## 9. Important Implementation Notes

1. **Check the input assumptions.** The code's 65% / 35% class split and its Gamma / Exponential service-time distributions differ from the POS-based drink mix and drink-specific service times described in the report draft. Update one or the other so the report accurately describes the simulation that is run.
2. **Verify the arrival process.** The code selects an hourly rate based on the hour in which the current time falls, then samples an exponential interarrival time using that rate. It does not explicitly account for an arrival interval that crosses an hourly rate-change boundary. If a mathematically exact piecewise-constant non-homogeneous Poisson process is required, the arrival-generation routine should be updated.
3. **Verify Common Random Numbers (CRN) before reporting them as implemented.** The experiment reuses each replication's `SeedSequence` object for all four design points, but the DES constructor calls `seed.spawn(4)` each time. Since `spawn()` advances the seed sequence, successive design points receive new child streams rather than identical corresponding streams. The current code is reproducible, but this seed handling does not guarantee strict matched CRN streams across the four scenarios. Correct the seed-stream handling before claiming that the experiment uses strict CRN.
4. **Interpret waiting time consistently.** `Mean_Wq` includes customers whose service starts during the measurement window; some of these customers may have arrived during the warm-up period. This is the rule implemented by the current code.

## 10. Suggested Repository Layout

```text
SEEM3410-Coffee-Shop-DES/
├── des_engine_section34.py
├── README.md
├── results.csv                 # generated after running the script
├── summary_95CI.csv            # generated after running the script
└── factorial_effects.csv       # generated after running the script
```

## Project Context

Course project for **SEEM3410 — System Modeling and Simulation**. The simulation is intended to support analysis of morning-peak coffee shop operations and comparison of staffing and machine-capacity alternatives.
