
import ast
from pathlib import Path


class FrameworkCapabilityDiscovery:
    """Discover page objects, methods, signatures and pytest fixtures."""

    def __init__(self, project_root: Path | None = None):
        self.project_root = (
            project_root or Path(__file__).resolve().parent.parent
        )

        self.pages_directory = self.project_root / "framework" / "pages"
        self.conftest_path = self.project_root / "conftest.py"

    @staticmethod
    def _is_public_method(node: ast.AST) -> bool:
        return (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and not node.name.startswith("_")
        )

    @staticmethod
    def _get_annotation(node) -> str | None:
        if node is None:
            return None

        return ast.unparse(node)

    @staticmethod
    def _get_parent_names(class_node: ast.ClassDef) -> list[str]:
        parents = []

        for base in class_node.bases:
            if isinstance(base, ast.Name):
                parents.append(base.id)
            elif isinstance(base, ast.Attribute):
                parents.append(base.attr)

        return parents

    @classmethod
    def _get_method_signature(cls, method_node) -> dict:
        args = method_node.args
        parameters = []

        positional_args = args.posonlyargs + args.args
        default_start = len(positional_args) - len(args.defaults)

        for index, argument in enumerate(positional_args):

            # self and cls are implicit instance/class parameters.
            if argument.arg in ("self", "cls"):
                continue

            default_index = index - default_start
            has_default = (
                default_index >= 0
                and default_index < len(args.defaults)
            )

            parameters.append({
                "name": argument.arg,
                "kind": (
                    "positional_only"
                    if index < len(args.posonlyargs)
                    else "positional_or_keyword"
                ),
                "annotation": cls._get_annotation(argument.annotation),
                "has_default": has_default,
            })

        if args.vararg:
            parameters.append({
                "name": args.vararg.arg,
                "kind": "var_positional",
                "annotation": cls._get_annotation(args.vararg.annotation),
                "has_default": False,
            })

        for argument, default in zip(args.kwonlyargs, args.kw_defaults):
            parameters.append({
                "name": argument.arg,
                "kind": "keyword_only",
                "annotation": cls._get_annotation(argument.annotation),
                "has_default": default is not None,
            })

        if args.kwarg:
            parameters.append({
                "name": args.kwarg.arg,
                "kind": "var_keyword",
                "annotation": cls._get_annotation(args.kwarg.annotation),
                "has_default": False,
            })

        return {
            "name": method_node.name,
            "parameters": parameters,
            "return_type": cls._get_annotation(method_node.returns),
        }

    @staticmethod
    def _is_pytest_fixture(node) -> bool:
        for decorator in node.decorator_list:

            if (
                isinstance(decorator, ast.Attribute)
                and decorator.attr == "fixture"
                and isinstance(decorator.value, ast.Name)
                and decorator.value.id == "pytest"
            ):
                return True

            if (
                isinstance(decorator, ast.Call)
                and isinstance(decorator.func, ast.Attribute)
                and decorator.func.attr == "fixture"
                and isinstance(decorator.func.value, ast.Name)
                and decorator.func.value.id == "pytest"
            ):
                return True

            if (
                isinstance(decorator, ast.Name)
                and decorator.id == "fixture"
            ):
                return True

            if (
                isinstance(decorator, ast.Call)
                and isinstance(decorator.func, ast.Name)
                and decorator.func.id == "fixture"
            ):
                return True

        return False

    def _read_page_objects(self) -> list[dict]:
        page_objects = []

        if not self.pages_directory.exists():
            return page_objects

        for file_path in sorted(self.pages_directory.rglob("*.py")):

            if "__pycache__" in file_path.parts:
                continue

            try:
                source = file_path.read_text(encoding="utf-8")
                tree = ast.parse(source, filename=str(file_path))

            except (OSError, SyntaxError) as error:
                page_objects.append({
                    "file_path": str(
                        file_path.relative_to(self.project_root)
                    ),
                    "discovery_error": str(error),
                })
                continue

            for node in tree.body:

                if not isinstance(node, ast.ClassDef):
                    continue

                methods = [
                    method
                    for method in node.body
                    if self._is_public_method(method)
                ]

                direct_methods = [method.name for method in methods]

                direct_signatures = [
                    self._get_method_signature(method)
                    for method in methods
                ]

                page_objects.append({
                    "class_name": node.name,
                    "file_path": str(
                        file_path.relative_to(self.project_root)
                    ),
                    "parent_classes": self._get_parent_names(node),
                    "direct_methods": direct_methods,
                    "direct_method_signatures": direct_signatures,
                })

        return page_objects

    @staticmethod
    def _resolve_inherited_signatures(
        class_name: str,
        lookup: dict,
        visited: set[str] | None = None,
    ) -> list[dict]:

        if visited is None:
            visited = set()

        if class_name in visited:
            return []

        visited.add(class_name)

        current_class = lookup.get(class_name)

        if current_class is None:
            return []

        inherited = []
        seen_names = set()

        for parent_name in current_class["parent_classes"]:

            parent = lookup.get(parent_name)

            # External parent classes are not resolved in this version.
            if parent is None:
                continue

            parent_signatures = (
                parent["direct_method_signatures"]
                + FrameworkCapabilityDiscovery._resolve_inherited_signatures(
                    parent_name,
                    lookup,
                    visited.copy(),
                )
            )

            for signature in parent_signatures:
                method_name = signature["name"]

                if method_name not in seen_names:
                    inherited.append(signature)
                    seen_names.add(method_name)

        # Child methods override inherited methods.
        direct_names = set(current_class["direct_methods"])

        return [
            signature
            for signature in inherited
            if signature["name"] not in direct_names
        ]

    def _discover_page_objects(self) -> list[dict]:
        discovered = self._read_page_objects()

        lookup = {
            item["class_name"]: item
            for item in discovered
            if "class_name" in item
        }

        for item in discovered:

            if "class_name" not in item:
                continue

            inherited_signatures = (
                self._resolve_inherited_signatures(
                    item["class_name"],
                    lookup,
                )
            )

            item["inherited_method_signatures"] = inherited_signatures

            item["inherited_methods"] = [
                signature["name"]
                for signature in inherited_signatures
            ]

            item["method_signatures"] = (
                item["direct_method_signatures"]
                + inherited_signatures
            )

            item["methods"] = list(dict.fromkeys(
                item["direct_methods"] + item["inherited_methods"]
            ))

        return discovered

    def _discover_fixtures(self) -> list[dict]:
        fixtures = []

        if not self.conftest_path.exists():
            return fixtures

        try:
            source = self.conftest_path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(self.conftest_path))

        except (OSError, SyntaxError) as error:
            return [{
                "file_path": "conftest.py",
                "discovery_error": str(error),
            }]

        for node in tree.body:

            if (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and self._is_pytest_fixture(node)
            ):
                fixtures.append({
                    "name": node.name,
                    "file_path": "conftest.py",
                })

        return fixtures

    def discover(self) -> dict:
        return {
            "page_objects": self._discover_page_objects(),
            "fixtures": self._discover_fixtures(),
        }
