import ast
from pathlib import Path


def test_collection_and_visualization_do_not_import_each_other():
    root = Path(__file__).resolve().parents[1] / "ml_pipeline"
    forbidden = {"ml_pipeline.data_collection", "ml_pipeline.visualization"}
    for package in ("data_collection", "visualization"):
        for path in (root / package).rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8-sig"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    imported = node.module
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        imported = alias.name
                        if any(imported == other and not imported.startswith(f"ml_pipeline.{package}")
                               for other in forbidden):
                            raise AssertionError(f"{path} imports cross-package module {imported}")
                    continue
                else:
                    continue
                if any(imported == other or imported.startswith(other + ".")
                       for other in forbidden if not other.startswith(f"ml_pipeline.{package}")):
                    raise AssertionError(f"{path} imports cross-package module {imported}")
