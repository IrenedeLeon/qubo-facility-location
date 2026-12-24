"""Run facility location optimization using the application workflow."""

from pathlib import Path

from src.configuration import load_configuration
from src.application.workflow import solve_facility_location
from src.application.models import OptimizationResult

CONFIG_PATH = Path("configs/problem_configuration.yml")


def print_result(result: OptimizationResult) -> None:
    """Display optimization results."""

    print("\nProblem dimensions:")
    print(f"  Clients: {result['num_clients']}")
    print(f"  Facilities: {result['num_facilities']}")
    print(f"  Binary variables: {result['num_variables']}")

    print("\nOptimization results:")
    print(f"  Solver: {result['solver']}")
    print(f"  Best energy: {result['best_energy']:.2f}")
    print(f"  Feasible: {result['is_feasible']}")

    print("\nBest binary configuration:")

    for variable, value in sorted(result["sample"].items()):
        print(f"  {variable}: {value}")

    print("\nSampling metrics:")
    print(f"  Feasible samples: {result['num_feasible']}")
    print(f"  Feasibility rate: {result['feasibility_rate']:.1%}")
    print(f"  Mean energy: {result['mean_energy']:.2f}")


def main() -> None:
    """Load configuration and execute the optimization workflow."""

    print("=" * 60)
    print("FACILITY LOCATION OPTIMIZATION")
    print("=" * 60)

    config = load_configuration(CONFIG_PATH)

    print(f"\nProblem: {config['problem']['name']}")

    result = solve_facility_location(
        opening_costs=config["opening_costs"],
        assignment_costs=config["assignment_costs"],
        assignment_penalty_strength=config["penalties"]["assignment"],
        open_penalty_strength=config["penalties"]["open"],
        solver="simulated_annealing",
        num_reads=100,
    )

    print_result(result)

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
