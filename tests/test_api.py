import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from psd2csd.api import convert_psd_to_csd, resolve_output_paths
from psd2csd.csd_template import CsdTemplate
from psd2csd.model import ParseResult, Rect, SceneNode


class ApiTests(unittest.TestCase):
    def test_resolve_output_paths_uses_relative_resource_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_path = Path(tmp_dir) / "ui" / "main.csd"
            paths = resolve_output_paths(out_path=out_path, debug_json=None, res_dir="res/ui")

            self.assertEqual(paths.csd_path.name, "main.csd")
            self.assertEqual(paths.debug_json_path.name, "main.json")
            self.assertEqual(paths.resource_prefix, "res/ui")
            self.assertEqual(paths.resource_dir, out_path.parent.resolve() / "res" / "ui")

    def test_convert_psd_to_csd_writes_outputs_through_shared_api(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            input_psd = tmp_path / "sample.psd"
            output_csd = tmp_path / "out" / "scene.csd"
            input_psd.write_bytes(b"psd")

            parse_result = ParseResult(
                root=SceneNode(
                    node_type="root",
                    name="scene",
                    frame=Rect(x=0.0, y=0.0, width=100.0, height=100.0),
                    source_name="scene",
                ),
                exports=[],
                warnings=["demo warning"],
            )

            with (
                patch("psd2csd.api.parse_psd_file", return_value=parse_result) as parse_mock,
                patch("psd2csd.api.load_template", return_value=CsdTemplate()) as template_mock,
                patch("psd2csd.api.emit_csd", return_value="<GameFile />") as emit_mock,
            ):
                result = convert_psd_to_csd(input_path=input_psd, out_path=output_csd)

                self.assertEqual(parse_mock.call_count, 1)
                self.assertEqual(template_mock.call_count, 1)
                self.assertEqual(emit_mock.call_count, 1)
                self.assertEqual(result.output_paths.csd_path.read_text(encoding="utf-8"), "<GameFile />")
                self.assertIn(
                    '"warnings": [\n    "demo warning"\n  ]',
                    result.output_paths.debug_json_path.read_text(encoding="utf-8"),
                )
                self.assertEqual(result.parse_result.warnings, ["demo warning"])
if __name__ == "__main__":
    unittest.main()
