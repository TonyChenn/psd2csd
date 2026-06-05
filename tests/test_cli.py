import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from psd2csd.cli import main
from psd2csd.model import ExportRecord, OutputPaths, ParseResult, Rect, SceneNode


class CliTests(unittest.TestCase):
    def test_main_json_mode_prints_structured_success_payload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            input_psd = tmp_path / "sample.psd"
            output_csd = tmp_path / "scene.csd"
            input_psd.write_bytes(b"psd")

            fake_result = type(
                "FakeResult",
                (),
                {
                    "output_paths": OutputPaths(
                        csd_path=output_csd,
                        debug_json_path=tmp_path / "scene.json",
                        resource_dir=tmp_path / "res" / "ui",
                        resource_prefix="res/ui",
                    ),
                    "parse_result": ParseResult(
                        root=SceneNode(
                            node_type="root",
                            name="scene",
                            frame=Rect(x=0.0, y=0.0, width=100.0, height=100.0),
                            source_name="scene",
                        ),
                        exports=[
                            ExportRecord(
                                node_name="logo",
                                layer_name="_@image_logo",
                                asset_path="res/ui/image_logo.png",
                            )
                        ],
                        warnings=["demo warning"],
                    ),
                    "exported_resources": ["res/ui/image_logo.png"],
                },
            )()

            stdout = io.StringIO()
            stderr = io.StringIO()
            with (
                patch("psd2csd.cli.convert_psd_to_csd", return_value=fake_result),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                exit_code = main([str(input_psd), "--out", str(output_csd), "--json"])

            payload = json.loads(stdout.getvalue())
            self.assertEqual(exit_code, 0)
            self.assertTrue(payload["success"])
            self.assertEqual(payload["warning_count"], 1)
            self.assertEqual(payload["export_count"], 1)
            self.assertEqual(payload["exported_resources"], ["res/ui/image_logo.png"])
            self.assertEqual(stderr.getvalue(), "")

    def test_main_json_mode_returns_nonzero_and_prints_error(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            patch("psd2csd.cli.convert_psd_to_csd", side_effect=RuntimeError("boom")),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            exit_code = main(["input.psd", "--out", "output.csd", "--json"])

        payload = json.loads(stdout.getvalue())
        self.assertEqual(exit_code, 1)
        self.assertFalse(payload["success"])
        self.assertEqual(payload["error"], "boom")
        self.assertIn("boom", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
