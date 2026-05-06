"""
Insertion Sort Algorithm - Step Generator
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
        "explanation": f"Starting Insertion Sort on {n} elements. We build a sorted subarray one item at a time, inserting each new element into its correct position.",
        "sorted_indices": [0],
        "phase": "initialization",
        "key_index": None
    })

    for i in range(1, n):
        key = arr[i]
        j = i - 1

        steps.append({
            "type": "pick_key",
            "indices": [i],
            "array_state": arr[:],
            "explanation": f"Picking key element: arr[{i}] = {key}. We will insert this into the correct position in the sorted portion (indices 0 to {i-1}).",
            "sorted_indices": list(range(i)),
            "phase": f"pass_{i}",
            "key_index": i
        })

        if j >= 0 and arr[j] <= key:
            steps.append({
                "type": "compare",
                "indices": [j, i],
                "array_state": arr[:],
                "explanation": f"Comparing key {key} with arr[{j}]={arr[j]}. Since {arr[j]} ≤ {key}, key stays in place — already correctly positioned!",
                "sorted_indices": list(range(i)),
                "phase": f"pass_{i}",
                "key_index": i
            })
        
        shifted = False
        while j >= 0 and arr[j] > key:
            steps.append({
                "type": "compare",
                "indices": [j, j + 1],
                "array_state": arr[:],
                "explanation": f"Comparing key {key} with arr[{j}]={arr[j]}. Since {arr[j]} > {key}, we shift {arr[j]} one position right to make room.",
                "sorted_indices": list(range(i)),
                "phase": f"pass_{i}",
                "key_index": j + 1
            })

            arr[j + 1] = arr[j]
            shifted = True

            steps.append({
                "type": "shift",
                "indices": [j, j + 1],
                "array_state": arr[:],
                "explanation": f"Shifted {arr[j+1]} from index {j} to index {j+1}. Continuing leftward search for key {key}'s correct position.",
                "sorted_indices": list(range(i)),
                "phase": f"pass_{i}",
                "key_index": j
            })

            j -= 1

        arr[j + 1] = key
        if shifted or j + 1 != i:
            steps.append({
                "type": "insert",
                "indices": [j + 1],
                "array_state": arr[:],
                "explanation": f"Inserting key {key} at index {j+1}. All larger elements have been shifted right, creating space for {key}.",
                "sorted_indices": list(range(i + 1)),
                "phase": f"pass_{i}",
                "key_index": j + 1
            })

        steps.append({
            "type": "sorted_partial",
            "indices": list(range(i + 1)),
            "array_state": arr[:],
            "explanation": f"Pass {i} done! Sorted subarray now has {i+1} elements: {arr[:i+1]}",
            "sorted_indices": list(range(i + 1)),
            "phase": f"pass_{i}_complete",
            "key_index": None
        })

    steps.append({
        "type": "complete",
        "indices": [],
        "array_state": arr[:],
        "explanation": "Insertion Sort complete! The entire array is sorted. Time complexity: O(n²) worst case, but O(n) for nearly sorted arrays.",
        "sorted_indices": list(range(n)),
        "phase": "done",
        "key_index": None
    })

    return steps


def get_info() -> Dict[str, Any]:
    return {
        "name": "Insertion Sort",
        "time_complexity": {"best": "O(n)", "average": "O(n²)", "worst": "O(n²)"},
        "space_complexity": "O(1)",
        "stable": True,
        "description": "Insertion Sort builds the final sorted array one element at a time. Like sorting playing cards in your hand — pick up each card and insert it into the right position.",
        "key_concept": "Build sorted subarray by inserting each element",
        "when_to_use": "Nearly sorted data, small datasets, or as a sub-routine in hybrid algorithms like Timsort.",
        "fun_fact": "Insertion Sort is the algorithm most humans naturally use when sorting a hand of playing cards!"
    }
