"""
Selection Sort Algorithm - Step Generator
"""

from typing import List, Dict, Any


def generate_steps(array: List[int]) -> List[Dict[str, Any]]:
    arr = array[:]
    steps = []
    n = len(arr)

    steps.append({
        "type": "init",
        "indices": [],
        "array_state": arr[:],
        "explanation": f"Starting Selection Sort on {n} elements. We'll find the minimum element in the unsorted portion and place it at the beginning each pass.",
        "sorted_indices": [],
        "phase": "initialization",
        "min_index": None
    })

    sorted_indices = []

    for i in range(n - 1):
        min_idx = i

        steps.append({
            "type": "find_min_start",
            "indices": [i],
            "array_state": arr[:],
            "explanation": f"Pass {i+1}: Starting search for the minimum in the unsorted portion (indices {i} to {n-1}). Current assumed minimum: {arr[i]} at index {i}.",
            "sorted_indices": sorted_indices[:],
            "phase": f"pass_{i+1}",
            "min_index": min_idx
        })

        for j in range(i + 1, n):
            steps.append({
                "type": "compare",
                "indices": [j, min_idx],
                "array_state": arr[:],
                "explanation": f"Comparing arr[{j}]={arr[j]} with current minimum arr[{min_idx}]={arr[min_idx]}. {'arr[' + str(j) + ']=' + str(arr[j]) + ' is smaller — updating minimum!' if arr[j] < arr[min_idx] else 'Not smaller, keeping current minimum ' + str(arr[min_idx]) + '.'}",
                "sorted_indices": sorted_indices[:],
                "phase": f"pass_{i+1}",
                "min_index": min_idx
            })

            if arr[j] < arr[min_idx]:
                min_idx = j
                steps.append({
                    "type": "new_minimum",
                    "indices": [min_idx],
                    "array_state": arr[:],
                    "explanation": f"New minimum found! arr[{min_idx}]={arr[min_idx]} is now the smallest in the unsorted portion.",
                    "sorted_indices": sorted_indices[:],
                    "phase": f"pass_{i+1}",
                    "min_index": min_idx
                })

        if min_idx != i:
            arr[i], arr[min_idx] = arr[min_idx], arr[i]
            steps.append({
                "type": "swap",
                "indices": [i, min_idx],
                "array_state": arr[:],
                "explanation": f"Minimum element {arr[i]} found at index {min_idx}. Swapping it with element at position {i} to place it in the correct sorted position.",
                "sorted_indices": sorted_indices[:],
                "phase": f"pass_{i+1}",
                "min_index": i
            })
        else:
            steps.append({
                "type": "no_swap",
                "indices": [i],
                "array_state": arr[:],
                "explanation": f"No swap needed — {arr[i]} is already the minimum and already at position {i}.",
                "sorted_indices": sorted_indices[:],
                "phase": f"pass_{i+1}",
                "min_index": i
            })

        sorted_indices.append(i)
        steps.append({
            "type": "sorted_partial",
            "indices": [i],
            "array_state": arr[:],
            "explanation": f"Pass {i+1} done! {arr[i]} is now correctly placed at index {i}. {i+1} element(s) sorted.",
            "sorted_indices": sorted_indices[:],
            "phase": f"pass_{i+1}_complete",
            "min_index": None
        })

    sorted_indices.append(n - 1)
    steps.append({
        "type": "complete",
        "indices": [],
        "array_state": arr[:],
        "explanation": "Selection Sort complete! All elements are in sorted order. Time complexity: O(n²) due to finding the minimum n times.",
        "sorted_indices": list(range(n)),
        "phase": "done",
        "min_index": None
    })

    return steps


def get_info() -> Dict[str, Any]:
    return {
        "name": "Selection Sort",
        "time_complexity": {"best": "O(n²)", "average": "O(n²)", "worst": "O(n²)"},
        "space_complexity": "O(1)",
        "stable": False,
        "description": "Selection Sort divides the array into sorted and unsorted portions. It repeatedly selects the smallest element from the unsorted portion and places it at the end of the sorted portion.",
        "key_concept": "Find minimum, place in position",
        "when_to_use": "When memory writes are expensive (fewer swaps than Bubble Sort). Small arrays.",
        "fun_fact": "Selection Sort always makes exactly n-1 swaps regardless of input — useful when swap operations are costly."
    }
