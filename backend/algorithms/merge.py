"""
Merge Sort Algorithm - Step Generator
Recursive divide-and-conquer with full step tracing.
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
        "explanation": f"Starting Merge Sort on {n} elements. We'll recursively divide the array in half, sort each half, then merge them back together.",
        "sorted_indices": [],
        "phase": "initialization",
        "subarray": [0, n - 1]
    })

    def merge_sort(a: List[int], left: int, right: int, depth: int):
        if left >= right:
            steps.append({
                "type": "base_case",
                "indices": [left],
                "array_state": a[:],
                "explanation": f"Base case reached: subarray of size 1 at index {left} (value={a[left]}) is trivially sorted.",
                "sorted_indices": [],
                "phase": f"depth_{depth}",
                "subarray": [left, right]
            })
            return

        mid = (left + right) // 2

        steps.append({
            "type": "divide",
            "indices": list(range(left, right + 1)),
            "array_state": a[:],
            "explanation": f"Dividing subarray [{left}..{right}] at midpoint {mid}. Left half: [{left}..{mid}], Right half: [{mid+1}..{right}].",
            "sorted_indices": [],
            "phase": f"depth_{depth}",
            "subarray": [left, right],
            "mid": mid
        })

        merge_sort(a, left, mid, depth + 1)
        merge_sort(a, mid + 1, right, depth + 1)

        # Merge step
        steps.append({
            "type": "merge_start",
            "indices": list(range(left, right + 1)),
            "array_state": a[:],
            "explanation": f"Merging sorted halves [{left}..{mid}] and [{mid+1}..{right}] back into a sorted subarray.",
            "sorted_indices": [],
            "phase": f"depth_{depth}",
            "subarray": [left, right],
            "mid": mid
        })

        left_arr = a[left:mid + 1]
        right_arr = a[mid + 1:right + 1]
        i = j = 0
        k = left

        while i < len(left_arr) and j < len(right_arr):
            steps.append({
                "type": "compare",
                "indices": [left + i, mid + 1 + j],
                "array_state": a[:],
                "explanation": f"Comparing left[{i}]={left_arr[i]} with right[{j}]={right_arr[j]}. "
                               f"{'Left is smaller — placing ' + str(left_arr[i]) + ' into position ' + str(k) + '.' if left_arr[i] <= right_arr[j] else 'Right is smaller — placing ' + str(right_arr[j]) + ' into position ' + str(k) + '.'}",
                "sorted_indices": [],
                "phase": f"depth_{depth}",
                "subarray": [left, right],
                "mid": mid
            })

            if left_arr[i] <= right_arr[j]:
                a[k] = left_arr[i]
                steps.append({
                    "type": "place",
                    "indices": [k],
                    "array_state": a[:],
                    "explanation": f"Placed {a[k]} at position {k} from the left subarray.",
                    "sorted_indices": [],
                    "phase": f"depth_{depth}",
                    "subarray": [left, right]
                })
                i += 1
            else:
                a[k] = right_arr[j]
                steps.append({
                    "type": "place",
                    "indices": [k],
                    "array_state": a[:],
                    "explanation": f"Placed {a[k]} at position {k} from the right subarray.",
                    "sorted_indices": [],
                    "phase": f"depth_{depth}",
                    "subarray": [left, right]
                })
                j += 1
            k += 1

        while i < len(left_arr):
            a[k] = left_arr[i]
            steps.append({
                "type": "place",
                "indices": [k],
                "array_state": a[:],
                "explanation": f"Remaining left element {a[k]} placed at position {k}.",
                "sorted_indices": [],
                "phase": f"depth_{depth}",
                "subarray": [left, right]
            })
            i += 1
            k += 1

        while j < len(right_arr):
            a[k] = right_arr[j]
            steps.append({
                "type": "place",
                "indices": [k],
                "array_state": a[:],
                "explanation": f"Remaining right element {a[k]} placed at position {k}.",
                "sorted_indices": [],
                "phase": f"depth_{depth}",
                "subarray": [left, right]
            })
            j += 1
            k += 1

        steps.append({
            "type": "merge_complete",
            "indices": list(range(left, right + 1)),
            "array_state": a[:],
            "explanation": f"Merge of [{left}..{right}] complete! This subarray is now sorted: {a[left:right+1]}",
            "sorted_indices": list(range(left, right + 1)) if right == n - 1 and left == 0 else [],
            "phase": f"depth_{depth}",
            "subarray": [left, right]
        })

    merge_sort(arr, 0, n - 1, 0)

    steps.append({
        "type": "complete",
        "indices": [],
        "array_state": arr[:],
        "explanation": "Merge Sort complete! Achieved O(n log n) time complexity by dividing the problem into halves each time.",
        "sorted_indices": list(range(n)),
        "phase": "done",
        "subarray": [0, n - 1]
    })

    return steps


def get_info() -> Dict[str, Any]:
    return {
        "name": "Merge Sort",
        "time_complexity": {"best": "O(n log n)", "average": "O(n log n)", "worst": "O(n log n)"},
        "space_complexity": "O(n)",
        "stable": True,
        "description": "Merge Sort uses divide-and-conquer: split the array into halves recursively until each subarray has one element, then merge them back in sorted order.",
        "key_concept": "Divide and conquer — recursively split, then merge",
        "when_to_use": "Large datasets, linked lists, external sorting. Guaranteed O(n log n) always.",
        "fun_fact": "Merge Sort was invented by John von Neumann in 1945 and is the basis of Python's built-in sort (Timsort)."
    }
