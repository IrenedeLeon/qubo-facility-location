"""Streamlit frontend for facility location optimization."""

import streamlit as st
import pandas as pd

import requests

from frontend.history import find_matching_runs
from frontend.execution import execute_optimization

from frontend.errors import get_http_error_message

from pydantic import ValidationError

from contracts.schemas import OptimizationRequest

from typing import cast

from contracts.types import SolverType

DEFAULT_OPENING_COSTS = [8.0, 6.0]

DEFAULT_ASSIGNMENT_COSTS = [
    [2.0, 5.0],
    [3.0, 2.0],
    [4.0, 3.0],
]

st.set_page_config(
    page_title="Facility Location Optimizer",
    layout="wide",
)

if "last_run" not in st.session_state:
    st.session_state.last_run = None

if "history" not in st.session_state:
    st.session_state.history = []

if "pending_request" not in st.session_state:
    st.session_state.pending_request = None

if "selected_run_id" not in st.session_state:
    st.session_state.selected_run_id = None

st.title("Facility Location Optimizer")
st.caption("QUBO-based optimization")

st.header("Problem dimensions")

col1, col2 = st.columns(2)

with col1:
    num_clients = st.number_input(
        "Number of clients",
        min_value=1,
        max_value=20,
        value=3,
    )

with col2:
    num_facilities = st.number_input(
        "Number of facilities",
        min_value=1,
        max_value=10,
        value=2,
    )

num_variables = num_facilities * (num_clients + 1)

st.metric("Total binary variables for the QUBO problem", num_variables)

st.header("Solver configuration")

solver = cast(
    SolverType,
    st.selectbox(
        "Solver",
        options=["simulated_annealing", "exact"],
    ),
)

num_reads = 100

if solver == "simulated_annealing":
    num_reads = st.number_input(
        "Number of reads",
        min_value=1,
        max_value=1000,
        value=100,
    )

solver_compatible = not (
    solver == "exact" and num_variables > 16
)

if not solver_compatible:
    st.warning(
        "Exact solver supports a maximum of 16 variables."
    )


assignment_costs = pd.DataFrame(
    [
        [
            DEFAULT_ASSIGNMENT_COSTS[i][j]
            if i < 3 and j < 2
            else 0.0
            for j in range(num_facilities)
        ]
        for i in range(num_clients)
    ],
    index=[
        f"Client {i + 1}"
        for i in range(num_clients)
    ],
    columns=[
        f"Facility {j + 1}"
        for j in range(num_facilities)
    ],
)


with st.form("optimization_form"):

    st.header("Opening costs")

    columns = st.columns(num_facilities)

    opening_costs = []

    for j, column in enumerate(columns):
        with column:
            cost = st.number_input(
                f"Facility {j + 1}",
                value=(
                    DEFAULT_OPENING_COSTS[j]
                    if j < len(DEFAULT_OPENING_COSTS)
                    else 10.0
                ),
                key=f"opening_{j}",
            )
            opening_costs.append(cost)

    st.header("Assignment costs")

    edited_costs = st.data_editor(
        assignment_costs,
        num_rows="fixed",
        key=f"costs_{num_clients}_{num_facilities}",
    )

    st.header("Penalty configuration")

    col1, col2 = st.columns(2)

    with col1:
        assignment_penalty = st.number_input(
            "Assignment penalty",
            min_value=0.01,
            value=10.0,
        )

    with col2:
        open_penalty = st.number_input(
            "Opening penalty",
            min_value=0.01,
            value=10.0,
        )

    submitted = st.form_submit_button(
        "Run optimization",
        disabled=not solver_compatible,
    )

request_to_execute = None

if submitted:

    st.session_state.pending_request = None

    try:
        request = OptimizationRequest(
            opening_costs=opening_costs,
            assignment_costs=edited_costs.values.tolist(),
            assignment_penalty_strength=assignment_penalty,
            open_penalty_strength=open_penalty,
            solver=solver,
            num_reads=num_reads,
        )

    except ValidationError as exc:
        st.error("Invalid optimization parameters.")

        for error in exc.errors():
            st.error(
                f"{error['loc']}: {error['msg']}"
            )

    else:
        matching_runs = find_matching_runs(
            request=request,
            history=st.session_state.history,
        )

        if matching_runs:
            st.session_state.pending_request = request
        else:
            request_to_execute = request


if st.session_state.pending_request is not None:

    pending_request = st.session_state.pending_request

    matching_runs = find_matching_runs(
        request=pending_request,
        history=st.session_state.history,
    )

    st.info(
        f"Found {len(matching_runs)} previous runs "
        "with identical parameters."
    )

    matching_ids = [
        run["run_id"]
        for run in matching_runs
    ]

    reuse_id = st.selectbox(
        "Select a previous result",
        options=matching_ids,
        format_func=lambda run_id: f"Run {run_id}",
        key="reuse_run_id",
    )

    with st.expander("Pending optimization parameters"):
        st.json(pending_request.model_dump(mode="json"))

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("Reuse previous result"):
            st.session_state.selected_run_id = reuse_id
            st.session_state.pending_request = None
            st.rerun()

    with col2:
        if st.button("Run again"):
            request_to_execute = pending_request
            st.session_state.pending_request = None

    with col3:
        if st.button("Cancel"):
            st.session_state.pending_request = None
            st.rerun()


if request_to_execute is not None:

    try:
        with st.spinner("Running optimization..."):
            run = execute_optimization(
                request=request_to_execute,
                run_id=len(st.session_state.history) + 1,
            )

    except requests.exceptions.Timeout:
        st.error("The optimization request timed out.")

    except requests.exceptions.ConnectionError:
        st.error("Could not connect to the backend.")

    except requests.exceptions.HTTPError as exc:
        st.error(get_http_error_message(exc))

    except ValidationError:
        st.error("Invalid response received from the backend.")

    except requests.exceptions.RequestException:
        st.error("An unexpected communication error occurred.")

    else:
        st.session_state.history.append(run)
        st.session_state.last_run = run
        st.session_state.selected_run_id = run["run_id"]
        st.rerun()


# Display the last successful optimization
if st.session_state.history:

    st.header("Select optimization run")

    run_ids = [
        run["run_id"]
        for run in st.session_state.history
    ]

    if st.session_state.selected_run_id not in run_ids:
        st.session_state.selected_run_id = run_ids[-1]

    selected_id = st.selectbox(
        "Optimization run",
        options=run_ids,
        key="selected_run_id",
        format_func=lambda run_id: f"Run {run_id}",
    )

    selected_run = next(
        run
        for run in st.session_state.history
        if run["run_id"] == selected_id
    )

    result = selected_run["result"]
    previous_request = selected_run["request"]

    st.header("Optimization results")

    st.caption(
         f"Displaying optimization run {selected_id}."
    )

    if result.is_feasible:
        st.success("Feasible solution found.")
    else:
        st.warning("The solution is infeasible.")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Best energy",
            f"{result.best_energy:.2f}"
        )

    with col2:
        st.metric(
            "Mean energy",
            f"{result.mean_energy:.2f}"
        )

    with col3:
        st.metric(
            "Feasible samples",
            f"{result.feasibility_rate:.2%}"
        )

    with col4:
        st.metric(
            "QUBO variables",
            result.num_variables
        )

    st.subheader("Facility status")

    decoded = result.decoded_solution

    facility_data = [
        {
            "Facility": f"Facility {j + 1}",
            "Status": "Open" if j in decoded.open_facilities else "Closed",
        }
        for j in range(result.num_facilities)
    ]

    st.dataframe(
        pd.DataFrame(facility_data),
        hide_index=True,
    )

    st.subheader("Client assignments")

    assignment_data = [
        {
            "Client": f"Client {i + 1}",
            "Assigned facilities": ", ".join(
                f"Facility {j + 1}" for j in facilities
            ) or "Unassigned",
        }
        for i, facilities in decoded.client_assignments.items()
    ]

    st.dataframe(
        pd.DataFrame(assignment_data),
        hide_index=True,
    )

    with st.expander("Optimization input parameters"):
        st.json(previous_request.model_dump(mode="json"))

    with st.expander("Raw API response"):
        st.json(result.model_dump(mode="json"))

if st.session_state.history:

    st.header("Optimization history")

    history_data = [
        {
            "Run": run["run_id"],
            "Timestamp (UTC)": run["timestamp"].strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "Solver": run["request"].solver,
            "Variables": run["result"].num_variables,
            "Best energy": run["result"].best_energy,
            "Mean energy": run["result"].mean_energy,
            "Feasible": run["result"].is_feasible,
            "API time (s)": round(run["execution_time"], 3),
        }
        for run in st.session_state.history
    ]

    st.dataframe(
        pd.DataFrame(history_data),
        hide_index=True,
    )

