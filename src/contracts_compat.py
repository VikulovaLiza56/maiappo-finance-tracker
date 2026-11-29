"""Импорт PyContracts 1.8.12 на Python 3.10 и новее."""

import collections
import inspect
from collections import abc, namedtuple
from contextlib import ExitStack
from importlib import import_module

LEGACY_COLLECTION_TYPES = (
    "Callable", "Container", "Hashable", "Iterable", "Iterator", "Mapping",
    "MutableMapping", "MutableSequence", "MutableSet", "Sequence", "Set",
    "Sized",
)


def _load_contracts():
    """Возвращает устаревшие имена только на время импорта библиотеки."""
    with ExitStack() as cleanup:
        if not hasattr(inspect, "ArgSpec"):
            fields = "args varargs keywords defaults"
            inspect.ArgSpec = namedtuple("ArgSpec", fields)
            cleanup.callback(delattr, inspect, "ArgSpec")

        for name in LEGACY_COLLECTION_TYPES:
            if not hasattr(collections, name):
                setattr(collections, name, getattr(abc, name))
                cleanup.callback(delattr, collections, name)

        return import_module("contracts")


_library = _load_contracts()
contract = _library.contract
ContractNotRespected = _library.ContractNotRespected
