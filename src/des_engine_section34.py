import numpy as np
import pandas as pd
from heapq import heappush, heappop
from collections import deque
from numpy.random import SeedSequence, default_rng
import scipy.stats as stats


class LowerManhattanCoffeeShopDES:
    def __init__(self, c_baristas, m_machines, T=210.0, t0=60.0, seed=None):
        """
        Parameters
        ----------
        c_baristas : int
            Number of active baristas.
        m_machines : int
            Number of active espresso machines.
        T : float
            Total simulation horizon in minutes.
            210 mins = 07:00 to 10:30 AM.
        t0 : float
            Warm-up deletion period in minutes.
            60 mins = 07:00 to 08:00 AM.
        seed : int or numpy.random.SeedSequence
            Random seed stream used for CRN reproducibility.
        """
        self.c_baristas = c_baristas
        self.m_machines = m_machines
        self.T = T
        self.t0 = t0

        # ------------------------------------------------------------------
        # CRN random streams
        # The same replication SeedSequence is supplied to every design
        # point. Four independent streams are then created for:
        # arrivals, drink class, Class 1 service, Class 2 service.
        # ------------------------------------------------------------------
        if isinstance(seed, SeedSequence):
            arr_s, class_s, s1_s, s2_s = seed.spawn(4)
        else:
            master_seed = 3410 if seed is None else seed
            arr_s, class_s, s1_s, s2_s = SeedSequence(master_seed).spawn(4)

        self.rng_arr = default_rng(arr_s)
        self.rng_class = default_rng(class_s)
        self.rng_s1 = default_rng(s1_s)
        self.rng_s2 = default_rng(s2_s)

        # ------------------------------------------------------------------
        # State variables
        # N(t) = (Q1(t), Q2(t), C_b(t), M_b(t))
        # ------------------------------------------------------------------
        self.clock = 0.0
        self.free_baristas = c_baristas
        self.free_machines = m_machines

        self.Q1 = deque()  # Class 1: machine-dependent
        self.Q2 = deque()  # Class 2: manual

        # FEL item:
        # (event_time, priority, sequence_id, event_type, customer_id)
        self.fel = []
        self.seq_counter = 0

        # ------------------------------------------------------------------
        # Piecewise-constant NHPP hourly rates (arrivals / minute)
        # Retained from the supplied original file.
        # ------------------------------------------------------------------
        self.hourly_rates = {
            7: 1.2,
            8: 2.4,
            9: 2.1,
            10: 1.5
        }

        # ------------------------------------------------------------------
        # Time-integrated statistics over [t0, T)
        # ------------------------------------------------------------------
        self.area_Q1 = 0.0
        self.area_Q2 = 0.0
        self.area_barista_busy = 0.0
        self.area_machine_busy = 0.0

        # Waiting times for customers whose service starts in the
        # measurement window.
        self.waits_in_window = []

        # Number of departures whose completion occurs in [t0, T).
        self.departures_in_window = 0

    # ======================================================================
    # Random variate generation
    # ======================================================================

    def draw_service_time_class1(self):
        """
        Class 1: Gamma(k=2.5, scale=0.5)
        Mean = 2.5 * 0.5 = 1.25 minutes.
        """
        return self.rng_s1.gamma(shape=2.5, scale=0.5)

    def draw_service_time_class2(self):
        """
        Class 2: Exponential(mean=0.75 minutes).
        """
        return self.rng_s2.exponential(scale=0.75)

    def schedule_next_arrival(self, current_time):
        """
        Generate the next arrival time from the piecewise-constant
        arrival-rate process.
        """
        current_hour = int(7 + (current_time // 60))
        rate = self.hourly_rates.get(current_hour, 1.8)

        interarrival = self.rng_arr.exponential(1.0 / rate)
        return current_time + interarrival

    # ======================================================================
    # Dispatch logic
    # ======================================================================

    def record_wait_if_in_window(self, arrival_time):
        """
        Record queue waiting time only when service starts during
        the measurement window [t0, T).
        """
        if self.clock >= self.t0:
            self.waits_in_window.append(self.clock - arrival_time)

    def dispatch_service(self):
        """
        Conditional priority and queue-bypassing logic.

        Rule 1:
          If a Barista and Machine are both free and Q1 is non-empty,
          serve Class 1.

        Rule 2:
          If a Barista is free and Q2 is non-empty, serve Class 2.
          This allows Q2 to bypass Q1 when the machine is unavailable.
        """
        dispatched = True

        while dispatched:
            dispatched = False

            # --------------------------------------------------------------
            # Rule 1: Class 1 has priority when both resources are free.
            # --------------------------------------------------------------
            if (
                self.free_baristas > 0
                and self.free_machines > 0
                and len(self.Q1) > 0
            ):
                cust_id, arr_time = self.Q1.popleft()

                self.record_wait_if_in_window(arr_time)

                self.free_baristas -= 1
                self.free_machines -= 1

                service_time = self.draw_service_time_class1()

                self.seq_counter += 1
                heappush(
                    self.fel,
                    (
                        self.clock + service_time,
                        0,
                        self.seq_counter,
                        "class1_completion",
                        cust_id
                    )
                )

                dispatched = True

            # --------------------------------------------------------------
            # Rule 2: Class 2 can bypass Q1 if a Barista is free.
            # --------------------------------------------------------------
            elif self.free_baristas > 0 and len(self.Q2) > 0:
                cust_id, arr_time = self.Q2.popleft()

                self.record_wait_if_in_window(arr_time)

                self.free_baristas -= 1

                service_time = self.draw_service_time_class2()

                self.seq_counter += 1
                heappush(
                    self.fel,
                    (
                        self.clock + service_time,
                        0,
                        self.seq_counter,
                        "class2_completion",
                        cust_id
                    )
                )

                dispatched = True

    # ======================================================================
    # Main DES engine
    # ======================================================================

    def run(self):
        # --------------------------------------------------------------
        # Schedule first arrival
        # --------------------------------------------------------------
        first_arrival = self.schedule_next_arrival(0.0)

        self.seq_counter += 1
        heappush(
            self.fel,
            (
                first_arrival,
                1,
                self.seq_counter,
                "arrival",
                1
            )
        )

        next_customer_id = 1

        # --------------------------------------------------------------
        # Event loop
        # --------------------------------------------------------------
        while self.clock < self.T and self.fel:

            event_time, priority, seq, event_type, cust_id = heappop(self.fel)

            # Do not accumulate statistics after T.
            until = min(event_time, self.T)

            # ----------------------------------------------------------
            # Time-weighted sample-path integrals.
            # Only accumulate over the measurement window [t0, T).
            # ----------------------------------------------------------
            measurement_start = max(self.clock, self.t0)
            dt = max(0.0, until - measurement_start)

            self.area_Q1 += len(self.Q1) * dt
            self.area_Q2 += len(self.Q2) * dt

            busy_baristas = self.c_baristas - self.free_baristas
            busy_machines = self.m_machines - self.free_machines

            self.area_barista_busy += busy_baristas * dt
            self.area_machine_busy += busy_machines * dt

            self.clock = until

            if self.clock >= self.T:
                break

            # ----------------------------------------------------------
            # Arrival event
            # ----------------------------------------------------------
            if event_type == "arrival":

                # Retained from supplied original model:
                # 65% Class 1, 35% Class 2.
                is_class1 = self.rng_class.random() < 0.65

                if is_class1:
                    self.Q1.append((cust_id, self.clock))
                else:
                    self.Q2.append((cust_id, self.clock))

                # Schedule the next arrival.
                next_customer_id += 1
                next_arrival = self.schedule_next_arrival(self.clock)

                self.seq_counter += 1
                heappush(
                    self.fel,
                    (
                        next_arrival,
                        1,
                        self.seq_counter,
                        "arrival",
                        next_customer_id
                    )
                )

                self.dispatch_service()

            # ----------------------------------------------------------
            # Class 1 completion
            # ----------------------------------------------------------
            elif event_type == "class1_completion":

                self.free_baristas += 1
                self.free_machines += 1

                if self.clock >= self.t0:
                    self.departures_in_window += 1

                self.dispatch_service()

            # ----------------------------------------------------------
            # Class 2 completion
            # ----------------------------------------------------------
            elif event_type == "class2_completion":

                self.free_baristas += 1

                if self.clock >= self.t0:
                    self.departures_in_window += 1

                self.dispatch_service()

        # ==================================================================
        # Calculate performance measures
        # ==================================================================

        H = max(1e-12, self.T - self.t0)

        mean_Lq = (self.area_Q1 + self.area_Q2) / H

        utilization_barista = (
            self.area_barista_busy / (self.c_baristas * H)
        )

        utilization_machine = (
            self.area_machine_busy / (self.m_machines * H)
        )

        mean_Wq = (
            np.mean(self.waits_in_window)
            if self.waits_in_window
            else 0.0
        )

        return {
            "Baristas": self.c_baristas,
            "Machines": self.m_machines,
            "Mean_Wq": mean_Wq,
            "Mean_Lq": mean_Lq,
            "Utilization_Barista": utilization_barista,
            "Utilization_Machine": utilization_machine,
            "Departures": self.departures_in_window
        }


# ==========================================================================
# Section 4 helpers
# ==========================================================================

def calculate_ci(values, confidence=0.95):
    """
    Calculate mean, sample standard deviation, t-based confidence interval,
    and margin of error for a set of replication observations.
    """
    values = np.asarray(values, dtype=float)
    n = len(values)

    mean = np.mean(values)

    if n < 2:
        return {
            "Mean": mean,
            "Std": np.nan,
            "CI_Lower": np.nan,
            "CI_Upper": np.nan,
            "Half_Width": np.nan
        }

    sample_std = np.std(values, ddof=1)

    alpha = 1.0 - confidence
    t_critical = stats.t.ppf(1.0 - alpha / 2.0, df=n - 1)

    half_width = t_critical * sample_std / np.sqrt(n)

    return {
        "Mean": mean,
        "Std": sample_std,
        "CI_Lower": mean - half_width,
        "CI_Upper": mean + half_width,
        "Half_Width": half_width
    }


def calculate_factorial_effects(summary_df, response):
    """
    Calculate 2^2 factorial effects using the four design-point means.

    Design points:
        (1)  = A low,  B low
        a    = A high, B low
        b    = A low,  B high
        ab   = A high, B high

    Main effect A:
        [(a) + (ab)] / 2 - [(1) + (b)] / 2

    Main effect B:
        [(b) + (ab)] / 2 - [(1) + (a)] / 2

    Interaction AB:
        [(1) + (ab)] / 2 - [(a) + (b)] / 2
    """

    means = summary_df.set_index("Design_Point")[response]

    y_1 = means["(1)"]
    y_a = means["a"]
    y_b = means["b"]
    y_ab = means["ab"]

    effect_A = ((y_a + y_ab) / 2.0) - ((y_1 + y_b) / 2.0)
    effect_B = ((y_b + y_ab) / 2.0) - ((y_1 + y_a) / 2.0)
    effect_AB = ((y_1 + y_ab) / 2.0) - ((y_a + y_b) / 2.0)

    return pd.DataFrame({
        "Response": [response, response, response],
        "Effect": ["A (Baristas)", "B (Machines)", "AB (Interaction)"],
        "Estimate": [effect_A, effect_B, effect_AB]
    })


def run_experiment(replications=30, master_seed=3410):
    """
    Run the complete 2^2 factorial experiment.

    Four design points:
        (1): c=2, m=1
        a  : c=3, m=1
        b  : c=2, m=2
        ab : c=3, m=2

    Common Random Numbers:
        Each replication receives one child SeedSequence.
        The same replication seed is reused across all four design points.
    """

    scenarios = [
        ("(1)", "Baseline (c=2, m=1)", 2, 1),
        ("a",   "Staff+1 (c=3, m=1)", 3, 1),
        ("b",   "Machine+1 (c=2, m=2)", 2, 2),
        ("ab",  "Dual Expand (c=3, m=2)", 3, 2)
    ]

    master_ss = SeedSequence(master_seed)
    replication_seeds = master_ss.spawn(replications)

    records = []

    for r in range(replications):

        # Same seed for all design points in this replication -> CRN.
        rep_seed = replication_seeds[r]

        for design_point, description, c, m in scenarios:

            sim = LowerManhattanCoffeeShopDES(
                c_baristas=c,
                m_machines=m,
                T=210.0,
                t0=60.0,
                seed=rep_seed
            )

            result = sim.run()

            records.append({
                "Replication_ID": r + 1,
                "Design_Point": design_point,
                "Design_Description": description,
                "Baristas": c,
                "Machines": m,
                "Mean_Wq": result["Mean_Wq"],
                "Mean_Lq": result["Mean_Lq"],
                "Utilization_Barista": result["Utilization_Barista"],
                "Utilization_Machine": result["Utilization_Machine"],
                "Departures": result["Departures"]
            })

    return pd.DataFrame(records)


# ==========================================================================
# Main program
# ==========================================================================

if __name__ == "__main__":

    print("=" * 75)
    print("SEEM3410 DES - Section 3 & Section 4")
    print("Lower Manhattan Coffee Shop: 07:00 - 10:30")
    print("=" * 75)

    R = 30

    # ----------------------------------------------------------------------
    # 1. Run 2^2 factorial experiment with R=30 replications.
    # ----------------------------------------------------------------------
    results = run_experiment(replications=R, master_seed=3410)

    # ----------------------------------------------------------------------
    # 2. Save required replication-level CSV.
    # ----------------------------------------------------------------------
    required_columns = [
        "Replication_ID",
        "Design_Point",
        "Baristas",
        "Machines",
        "Mean_Wq",
        "Mean_Lq",
        "Utilization_Barista",
        "Utilization_Machine"
    ]

    results[required_columns].to_csv("results.csv", index=False)

    print("\n[1/3] results.csv saved successfully.")
    print("Rows:", len(results))
    print("Expected rows:", R * 4)

    # ----------------------------------------------------------------------
    # 3. Calculate replication summary and 95% CIs.
    # ----------------------------------------------------------------------
    response_columns = [
        "Mean_Wq",
        "Mean_Lq",
        "Utilization_Barista",
        "Utilization_Machine"
    ]

    summary_rows = []

    for design_point in ["(1)", "a", "b", "ab"]:

        subset = results[
            results["Design_Point"] == design_point
        ]

        for response in response_columns:

            ci = calculate_ci(
                subset[response].to_numpy(),
                confidence=0.95
            )

            summary_rows.append({
                "Design_Point": design_point,
                "Response": response,
                "Mean": ci["Mean"],
                "Std": ci["Std"],
                "CI_95_Lower": ci["CI_Lower"],
                "CI_95_Upper": ci["CI_Upper"],
                "CI_95_Half_Width": ci["Half_Width"]
            })

    ci_summary = pd.DataFrame(summary_rows)

    ci_summary.to_csv("summary_95CI.csv", index=False)

    print("[2/3] summary_95CI.csv saved successfully.")

    # ----------------------------------------------------------------------
    # 4. Calculate factorial effects.
    # ----------------------------------------------------------------------
    design_means = (
        results
        .groupby("Design_Point")[response_columns]
        .mean()
        .loc[["(1)", "a", "b", "ab"]]
        .reset_index()
    )

    factorial_effects = pd.concat(
        [
            calculate_factorial_effects(
                design_means,
                response
            )
            for response in response_columns
        ],
        ignore_index=True
    )

    factorial_effects.to_csv(
        "factorial_effects.csv",
        index=False
    )

    print("[3/3] factorial_effects.csv saved successfully.")

    # ----------------------------------------------------------------------
    # Terminal summary
    # ----------------------------------------------------------------------
    print("\n" + "=" * 75)
    print("Mean Performance by Design Point")
    print("=" * 75)

    print(
        design_means.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    print("\n" + "=" * 75)
    print("95% Confidence Intervals")
    print("=" * 75)

    print(
        ci_summary.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    print("\n" + "=" * 75)
    print("2^2 Factorial Effects")
    print("=" * 75)

    print(
        factorial_effects.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    print("\nFiles generated:")
    print("  - results.csv")
    print("  - summary_95CI.csv")
    print("  - factorial_effects.csv")
