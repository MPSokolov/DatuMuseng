# scenes/__init__.py
import importlib
import inspect
import pkgutil
from typing import TYPE_CHECKING
from .base import ParallelScene, Scene, _run_side

if TYPE_CHECKING:
  from .scene1 import Scene1
  from .scene2 import Scene2
  from .scene3 import Scene3
  from .scene4 import Scene4
  from .scene5 import Scene5
  from .scene6 import Scene6
  from .scene7 import Scene7

__all__ = ["Scene", "ParallelScene", "_run_side"]

for _, module_name, _ in pkgutil.iter_modules(__path__):
  if module_name == "base":
    continue
  module = importlib.import_module(f"{__name__}.{module_name}")
  for attr_name, obj in inspect.getmembers(module, inspect.isclass):
    if issubclass(obj, (Scene, ParallelScene)) and obj not in (Scene, ParallelScene):
      globals()[attr_name] = obj
      __all__.append(attr_name)
