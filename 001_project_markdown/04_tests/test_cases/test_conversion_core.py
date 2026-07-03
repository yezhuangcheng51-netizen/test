from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "02_src"
    / "modules"
    / "document-to-markdown"
    / "scripts"
    / "conversion_core.py"
)
SPEC = importlib.util.spec_from_file_location("conversion_core_under_test", CORE_PATH)
assert SPEC and SPEC.loader
core = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = core
SPEC.loader.exec_module(core)


class ConversionCoreTests(unittest.TestCase):
    def test_engine_routing(self) -> None:
        self.assertEqual(core.select_engine(Path("paper.pdf"), "general", "auto"), "markitdown")
        self.assertEqual(core.select_engine(Path("paper.pdf"), "research", "auto"), "mineru")
        self.assertEqual(core.select_engine(Path("paper.pdf"), "research", "markitdown"), "markitdown")
        self.assertEqual(core.select_engine(Path("report.docx"), "research", "mineru"), "markitdown")

    def test_discovery_is_recursive_and_filtered(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "nested").mkdir()
            (root / "a.PDF").write_bytes(b"pdf")
            (root / "nested" / "b.docx").write_bytes(b"docx")
            (root / "ignored.txt").write_text("ignored", encoding="utf-8")
            names = {path.name for path in core.discover_inputs(root)}
            self.assertEqual(names, {"a.PDF", "b.docx"})

    def test_output_inside_input_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(ValueError):
                core.validate_roots(root, root / "output")

    def test_long_result_path_uses_alias(self) -> None:
        output = Path("C:/output")
        relative = Path("nested") / ("x" * 230 + ".docx")
        result = core.result_directory(output, relative)
        self.assertIn("_long_paths", result.parts)

    def test_mineru_reserve_aliases_moderately_long_names(self) -> None:
        output = Path("C:/output")
        relative = Path("x" * 110 + ".pdf")
        result = core.result_directory(output, relative, reserve=140)
        self.assertIn("_long_paths", result.parts)

    def test_markitdown_conversion_writes_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sample.html"
            output = root / "output"
            source.write_text("<h1>Hello</h1>", encoding="utf-8")
            with mock.patch.object(core, "convert_with_markitdown", return_value=("# Hello", {"v": "test"})):
                result = core.convert_file(
                    source,
                    source,
                    output,
                    core.ConversionOptions(profile="general"),
                )
            self.assertEqual(result["status"], "success")
            result_dir = output / "sample.html"
            self.assertEqual((result_dir / "document.md").read_text(encoding="utf-8").strip(), "# Hello")
            metadata = json.loads((result_dir / "conversion.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["selected_engine"], "markitdown")
            self.assertEqual(metadata["source_sha256"], core.sha256_file(source))

    def test_markitdown_worker_command_uses_dedicated_python(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sample.html"
            result_dir = root / "result"
            python_executable = root / "venv" / "Scripts" / "python.exe"
            python_executable.parent.mkdir(parents=True)
            python_executable.write_bytes(b"placeholder")
            source.write_text("<h1>Hello</h1>", encoding="utf-8")
            result_dir.mkdir()

            def fake_run(command, **kwargs):
                (result_dir / ".markitdown-worker.md").write_text("# Hello\n", encoding="utf-8")
                return subprocess_result(
                    0,
                    json.dumps({"markitdown_version": "0.1.5", "worker_python": str(python_executable)}),
                    "",
                )

            with mock.patch.object(core.subprocess, "run", side_effect=fake_run):
                markdown, details = core.convert_with_markitdown(
                    source=source,
                    result_dir=result_dir,
                    markitdown_python=python_executable,
                )
            self.assertEqual(markdown.strip(), "# Hello")
            self.assertEqual(Path(details["command"][0]), python_executable.resolve())

    def test_mineru_adapter_preserves_artifacts_and_cleans_staging(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "论文.pdf"
            output = root / "output"
            result_dir = output / "论文.pdf"
            source.write_bytes(b"%PDF-test")

            def fake_run(command, **kwargs):
                artifacts = Path(command[command.index("-o") + 1])
                markdown = artifacts / "source" / "auto" / "source.md"
                markdown.parent.mkdir(parents=True, exist_ok=True)
                markdown.write_text("# Paper", encoding="utf-8")
                return subprocess_result(0, "ok", "")

            with mock.patch.object(core.subprocess, "run", side_effect=fake_run):
                text, details = core.convert_with_mineru(
                    source,
                    output,
                    result_dir,
                    core.sha256_file(source),
                    "magic-pdf.exe",
                    "auto",
                    None,
                    None,
                )
            self.assertEqual(text, "# Paper")
            self.assertEqual(details["returncode"], 0)
            self.assertFalse((output / ".staging").exists())
            self.assertTrue((result_dir / "artifacts" / "mineru" / "source" / "auto" / "source.md").exists())


def subprocess_result(returncode: int, stdout: str, stderr: str):
    class Result:
        pass

    result = Result()
    result.returncode = returncode
    result.stdout = stdout
    result.stderr = stderr
    return result


if __name__ == "__main__":
    unittest.main()
