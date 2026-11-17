import ast
from pathlib import Path


def _absolute_imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
        elif isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
    return found


def test_training_only_imports_shared_and_preprocessing_and_nothing_imports_training():
    root = Path(__file__).resolve().parents[1] / "ml_pipeline"
    allowed = ("ml_pipeline.shared", "ml_pipeline.preprocessing")
    for path in (root / "training").rglob("*.py"):
        for module in _absolute_imports(path):
            if module.startswith("ml_pipeline."):
                assert module.startswith(allowed), f"{path} imports {module}"
    for path in root.rglob("*.py"):
        if "training" in path.relative_to(root).parts:
            continue
        assert not any(m.startswith("ml_pipeline.training") for m in _absolute_imports(path)), path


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
