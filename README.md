# QUBO Facility Location

[![CI](https://github.com/IrenedeLeon/qubo-facility-location/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/IrenedeLeon/qubo-facility-location/actions/workflows/ci.yml)

This project solves the Uncapacitated Facility Location Problem (UFLP) by writing it as a QUBO. It can be solved with D-Wave's exact solver or with simulated annealing. It also includes a FastAPI backend and a Streamlit interface.

<p align="center">
  <img src="figures/streamlit/streamlit_input.png" alt="Streamlit form with the costs and penalties of the reference instance" width="49%" valign="top">
  <img src="figures/streamlit/streamlit_results.png" alt="Streamlit results: only facility 2 is open, with energy 16" width="49%" valign="top">
</p>

This is a useful reference optimization problem to illustrate and study how to work with a QUBO. The project covers:

- checking that the QUBO gives the right solution, by comparing it with the exact optimum;
- finding how large the penalties must be for the constraints to hold;
- studying the effect of the number of reads in simulated annealing;
- studying scalability, from 8 to 102 binary variables.

## Quick start

Git, Docker and Docker Compose are required.

```bash
git clone https://github.com/IrenedeLeon/qubo-facility-location.git
cd qubo-facility-location
docker compose up --build -d
```

The application is then available at http://localhost:8501, and it is stopped with `docker compose down`.

## Formulation

Given a set of candidate facilities and clients, the goal is to choose which facilities to open and which one serves each client, at minimum total cost.

The binary variables are $y_j$ (facility $j$ is open) and $x_{ij}$ (client $i$ is assigned to facility $j$). With opening costs $f_j$ and assignment costs $c_{ij}$, the cost is

$$C(x,y) = \sum_j f_j y_j + \sum_{i,j} c_{ij} x_{ij}$$

Two constraints are added as penalties. Each client is assigned to exactly one facility:

$$P_{\mathrm{assignment}} = \lambda_a \sum_i \left(\sum_j x_{ij} - 1\right)^2$$

and only to an open one ($x_{ij} \leq y_j$):

$$P_{\mathrm{open}} = \lambda_o \sum_{i,j} x_{ij}(1-y_j)$$

The Hamiltonian is $H = C + P_{\mathrm{assignment}} + P_{\mathrm{open}}$, so $H = C$ for feasible solutions. It is built with PyQUBO and converted to a `dimod` binary quadratic model.

### Reference instance

Three clients and two facilities, which gives 8 binary variables.

| | Facility A | Facility B |
|---|---:|---:|
| Opening cost | 8 | 6 |
| Client 1 | 2 | 5 |
| Client 2 | 3 | 2 |
| Client 3 | 4 | 3 |

The optimum is to open only B, with cost 16.

### Penalty strengths

On this instance, all ground states are feasible when $\lambda_o > 3$ (with $\lambda_a = 10$) and when $\lambda_a > 16/3$ (with $\lambda_o = 10$). At the threshold itself, feasible and infeasible states have the same energy. The experiments use $\lambda_a = \lambda_o = 10$. These thresholds are specific to this instance.

## Results

### Independent validation

Each solution is checked against the constraints of the original problem, not just its QUBO energy:

1. every client is assigned exactly once;
2. every facility with clients is open.

For small instances, `dimod.ExactSolver` tries every state and gives the true optimum. On the reference instance it returns energy 16 with a feasible solution, which matches $C^{*}=16$. This check matters because the minimum of a QUBO is only useful if the QUBO represents the original problem.

### Simulated annealing

The BQM is also solved with `neal.SimulatedAnnealingSampler`. It is stochastic, so each experiment is repeated several times. A **read** is one sampled solution, and a **run** is one call to the sampler with a given number of reads.

Two metrics are used. The **optimal sample rate** is the fraction of reads that return the known optimum:

$$r_{\mathrm{optimal}} = \frac{N_{\mathrm{optimal\ samples}}}{N_{\mathrm{samples}}}$$

The **run success rate** is the fraction of runs that find the optimum at least once:

$$r_{\mathrm{success}} = \frac{N_{\mathrm{successful\ runs}}}{N_{\mathrm{runs}}}$$

They answer different questions. With more reads, a run has more chances to find the optimum, even if each read is just as likely to be optimal as before.

### Sampling-budget experiment

The reference problem is solved with 10, 50, 100, 500 and 1000 reads per run, with 20 runs for each.

#### Optimal sample rate

![Optimal sample rate](results/figures/annealing_optimal_rate.png)

Between 61% and 63% of the reads are optimal, whatever the number of reads. With more reads, this value varies less from run to run, but each read does not get better. The optimum is found in all runs, even with 10 reads.

#### Sampled energy

![Mean sampled energy](results/figures/annealing_mean_energy.png)

The mean energy behaves in the same way: it stays around 16.4, and it varies less between runs as reads are added.

Taking more samples does not change the distribution being sampled; instead, it is better estimated.

### Scalability experiment

To study scalability, the number of facilities is fixed at two and the number of clients is increased from 3 to 50, that is, from 8 to 102 binary variables:

$$n = N_f + N_c N_f = 2 + 2N_c$$

The number of possible states is $2^n$. The assignment costs repeat the pattern of the reference instance, so these are synthetic instances, not real logistics data.

Simulated annealing uses the same budget for every size: 20 runs of 100 reads. The exact solver is only run up to 22 variables. The optimum $C^{*}$ is computed directly from the two-facility structure and used as the reference.

### Exact-optimum recovery

![Exact-optimum recovery](results/figures/scalability_optimal_recovery.png)

With a fixed budget, the optimum becomes harder to find as the problem grows. Up to 22 variables, it is found in all runs. The run success rate drops to 85% at 32 variables and to 10% at 42, and from 62 variables on the optimum is not observed.

A measured rate of 0% means that no optimal sample appeared within this budget, and it should not be understood as the probability being zero.

### Solution quality

A run that misses the optimum can still give a very good solution. To measure this, the best feasible solution of each run is compared with the optimum using the relative optimality gap:

$$g = \frac{C_{\mathrm{best}} - C_{\mathrm{opt}}}{C_{\mathrm{opt}}}$$

where $C_{\mathrm{best}}$ is the cost of the best feasible solution found in the run and $C_{\mathrm{opt}}$ is the optimal cost.

![Relative optimality gap](results/figures/scalability_optimality_gap.png)

| Binary variables | Run success | Mean relative gap |
|---:|---:|---:|
| 8 | 100% | 0.00% |
| 22 | 100% | 0.00% |
| 32 | 85% | 0.31% |
| 42 | 10% | 1.75% |
| 62 | 0% | 2.86% |
| 82 | 0% | 4.30% |
| 102 | 0% | 4.81% |

At 102 variables, the optimal cost is 130 and the best solution of each run costs 136.3 ± 1.2 on average. Feasibility stays close to 100% for all sizes. The optimum is therefore lost much earlier than the ability to find good solutions.

These values are taken from [`results/scalability_analysis.csv`](results/scalability_analysis.csv). The sampler is not seeded, which may lead to different values among different runs.

### Runtime behavior

![Observed solver runtime](results/figures/scalability_runtime.png)

The exact solver checks all $2^n$ states, so its runtime grows exponentially: about 3 s at 22 variables. Simulated annealing draws the same number of samples for every size (20 runs of 100 reads), and takes about 2.6 s at 102 variables, including the analysis of the samples.

This is not a computational speedup: one method explores every state and the other only a fixed number of samples.

## Architecture

```mermaid
flowchart TD
    U[Browser] --> F[Streamlit frontend]
    F <-->|HTTP / JSON| A[FastAPI backend]
    A --> W[Application layer]
    W --> C[Optimization core]
    W --> M[Analysis and metrics]
    C --> E[Exact solver]
    C --> S[Simulated annealing]
```

The code is organised in layers:

- `src/core`: the QUBO model, the solvers and the constraint checks. It does not depend on the web code, so it can be used directly from Python.
- `src/application`: input validation and decoding of the solutions.
- `src/analysis`: metrics, experiments and plots.
- `api` and `frontend`: the FastAPI backend and the Streamlit interface.
- `contracts`: the request and response schemas and the shared types, used by the API, the frontend and the application layer.

With Docker Compose, the backend and the frontend run as two services, and only the frontend is accessible from the host, at `127.0.0.1:8501`.

## API

The backend is a REST API built with FastAPI. When it is running locally (see [Development](#development)), a problem can be solved with:

```bash
curl -X POST http://127.0.0.1:8000/optimization/solve \
    -H "Content-Type: application/json" \
    -d '{
        "opening_costs": [8.0, 6.0],
        "assignment_costs": [[2.0, 5.0], [3.0, 2.0], [4.0, 3.0]],
        "assignment_penalty_strength": 10.0,
        "open_penalty_strength": 10.0,
        "solver": "exact"
    }'
```

The `solver` field can be `exact` or `simulated_annealing` (the default), and `num_reads` sets the number of reads of the latter. Invalid requests return 422, and a request sent while another one is being solved returns 503. The full schema is available at http://127.0.0.1:8000/docs.

With Docker Compose, the API is not accessible from the host.

## Development

The project uses Python 3.11 and Conda. The environment is created with:

```bash
conda env create -f environment.yml
conda activate qubo-facility-location
```

The backend and the frontend are started in two terminals:

```bash
python -m uvicorn api.main:app --reload
python -m streamlit run frontend/app.py
```

The experiments and figures are reproduced with the following commands. The analysis and plotting ones overwrite files in `results/`.

```bash
python -m executables.run_facility_location
python -m executables.analyze_penalties
python -m executables.analyze_annealing
python -m executables.analyze_scalability
python -m executables.plot_annealing
python -m executables.plot_scalability
```

Pylint, Mypy, the tests and the coverage check are run with:

```bash
python scripts/run_checks.py
```

There are 138 tests, with a combined coverage of 99.35%. GitHub Actions runs these checks, builds and tests the Docker images, and audits the dependencies.

## Limitations

- The benchmark instances are synthetic.
- Only classical solvers are used, and the results show no quantum advantage or speedup.
- Simulated annealing does not guarantee the optimum, and the penalty strengths do not guarantee feasibility on other instances.
- The application accepts up to 16 variables with the exact solver, and up to 1000 variables and 1000 reads with simulated annealing.
- It is meant for local use: there is no authentication, and the history is lost with the session.
- Transitive dependencies are not locked.
- The frontend audit ignores the Pillow vulnerability `CVE-2026-137940`. As of December 22, 2026, no patched version had been identified, and no direct use of the affected functionality was found. This must be reviewed before any public deployment, and when a patched version is available.
