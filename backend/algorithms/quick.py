"""
Quick Sort Algorithm - Step Generator
Full partition logic visualization with pivot tracking.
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
        "explanation": f"Starting Quick Sort on {n} elements. We pick a pivot, partition the array around it, then recursively sort each partition.",
        "sorted_indices": [],
        "phase": "initialization",
        "pivot_index": None
    })

    sorted_set = set()

    def quick_sort(a: List[int], low: int, high: int, depth: int):
        if low >= high:
            if low == high:
                sorted_set.add(low)
                steps.append({
                    "type": "base_case",
                    "indices": [low],
                    "array_state": a[:],
                    "explanation": f"Single element at index {low} (value={a[low]}) — already in its correct position.",
                    "sorted_indices": list(sorted_set),
                    "phase": f"depth_{depth}",
                    "pivot_index": low
                })
            return

        # Choose pivot (last element — classic Lomuto partition)
        pivot = a[high]
        steps.append({
            "type": "pivot_select",
            "indices": [high],
            "array_state": a[:],
            "explanation": f"Selecting pivot = {pivot} (last element, index {high}) for subarray [{low}..{high}]. All elements ≤ pivot will go left, greater elements go right.",
            "sorted_indices": list(sorted_set),
            "phase": f"depth_{depth}",
            "pivot_index": high,
            "subarray": [low, high]
        })

        i = low - 1  # index of smaller element

        for j in range(low, high):
            steps.append({
                "type": "compare",
                "indices": [j, high],
                "array_state": a[:],
                "explanation": f"Comparing arr[{j}]={a[j]} with pivot={pivot}. "
                               f"{'Since ' + str(a[j]) + ' ≤ ' + str(pivot) + ', it belongs to the left partition.' if a[j] <= pivot else 'Since ' + str(a[j]) + ' > ' + str(pivot) + ', it stays in the right partition.'}",
                "sorted_indices": list(sorted_set),
                "phase": f"depth_{depth}",
                "pivot_index": high,
                "subarray": [low, high]
            })

            if a[j] <= pivot:
                i += 1
                if i != j:
                    a[i], a[j] = a[j], a[i]
                    steps.append({
                        "type": "swap",
                        "indices": [i, j],
                        "array_state": a[:],
                        "explanation": f"Swapping arr[{i}]={a[j]} and arr[{j}]={a[i]} — moving smaller element leftward to build left partition.",
                        "sorted_indices": list(sorted_set),
                        "phase": f"depth_{depth}",
                        "pivot_index": high,
                        "subarray": [low, high]
                    })

        # Place pivot in correct position
        pivot_pos = i + 1
        a[pivot_pos], a[high] = a[high], a[pivot_pos]
        sorted_set.add(pivot_pos)

        steps.append({
            "type": "pivot_place",
            "indices": [pivot_pos],
            "array_state": a[:],
            "explanation": f"Placing pivot {pivot} at its correct final position (index {pivot_pos}). Everything to the left is ≤ {pivot}, everything to the right is > {pivot}.",
            "sorted_indices": list(sorted_set),
            "phase": f"depth_{depth}",
            "pivot_index": pivot_pos,
            "subarray": [low, high]
        })

        # Recurse on left and right partitions
        steps.append({
            "type": "partition_done",
            "indices": list(range(low, high + 1)),
            "array_state": a[:],
            "explanation": f"Partition complete! Now recursively sorting left partition [{low}..{pivot_pos-1}] and right partition [{pivot_pos+1}..{high}].",
            "sorted_indices": list(sorted_set),
            "phase": f"depth_{depth}",
            "pivot_index": pivot_pos,
            "subarray": [low, high]
        })

        quick_sort(a, low, pivot_pos - 1, depth + 1)
        quick_sort(a, pivot_pos + 1, high, depth + 1)

    quick_sort(arr, 0, n - 1, 0)

    steps.append({
        "type": "complete",
        "indices": [],
        "array_state": arr[:],
        "explanation": "Quick Sort complete! Average O(n log n) time complexity. In practice, often the fastest due to excellent cache performance.",
        "sorted_indices": list(range(n)),
        "phase": "done",
        "pivot_index": None
    })

    return steps


def get_info() -> Dict[str, Any]:
    return {
        "name": "Quick Sort",
        "time_complexity": {"best": "O(n log n)", "average": "O(n log n)", "worst": "O(n²)"},
        "space_complexity": "O(log n)",
        "stable": False,
        "description": "Quick Sort selects a 'pivot' element and partitions the array into two parts: elements ≤ pivot and elements > pivot. It then recursively sorts each partition.",
        "key_concept": "Pivot selection & partitioning",
        "when_to_use": "General-purpose sorting. In-place with O(log n) stack space. Fastest in practice for random data.",
        "fun_fact": "Quick Sort was developed by Tony Hoare in 1959. Despite O(n²) worst case, randomized pivot selection makes worst case extremely rare."
    }
