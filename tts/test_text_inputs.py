import asyncio
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).with_name("1.pyw")
spec = importlib.util.spec_from_file_location("tts_test_module", MODULE_PATH)
tts = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = tts
spec.loader.exec_module(tts)


class TextInputTests(unittest.TestCase):
    def test_srt_multiline_and_bom(self):
        content = (
            "\ufeff1\r\n00:00:01,000 --> 00:00:02,000\r\n第一行\r\n第二行\r\n\r\n"
            "2\r\n00:00:02,000 --> 00:00:03,000\r\n下一段\r\n"
        )
        self.assertEqual(tts.parse_srt_segments(content), ["第一行\n第二行", "下一段"])

    def test_invalid_srt_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "第 2 个字幕段"):
            tts.parse_srt_segments(
                "1\n00:00:01,000 --> 00:00:02,000\n有效\n\n2\n错误时间轴\n文本"
            )

    def test_external_files_and_manual_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subtitle = root / "input.srt"
            subtitle.write_text(
                "1\n00:00:01,000 --> 00:00:02,000\n第一段\n两行\n\n"
                "2\n00:00:02,000 --> 00:00:03,000\n第二段\n",
                encoding="utf-8",
            )
            text = root / "text.txt"
            text.write_text("文件文本", encoding="utf-8")
            worker = tts.TTSWorker(
                "test", output_root=str(root / "output"),
                selected_txt_files=[str(subtitle), str(text)],
                manual_text="手动文本", default_output=True,
            )
            calls = []

            async def synthesize(content, voice, output):
                calls.append((content, Path(output)))

            worker.tts_async = synthesize
            asyncio.run(worker.main_task())
            self.assertEqual([content for content, _ in calls],
                             ["第一段\n两行", "第二段", "文件文本", "手动文本"])
            self.assertEqual([path.parent.name for _, path in calls[:2]], ["lines", "lines"])

    def test_manual_input_does_not_scan_default_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            worker = tts.TTSWorker(
                "test", output_root=directory, selected_txt_files=[],
                manual_text="手动文本",
            )
            calls = []

            async def synthesize(content, voice, output):
                calls.append(content)

            worker.tts_async = synthesize
            asyncio.run(worker.main_task())
            self.assertEqual(calls, ["手动文本"])


if __name__ == "__main__":
    unittest.main()
