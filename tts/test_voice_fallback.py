import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from test_text_inputs import tts


class VoiceFallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = tts.QApplication.instance() or tts.QApplication([])

    def make_view(self, mode):
        return SimpleNamespace(
            voice_tree=tts.QTreeWidget(),
            voice_items={},
            log_view=tts.QTextEdit(),
            mode_combo=SimpleNamespace(currentData=lambda: mode),
            azure_tts_endpoint="https://eastasia.api.cognitive.microsoft.com/",
            azure_speech_region="",
            azure_speech_keys=["test-key"],
            get_selected_voices=lambda: [],
        )

    def test_azure_failure_offers_unverified_multilingual_voice(self):
        view = self.make_view("azure")
        edge = [{"ShortName": "zh-CN-XiaoxiaoNeural", "Locale": "zh-CN"}]
        with patch.object(tts, "_get_env_var", return_value=None), \
             patch.object(tts.urllib.request, "urlopen", side_effect=OSError("offline")), \
             patch.object(tts.edge_tts.VoicesManager, "create",
                          new=AsyncMock(return_value=SimpleNamespace(voices=edge))):
            tts.TTSApp.populate_voices(view)
        item = view.voice_items["zh-CN-XiaoxiaoMultilingualNeural"]
        self.assertIn("未验证", item.text(3))
        self.assertIn("Azure 语音列表获取失败", view.log_view.toPlainText())

    def test_edge_mode_does_not_offer_azure_only_voice(self):
        view = self.make_view("edge")
        edge = [{"ShortName": "zh-CN-XiaoxiaoNeural", "Locale": "zh-CN"}]
        with patch.object(tts.edge_tts.VoicesManager, "create",
                          new=AsyncMock(return_value=SimpleNamespace(voices=edge))):
            tts.TTSApp.populate_voices(view)
        self.assertNotIn("zh-CN-XiaoxiaoMultilingualNeural", view.voice_items)

    def test_both_lists_fail_still_offers_unverified_azure_voice(self):
        view = self.make_view("azure")
        with patch.object(tts, "_get_env_var", return_value=None), \
             patch.object(tts.urllib.request, "urlopen", side_effect=OSError("offline")), \
             patch.object(tts.edge_tts.VoicesManager, "create",
                          new=AsyncMock(side_effect=OSError("offline"))):
            tts.TTSApp.populate_voices(view)
        self.assertIn("未验证", view.voice_items["zh-CN-XiaoxiaoMultilingualNeural"].text(3))


if __name__ == "__main__":
    unittest.main()
