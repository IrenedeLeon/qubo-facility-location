"""Streamlit frontend for facility location optimization."""

import streamlit as st
import pandas as pd

import requests

from frontend.api_client import solve_optimization

from pydantic import ValidationError

from contracts.schemas import OptimizationRequest


st.set_page_config(
    page_title="Facility Location Optimizer",
    layout="wide",
)

if "last_run" not in st.session_state:
    st.session_state.last_run = None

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

solver = st.selectbox(
    "Solver",
    options=["simulated_annealing", "exact"],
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
    0.0,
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
                min_value=0.0,
                value=10.0,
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

if submitted:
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
        try:
            with st.spinner("Running optimization..."):
                result = solve_optimization(request)

        except requests.exceptions.ConnectionError:
            st.error("Could not connect to the backend.")

        except requests.exceptions.Timeout:
            st.error("The optimization request timed out.")

        except requests.exceptions.HTTPError as exc:
            st.error(f"Backend error: {exc}")

        except ValidationError:
            st.error("Invalid response received from the backend.")

        except requests.exceptions.RequestException:
            st.error("An unexpected communication error occurred.")

        else:
            st.session_state.last_run = {
                "request": request,
                "result": result,
            }


# Display the last successful optimization
if st.session_state.last_run is not None:

    last_run = st.session_state.last_run

    result = last_run["result"]
    previous_request = last_run["request"]

    st.header("Optimization results")

    st.caption(
        "Results correspond to the last successful optimization."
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