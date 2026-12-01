# SEEM3410 Coffee Shop Operations Analysis

## Project Overview

This repository contains the simulation, experimental analysis, and results for the **SEEM3410 Coffee Shop Operations Project**.

The project evaluates the morning rush-hour operations of a Lower Manhattan coffee shop from **07:00 AM to 10:30 AM**. The main objective is to determine how staffing and automatic beverage-machine capacity affect customer waiting time, queue congestion, resource utilization, and overall operational performance.

The project combines **Discrete-Event Simulation (DES)**, **factorial experimental design**, **statistical analysis**, and **sensitivity analysis** to support the final operational recommendations.

---

## Project Workflow

```text
Historical POS Data
        │
        ▼
System & Input Modeling
        │
        ▼
Section 3
DES Model & Implementation
        │
        ▼
Section 4
Experimental Design
(2² Factorial + CRN + 30 Replications)
        │
        ▼
Simulation Results
        │
        ▼
Section 5
Results, Effects & Discussion
        │
        ▼
Section 6
Sensitivity Analysis
        │
        ▼
Section 7
Policy Brief & Recommendations
```

---

## Repository Structure

```text
SEEM3410-Coffee-Shop-DES/
│
├── README.md
│
├── src/
│   └── des_engine_section34.py
│
├── data/
│   └── Lower_Manhattan_Weekday(0700to1030)_Drinks_Cleaned.pdf
│
├── results/
│   ├── results.csv
│   ├── summary_95CI.csv
│   └── factorial_effects.csv
│
└── analysis/
    └── analysis_sections_5_7.py
```

---

# 1. Input Data

### `data/`

This folder contains the historical POS transaction data used to develop the simulation inputs.

### `Lower_Manhattan_Weekday(0700to1030)_Drinks_Cleaned.pdf`

The dataset contains weekday beverage transactions for the Lower Manhattan storefront during the **07:00–10:30 AM** morning operating window.

The historical data is used to support:

- Customer arrival patterns
- Beverage-order composition
- Product classification
- Morning demand modeling

---

# 2. Section 3 — DES Model & Implementation

### `src/des_engine_section34.py`

This is the main Python simulation engine for **Section 3 and Section 4**.

The coffee shop is modeled as a multiclass, resource-constrained queueing system.

The simulation represents:

- Customer arrivals
- Two beverage classes
- Barista resources
- Automatic beverage machines
- Class-specific queues
- Queue bypassing
- Beverage service
- Service completion
- Customer waiting time
- Queue length
- Resource utilization
- Warm-up period

### Beverage Classes

#### Class 1 — Machine-Dependent Beverages

Class 1 drinks require:

- 1 Barista
- 1 Automatic Beverage Machine

Both resources must be available before service can begin.

#### Class 2 — Manual Beverages

Class 2 drinks require:

- 1 Barista

The automatic beverage machine is not required for Class 2 service.

### Queueing Logic

The model uses two logical queues:

```text
Q1(t) → Class 1 customers
Q2(t) → Class 2 customers
```

When both a barista and machine are available, Class 1 customers are served.

If a barista is available but the machine is unavailable, Class 2 customers can bypass waiting Class 1 customers and receive service.

This represents the operational effect of the machine bottleneck.

### Warm-up Period

The simulation uses:

- **07:00–08:00:** 60-minute warm-up period
- **08:00–10:30:** 150-minute measurement period

Performance measures are collected during the measurement period.

---

# 3. Section 4 — Experimental Design & Variance Reduction

Section 4 evaluates different combinations of barista and machine capacity.

A \(2^2\) full factorial design is used.

| Factor | Low Level | High Level |
|---|---:|---:|
| Baristas | 2 | 3 |
| Machines | 1 | 2 |

This creates four experimental configurations:

| Design Point | Baristas | Machines |
|---|---:|---:|
| (1) Baseline | 2 | 1 |
| a | 3 | 1 |
| b | 2 | 2 |
| ab | 3 | 2 |

Each design point is simulated for **30 independent replications**.

Therefore:

\[
4 \times 30 = 120
\]

simulation runs are performed.

### Common Random Numbers (CRN)

Common Random Numbers are used to reduce simulation variance when comparing the four configurations.

The same random-number streams are paired across the design points within each replication, allowing more consistent comparisons between different resource configurations.

### Performance Measures

The simulation records:

- Mean customer waiting time \(W_q\)
- Mean queue length \(L_q\)
- Barista utilization
- Machine utilization

---

# 4. Simulation Results

The simulation produces three main CSV files.

### `results/results.csv`

Contains the individual results from all simulation replications.

The dataset contains:

```text
4 Design Points × 30 Replications = 120 Runs
```

The main fields include:

- Replication ID
- Design Point
- Number of Baristas
- Number of Machines
- Mean Waiting Time
- Mean Queue Length
- Barista Utilization
- Machine Utilization

### `results/summary_95CI.csv`

Contains aggregated results and **95% confidence intervals** for the experimental configurations.

The confidence interval is calculated using:

\[
\bar{Y}
\pm
t_{29,0.025}
\frac{s_Y}{\sqrt{30}}
\]

where:

- \(\bar{Y}\) = sample mean
- \(s_Y\) = sample standard deviation
- \(R=30\) replications
- \(t_{29,0.025}\approx2.045\)

### `results/factorial_effects.csv`

Contains the estimated effects from the \(2^2\) factorial experiment.

The analysis considers:

- **Main Effect A:** Change caused by increasing the number of baristas
- **Main Effect B:** Change caused by increasing the number of machines
- **Interaction Effect AB:** Combined effect of increasing both resources

The interaction effect is particularly important for determining whether additional barista and machine capacity work together to reduce the system bottleneck.

---

# 5. Section 5 — Results, Effects & Discussion

### `analysis/analysis_sections_5_7.py`

This file contains the subsequent statistical analysis based on the simulation results.

Section 5 evaluates the simulation results and investigates the effects of changing the number of baristas and machines.

The analysis focuses on:

- Comparing the four experimental configurations
- Evaluating mean waiting time
- Evaluating queue length
- Comparing resource utilization
- Calculating main effects
- Calculating interaction effects
- Interpreting the operational meaning of the factorial results

The results are used to determine which resource configuration provides the best operational performance.

---

# 6. Section 6 — Sensitivity Analysis

The project also evaluates the robustness of the recommended configuration under increased customer demand.

The sensitivity analysis applies a **20% increase in arrival rate**:

\[
\lambda_{\text{new}} = 1.20\lambda
\]

This demand-surge scenario is used to determine whether the selected resource configuration remains effective when customer demand is higher than the baseline scenario.

The purpose is to test whether the operational recommendation is robust rather than effective only under the original demand conditions.

---

# 7. Section 7 — Policy Brief & Recommendations

The final section translates the simulation and statistical findings into practical operational recommendations.

The analysis considers:

- Customer waiting time
- Queue congestion
- Barista utilization
- Machine utilization
- Factorial effects
- Interaction effects
- Performance under increased demand

The final recommendation is based on the configuration that provides the best balance between customer service performance and resource capacity.

---

# 8. How to Run the Project

## Step 1 — Install Python

Python 3.10+ is recommended.

## Step 2 — Install required packages

```bash
pip install numpy pandas scipy
```

## Step 3 — Run Sections 3 & 4

From the repository root:

```bash
python src/des_engine_section34.py
```

This runs the DES model and experimental design and generates the simulation output files.

## Step 4 — Check the results

After the simulation finishes, check:

```text
results/
├── results.csv
├── summary_95CI.csv
└── factorial_effects.csv
```

## Step 5 — Run Sections 5–7 analysis

```bash
python analysis/analysis_sections_5_7.py
```

This performs the subsequent analysis using the simulation results.

---

# 9. Quick Reference

| Section | Purpose | Main File |
|---|---|---|
| Section 1–2 | System description, data and model inputs | Report / data |
| Section 3 | DES model and implementation | `src/des_engine_section34.py` |
| Section 4 | Factorial experiment and variance reduction | `src/des_engine_section34.py` |
| Section 5 | Results and effects analysis | `analysis/analysis_sections_5_7.py` |
| Section 6 | Sensitivity analysis | `analysis/analysis_sections_5_7.py` |
| Section 7 | Policy brief and recommendations | `analysis/analysis_sections_5_7.py` |

---

# 10. Reproducibility

The project uses controlled random-number seeds and repeated simulation replications to make the experimental results reproducible.

The Section 3–4 simulation should be run first so that the required CSV result files are available before running the Sections 5–7 analysis.

---

## Project Objective

The overall objective is to use simulation and statistical analysis to answer the operational question:

> **What combination of barista and automatic beverage-machine capacity can best reduce customer waiting time and queue congestion during the morning rush hour while maintaining efficient resource utilization?**
