
from pathlib import Path

from models.test_generation import GeneratedTest


class TestFileWriter:
    """Write human-approved generated tests to Python files."""

    def __init__(self):
        self.project_root = Path.cwd().resolve()
        self.test_directory = (
            self.project_root / "tests" / "ui"
        ).resolve()

    def write(
        self,
        approved_tests: list[GeneratedTest]
    ) -> list[str]:

        if not approved_tests:
            raise ValueError(
                "No approved tests available to write."
            )

        # Group tests by their destination file.
        grouped_tests: dict[str, list[GeneratedTest]] = {}

        for test in approved_tests:
            grouped_tests.setdefault(
                test.file_path, []
            ).append(test)

        written_files = []

        for relative_path, tests in grouped_tests.items():

            target_path = Path(relative_path)

            # Only allow relative Python paths under tests/ui.
            if target_path.is_absolute():
                raise ValueError(
                    f"Absolute paths are not allowed: {relative_path}"
                )

            if (
                target_path.suffix != ".py"
                or target_path.parts[:2] != ("tests", "ui")
            ):
                raise ValueError(
                    f"Invalid test destination: {relative_path}"
                )

            resolved_path = (
                self.project_root / target_path
            ).resolve()

            # Prevent writing outside tests/ui.
            if not resolved_path.is_relative_to(
                self.test_directory
            ):
                raise ValueError(
                    f"Test path is outside tests/ui: {relative_path}"
                )

            # Create the destination directory if necessary.
            resolved_path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            # Read existing content or start with an empty file.
            if resolved_path.exists():
                existing_content = resolved_path.read_text(
                    encoding="utf-8"
                )
            else:
                existing_content = ""

            new_test_blocks = []

            for test in tests:

                # Unique marker for this generated test.
                marker = (
                    f"# Generated scenario: {test.scenario_id} "
                    f"| Test: {test.test_name}"
                )

                # Avoid appending the same test again.
                if (
                    marker in existing_content
                    or f"def {test.test_name}(" in existing_content
                ):
                    print(
                        f"Skipping existing test: {test.test_name}"
                    )
                    continue

                test_block = (
                    f"{marker}\n"
                    f"{test.code.strip()}"
                )

                new_test_blocks.append(test_block)

                # Update in-memory content to prevent duplicates
                # within the same writer execution.
                existing_content += "\n\n" + test_block

            # Nothing new to write for this file.
            if not new_test_blocks:
                continue

            # Append new tests while preserving existing content.
            with resolved_path.open(
                "a",
                encoding="utf-8"
            ) as file:

                if resolved_path.stat().st_size > 0:
                    file.write("\n\n")

                file.write(
                    "\n\n".join(new_test_blocks)
                )

                file.write("\n")

            written_files.append(
                str(resolved_path.relative_to(self.project_root))
            )

            print(
                f"Written {len(new_test_blocks)} test(s) "
                f"to {relative_path}"
            )

        return written_files
