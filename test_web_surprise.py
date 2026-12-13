import asyncio
import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
import build_web


path = Path(__file__).with_name("web_surprise") / "main.py"
spec = importlib.util.spec_from_file_location("web_surprise_app", path)
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


class BrowserSurpriseTests(unittest.TestCase):
    def test_greeting_panel_has_no_outline(self):
        panel = app.make_greeting_panel()
        self.assertEqual(panel.get_at((panel.get_width() // 2, 0)),
                         panel.get_at(panel.get_rect().center))

    def test_completed_greeting_has_no_obscuring_effects(self):
        pygame.init()
        try:
            font = pygame.font.Font(None, 88)
            actual = pygame.Surface((app.WIDTH, 120))
            expected = actual.copy()
            app.draw_typewriter_message(actual, "HAPPY BIRTHDAY", 14, font, (400, 60), 5)
            app.draw_rainbow_text(expected, "HAPPY BIRTHDAY", font, (400, 60))
            self.assertEqual(pygame.image.tobytes(actual, "RGB"),
                             pygame.image.tobytes(expected, "RGB"))
        finally:
            pygame.quit()

    def test_romantic_hearts_animate_along_the_edges(self):
        pygame.init()
        try:
            first = pygame.Surface((app.WIDTH, app.HEIGHT), pygame.SRCALPHA)
            later = pygame.Surface((app.WIDTH, app.HEIGHT), pygame.SRCALPHA)
            app.draw_romantic_hearts(first, 0)
            app.draw_romantic_hearts(later, 2)
            self.assertGreater(first.get_bounding_rect().width, 0)
            self.assertNotEqual(pygame.image.tobytes(first, "RGBA"),
                                pygame.image.tobytes(later, "RGBA"))
            self.assertEqual(first.subsurface((150, 0, 500, app.HEIGHT)).get_bounding_rect().width, 0)
        finally:
            pygame.quit()

    def test_mobile_styles_are_added_to_pygbag_page(self):
        html = "<html><style>body { margin: 0; }\n    </style></html>"
        result = build_web.add_mobile_styles(html)
        self.assertIn("#canvas", result)
        self.assertIn("touch-action: none", result)
        self.assertLess(result.index("#canvas"), result.index("</style>"))
        with self.assertRaises(ValueError):
            build_web.add_mobile_styles("<html></html>")

    def test_bundled_font_and_audio_load(self):
        pygame.mixer.pre_init(frequency=22050, size=-16, channels=2)
        pygame.init()
        try:
            font = app.load_tamil_font(38)
            self.assertGreater(font.render("இனிய பிறந்தநாள் வாழ்த்துக்கள்", True, (255, 255, 255)).get_width(), 0)
            self.assertAlmostEqual(app.generate_celebration_sound().get_length(), 0.6, places=1)
            channel = app.speak_birthday_greeting()
            self.assertIsNotNone(channel)
            app.stop_birthday_greeting(channel)
            self.assertTrue(app.play_custom_music(path.parent))
            self.assertTrue(pygame.mixer.music.get_busy())
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()
        finally:
            pygame.quit()

    def test_on_screen_candle_button_starts_celebration(self):
        frame = 0
        clock = Mock()
        clock.tick.return_value = 50

        def events():
            nonlocal frame
            frame += 1
            if frame == 1:
                keys = [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_0 + int(digit))
                        for digit in app.LOCK_PIN]
                return keys + [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN) for _ in range(3)]
            if frame == 2:
                scaled, offset = app.fit_viewport(pygame.display.get_surface().get_size())
                scale = scaled[0] / app.WIDTH
                position = (round(offset[0] + app.BLOW_BUTTON_RECT.centerx * scale),
                            round(offset[1] + app.BLOW_BUTTON_RECT.centery * scale))
                return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position)]
            if frame == 31:
                return [pygame.event.Event(pygame.QUIT)]
            return []

        with (
            patch.object(pygame.mixer, "music", Mock()),
            patch.object(pygame.time, "Clock", return_value=clock),
            patch.object(pygame.event, "get", side_effect=events),
            patch.object(app, "load_display_image", return_value=pygame.Surface((780, 900))),
            patch.object(app, "play_custom_music", return_value=True) as music,
            patch.object(app, "speak_birthday_greeting", return_value=None),
            patch.object(app, "draw_cake"),
            patch.object(app, "draw_birthday_greeting") as greeting,
        ):
            self.assertEqual(asyncio.run(app.main()), 0)
        music.assert_called_once_with()
        self.assertTrue(greeting.called)


if __name__ == "__main__":
    unittest.main()
