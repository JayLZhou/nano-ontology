"""nano-onto: an executable ontology for AI agents.

Objects and links say what exists. Actions say what may happen, under which
rules, with whose approval -- and nano-onto enforces that outside the model.
"""

__version__ = "0.2.0"

from .engine import ActionError, ActionResult, Actor, Engine, ObjectView, QueryPage, VersionError  # noqa: E402
from .expr import ExprError  # noqa: E402
from .schema import Ontology, SchemaError  # noqa: E402
from .store import Store, StoreError, open_store  # noqa: E402

__all__ = [
    "__version__",
    "ActionError",
    "ActionResult",
    "Actor",
    "Engine",
    "ExprError",
    "LadybugStore",
    "ObjectView",
    "Ontology",
    "QueryPage",
    "SchemaError",
    "Store",
    "StoreError",
    "VersionError",
    "open_store",
]


def __getattr__(name: str):
    if name == "LadybugStore":
        from .ladybug_store import LadybugStore

        return LadybugStore
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
