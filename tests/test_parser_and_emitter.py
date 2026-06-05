import unittest

from psd2csd.csd_emitter import emit_csd
from psd2csd.csd_template import CsdTemplate
from psd2csd.psd_parser import build_scene_from_layers


class FakeLayer:
    def __init__(
        self,
        name,
        bbox,
        *,
        visible=True,
        text="",
        children=None,
        renderable=True,
    ):
        self.name = name
        self.bbox = bbox
        self.visible = visible
        self.text = text
        self._children = list(children or [])
        self._renderable = renderable

    def __iter__(self):
        return iter(self._children)

    def topil(self):
        if not self._renderable:
            return None
        return object()


class ParserAndEmitterTests(unittest.TestCase):
    def test_build_scene_filters_unmatched_layers_and_keeps_hidden_named_layers(self) -> None:
        exported = []

        def exporter(layer, asset_name):
            exported.append(asset_name)
            return f"res/ui/{asset_name}.png"

        layers = [
            FakeLayer("background", (0, 0, 100, 100)),
            FakeLayer("_@image_logo", (10, 20, 110, 70)),
            FakeLayer("_@text_title", (20, 80, 220, 120), text="Hello"),
            FakeLayer("_@button_hidden", (0, 0, 50, 50), visible=False),
        ]
        result = build_scene_from_layers(
            layers=layers,
            canvas_size=(400, 300),
            root_name="Login",
            exporter=exporter,
        )

        self.assertEqual([node.name for node in result.root.children], ["logo", "title", "hidden"])
        self.assertEqual(exported, ["image_logo", "button_hidden"])
        self.assertEqual(result.root.children[1].text, "Hello")
        self.assertEqual(result.root.children[1].text_line_count, 1)
        self.assertEqual(result.root.children[1].font_size, 24)
        self.assertEqual(result.root.children[1].text_color.r, 0)

    def test_build_scene_ignores_hidden_unnamed_groups(self) -> None:
        exported = []

        def exporter(layer, asset_name):
            exported.append(asset_name)
            return f"res/ui/{asset_name}.png"

        layers = [
            FakeLayer(
                "wrapper",
                (0, 0, 300, 300),
                visible=False,
                children=[FakeLayer("_@image_logo", (10, 20, 110, 70))],
                renderable=False,
            )
        ]
        result = build_scene_from_layers(
            layers=layers,
            canvas_size=(400, 300),
            root_name="Login",
            exporter=exporter,
        )

        self.assertEqual(result.root.children, [])
        self.assertEqual(exported, [])

    def test_build_scene_discovers_named_layers_inside_ignored_group(self) -> None:
        exported = []

        def exporter(layer, asset_name):
            exported.append(asset_name)
            return f"res/ui/{asset_name}.png"

        layers = [
            FakeLayer(
                "wrapper",
                (0, 0, 300, 300),
                children=[
                    FakeLayer("_@image_logo", (10, 20, 110, 70)),
                    FakeLayer(
                        "nested",
                        (0, 0, 300, 300),
                        children=[FakeLayer("_@text_title", (20, 80, 220, 120), text="Hello")],
                        renderable=False,
                    ),
                ],
                renderable=False,
            )
        ]
        result = build_scene_from_layers(
            layers=layers,
            canvas_size=(400, 300),
            root_name="Login",
            exporter=exporter,
        )

        self.assertEqual([node.name for node in result.root.children], ["logo", "title"])
        self.assertEqual(exported, ["image_logo"])
        self.assertEqual(result.root.children[1].text, "Hello")
        self.assertEqual(result.root.children[1].text_line_count, 1)
        self.assertEqual(result.root.children[1].font_size, 24)
        self.assertEqual(result.root.children[1].text_color.r, 0)

    def test_emit_csd_includes_child_hierarchy_and_used_resources(self) -> None:
        def exporter(layer, asset_name):
            return f"res/ui/{asset_name}.png"

        layers = [
            FakeLayer(
                "_@scrollview_list",
                (0, 0, 300, 400),
                children=[
                    FakeLayer("_@button_btnConfirm", (20, 30, 140, 90)),
                    FakeLayer("ignored", (0, 0, 50, 50)),
                ],
                renderable=False,
            )
        ]
        result = build_scene_from_layers(
            layers=layers,
            canvas_size=(640, 960),
            root_name="MainScene",
            exporter=exporter,
        )

        xml = emit_csd(
            root_node=result.root,
            template=CsdTemplate(),
            output_name="MainScene",
            used_resources=[record.asset_path for record in result.exports],
        )

        self.assertIn('ctype="ScrollViewObjectData"', xml)
        self.assertIn('Name="btnConfirm"', xml)
        self.assertIn('Path="res/ui/button_btnConfirm.png"', xml)
        self.assertIn("<UsedResources>", xml)

    def test_emit_csd_writes_fixed_font_resource_for_text_nodes(self) -> None:
        def exporter(layer, asset_name):
            return f"res/ui/{asset_name}.png"

        layer = FakeLayer("_@text_title", (20, 80, 220, 120), text="Title")
        layer.engine_dict = {
            "StyleRun": {
                "RunArray": [
                    {
                        "StyleSheet": {
                            "StyleSheetData": {
                                "FontSize": 18,
                                "FillColor": {"Type": 1, "Values": [1, 0.1, 0.2, 0.3]},
                            }
                        }
                    }
                ]
            }
        }
        layers = [layer]
        result = build_scene_from_layers(
            layers=layers,
            canvas_size=(400, 300),
            root_name="Login",
            exporter=exporter,
        )

        xml = emit_csd(
            root_node=result.root,
            template=CsdTemplate(),
            output_name="Login",
            used_resources=[record.asset_path for record in result.exports],
        )

        self.assertIn('LabelText="Title"', xml)
        self.assertNotIn('IsCustomSize="True"', xml)
        self.assertIn('FontSize="18"', xml)
        self.assertIn('<CColor A="255" R="26" G="51" B="76" />', xml)
        self.assertIn('FontResource Type="Normal" Path="ui/fonts/f0.ttf" Plist=""', xml)
        self.assertIn('FileInfo Type="Normal" Path="ui/fonts/f0.ttf" Plist=""', xml)

    def test_emit_csd_keeps_custom_size_for_multiline_text_nodes(self) -> None:
        result = build_scene_from_layers(
            layers=[FakeLayer("_@text_desc", (20, 80, 220, 140), text="Line1\rLine2")],
            canvas_size=(400, 300),
            root_name="Login",
            exporter=lambda layer, asset_name: f"res/ui/{asset_name}.png",
        )

        xml = emit_csd(
            root_node=result.root,
            template=CsdTemplate(),
            output_name="Login",
            used_resources=[record.asset_path for record in result.exports],
        )

        self.assertIn('IsCustomSize="True"', xml)

    def test_build_scene_counts_explicit_text_lines(self) -> None:
        def exporter(layer, asset_name):
            return f"res/ui/{asset_name}.png"

        layers = [
            FakeLayer("_@text_propDesc", (20, 80, 220, 140), text="Line1\rLine2"),
        ]
        result = build_scene_from_layers(
            layers=layers,
            canvas_size=(400, 300),
            root_name="Login",
            exporter=exporter,
        )

        self.assertEqual(result.root.children[0].text_line_count, 2)

    def test_extracts_text_font_size_and_color_from_engine_dict(self) -> None:
        layer = FakeLayer("_@text_title", (20, 80, 220, 140), text="Title")
        layer.engine_dict = {
            "StyleRun": {
                "RunArray": [
                    {
                        "StyleSheet": {
                            "StyleSheetData": {
                                "FontSize": 18,
                                "FillColor": {"Type": 1, "Values": [1, 0.5, 0.25, 0.0]},
                            }
                        }
                    }
                ]
            }
        }

        result = build_scene_from_layers(
            layers=[layer],
            canvas_size=(400, 300),
            root_name="Login",
            exporter=lambda layer, asset_name: f"res/ui/{asset_name}.png",
        )

        node = result.root.children[0]
        self.assertEqual(node.font_size, 18)
        self.assertEqual(node.text_color.a, 255)
        self.assertEqual(node.text_color.r, 128)
        self.assertEqual(node.text_color.g, 64)
        self.assertEqual(node.text_color.b, 0)


if __name__ == "__main__":
    unittest.main()
