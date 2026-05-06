"""
Bubble Sort Algorithm - Step Generator
Produces detailed steps for visualization and game play.
"""

from typing import List, Dict, Any


def generate_steps(array: List[int]) -> List[Dict[str, Any]]:
    """
    Generate all steps for Bubble Sort.
    Each step contains: type, indices, array_state, explanation.
    """
    arr = array[:]
    steps = []
    n = len(arr)

    steps.append({
        "type": "init",
        "indices": [],
        "array_state": arr[:],
        "explanation": f"Starting Bubble Sort on {n} elements. We'll repeatedly compare adjacent pairs and bubble the largest values to the end.",
        "sorted_indices": [],
        "phase": "initialization"
    })

    sorted_indices = []

    for i in range(n - 1):
        swapped = False
        for j in range(n - 1 - i):
            # Compare step
            steps.append({
                "type": "compare",
                "indices": [j, j + 1],
                "array_state": arr[:],
                "explanation": f"Pass {i+1}: Comparing arr[{j}]={arr[j]} and arr[{j+1}]={arr[j+1]}. {'Since ' + str(arr[j]) + ' > ' + str(arr[j+1]) + ', a swap is needed.' if arr[j] > arr[j+1] else 'Since ' + str(arr[j]) + ' ≤ ' + str(arr[j+1]) + ', no swap needed — already in order.'}",
                "sorted_indices": sorted_indices[:],
                "phase": f"pass_{i+1}"
            })

            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swapped = True

                # Swap step
                steps.append({
                    "type": "swap",
                    "indices": [j, j + 1],
                    "array_state": arr[:],
                    "explanation": f"Swapping {arr[j+1]} and {arr[j]}: Bubble Sort moves the larger element ({arr[j+1]}) rightward toward its sorted position.",
                    "sorted_indices": sorted_indices[:],
                    "phase": f"pass_{i+1}"
                })

        sorted_indices.append(n - 1 - i)

        steps.append({
            "type": "sorted_partial",
            "indices": [n - 1 - i],
            "array_state": arr[:],
            "explanation": f"Pass {i+1} complete! Element {arr[n-1-i]} is now in its correct position at index {n-1-i}.",
            "sorted_indices": sorted_indices[:],
            "phase": f"pass_{i+1}_complete"
        })

        if not swapped:
            steps.append({
                "type": "early_termination",
                "indices": [],
                "array_state": arr[:],
                "explanation": "No swaps were made in this pass — the array is already sorted! Bubble Sort terminates early.",
                "sorted_indices": list(range(n - 1 - i, n)),
                "phase": "optimization"
            })
            sorted_indices = list(range(n))
            break

    steps.append({
        "type": "complete",
        "indices": [],
        "array_state": arr[:],
        "explanation": "Bubble Sort complete! All elements are in sorted order. Time complexity: O(n²) comparisons in the worst case.",
        "sorted_indices": list(range(n)),
        "phase": "done"
    })

    return steps


def get_info() -> Dict[str, Any]:
    return {
        "name": "Bubble Sort",
        "time_complexity": {"best": "O(n)", "average": "O(n²)", "worst": "O(n²)"},
        "space_complexity": "O(1)",
        "stable": True,
        "description": "Bubble Sort repeatedly steps through the list, compares adjacent elements, and swaps them if they're in the wrong order. The largest unsorted element 'bubbles up' to its correct position in each pass.",
        "key_concept": "Adjacent comparison & swapping",
        "when_to_use": "Small datasets or nearly sorted arrays. Best case O(n) due to early termination.",
        "fun_fact": "Despite being inefficient, Bubble Sort is one of the most educational algorithms because its logic maps directly to human intuition."
    }
