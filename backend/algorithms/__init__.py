# algorithms/__init__.py
from . import bubble, selection, insertion, merge, quick

ALGORITHMS = {
    "bubble": bubble,
    "selection": selection,
    "insertion": insertion,
    "merge": merge,
    "quick": quick,
}

def get_algorithm(name: str):
    return ALGORITHMS.get(name)

def list_algorithms():
    return {k: v.get_info() for k, v in ALGORITHMS.items()}
