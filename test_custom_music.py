import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock, patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
import make_a_wish as app


def canvas_position(x, y):
    window_size = pygame.display.get_surface().get_size()
    scaled, offset = app.fit_viewport(window_size)
    scale = scaled[0] / app.WIDTH
    return (round(offset[0] + x * scale), round(offset[1] + y * scale))


def unlock_before(events):
    first = True

    def wrapped():
        nonlocal first
        current = events()
        if first:
            first = False
            keys = [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_0 + int(digit)) for digit in app.LOCK_PIN]
            return keys + [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)] + current
        return current

    return wrapped


class CustomMusicTests(unittest.TestCase):
    def test_lock_wrong_click_then_keyboard_retry_and_restart(self):
        frame = 0
        lock_frames = []
        intro_frames = []
        clock = Mock()
        clock.tick.return_value = 50

        def events():
            nonlocal frame
            frame += 1
            if frame == 1:
                buttons = dict(app.lock_buttons())
                return [
                    pygame.event.Event(
                        pygame.MOUSEBUTTONDOWN, button=1,
                        pos=canvas_position(*buttons[label].center),
                    )
                    for label in ("9", "9", "9", "9", "OK")
                ]
            if frame == 2:
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r)]
            if frame == 3:
                return [
                    pygame.event.Event(pygame.KEYDOWN, key=key)
                    for key in (pygame.K_KP0, pygame.K_1, pygame.K_2, pygame.K_9,
                                pygame.K_BACKSPACE, pygame.K_3, pygame.K_RETURN)
                ]
            if frame == 4:
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r)]
            if frame == 5:
                return [pygame.event.Event(pygame.QUIT)]
            return []

        def capture_lock(surface, fonts, pin, incorrect):
            lock_frames.append((frame, pin, incorrect))

        def capture_intro(*args):
            intro_frames.append(frame)

        with (
            patch.object(app, "LOCK_PIN", "0123"),
            patch.object(pygame.mixer, "music", Mock()),
            patch.object(pygame.time, "Clock", return_value=clock),
            patch.object(pygame.event, "get", side_effect=events),
            patch.object(app, "load_display_image", return_value=pygame.Surface((780, 900))),
            patch.object(app, "draw_number_lock", side_effect=capture_lock),
            patch.object(app, "draw_archery_intro", side_effect=capture_intro),
        ):
            self.assertEqual(app.main(), 0)
        self.assertIn((1, "", True), lock_frames)
        self.assertIn((2, "", False), lock_frames)
        self.assertIn(3, intro_frames)
        self.assertIn((4, "", False), lock_frames)

    def test_selects_named_track_before_other_mp3s(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "a song.MP3").touch()
            preferred = folder / "birthday_music.wav"
            preferred.touch()
            with patch.object(pygame.mixer, "music") as music:
                self.assertTrue(app.play_custom_music(folder))
                music.load.assert_called_once_with(str(preferred))
                music.play.assert_called_once_with()

    def test_tries_another_mp3_when_first_is_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "a.mp3").touch()
            good = folder / "b.mp3"
            good.touch()
            with patch.object(pygame.mixer, "music") as music:
                music.load.side_effect = [pygame.error("bad file"), None]
                self.assertTrue(app.play_custom_music(folder))
                self.assertEqual(music.load.call_args.args[0], str(good))
                music.play.assert_called_once_with()

    def test_no_music_falls_back(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(pygame.mixer, "music") as music:
                self.assertFalse(app.play_custom_music(directory))
                music.play.assert_not_called()

    def test_real_audio_file_plays(self):
        pygame.mixer.init()
        try:
            with tempfile.TemporaryDirectory() as directory:
                track = Path(directory) / "birthday_music.wav"
                with wave.open(str(track), "wb") as audio:
                    audio.setnchannels(1)
                    audio.setsampwidth(2)
                    audio.setframerate(22050)
                    audio.writeframes(b"\0\0" * 22050)
                self.assertTrue(app.play_custom_music(directory))
                self.assertTrue(pygame.mixer.music.get_busy())
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
        finally:
            pygame.mixer.quit()

    def test_artwork_fits_without_cropping_or_stretching(self):
        pygame.display.init()
        try:
            pygame.display.set_mode((1, 1))
            source = pygame.image.load(str(app.EYE_ART_PATH))
            artwork = app.load_eye_artwork()
            self.assertIsNotNone(artwork)
            self.assertLessEqual(artwork.get_width(), app.WIDTH)
            self.assertLessEqual(artwork.get_height(), app.HEIGHT)
            self.assertAlmostEqual(
                artwork.get_width() / artwork.get_height(),
                source.get_width() / source.get_height(),
                places=3,
            )
        finally:
            pygame.display.quit()

    def test_worded_portrait_is_fitted_without_cropping_or_overlays(self):
        pygame.display.init()
        try:
            pygame.display.set_mode((1, 1))
            source = pygame.image.load(str(app.PORTRAIT_PATH)).convert()
            display = app.load_portrait_display((app.WIDTH, app.HEIGHT))
            scale = min(app.WIDTH / source.get_width(), app.HEIGHT / source.get_height())
            expected_size = (round(source.get_width() * scale), round(source.get_height() * scale))
            self.assertEqual(display.get_size(), (app.WIDTH, app.HEIGHT))
            self.assertAlmostEqual(
                (expected_size[0] / expected_size[1]),
                source.get_width() / source.get_height(),
                places=2,
            )
            self.assertEqual(display.get_at((0, 0))[:3], (0, 0, 0))
            self.assertEqual(display.get_at((app.WIDTH // 2, app.HEIGHT // 2)),
                             pygame.transform.smoothscale(source, expected_size).get_at(
                                 (expected_size[0] // 2, expected_size[1] // 2)))
        finally:
            pygame.display.quit()

    def test_arrow_opens_the_cake_box(self):
        pygame.init()
        try:
            surface = pygame.Surface((app.WIDTH, app.HEIGHT))
            surface.fill((240, 240, 240))
            app.draw_cake_gift_box(surface, 0)
            self.assertNotEqual(surface.get_at((app.WIDTH // 2, 800))[:3], (240, 240, 240))
            surface.fill((240, 240, 240))
            app.draw_cake_gift_box(surface, 1)
            self.assertEqual(surface.get_at((app.WIDTH // 2, 800))[:3], (240, 240, 240))
        finally:
            pygame.quit()

    def test_scene_backgrounds_use_pink_tones(self):
        pygame.init()
        try:
            for background in (app.make_background(), app.make_firework_background()):
                red, green, blue = background.get_at((0, 0))[:3]
                self.assertGreater(red, green)
                self.assertGreater(blue, green)
        finally:
            pygame.quit()

    def test_archery_animation_draws_then_launches_the_arrow(self):
        pygame.init()
        try:
            fonts = {
                "title": pygame.font.SysFont("georgia", 69, bold=True),
                "subtitle": pygame.font.SysFont("georgia", 30, italic=True),
                "hint": pygame.font.SysFont("georgia", 18, italic=True),
            }
            surface = pygame.Surface((app.WIDTH, app.HEIGHT))
            with patch.object(app, "draw_arrow", wraps=app.draw_arrow) as draw_arrow:
                app.draw_archery_intro(surface, 0, False, 0, fonts)
                resting_tip = draw_arrow.call_args.args[1]
                app.draw_archery_intro(surface, 0.2, False, 0, fonts, pull=50)
                pulled_tip = draw_arrow.call_args.args[1]
                app.draw_archery_intro(surface, 0.7, True, 0.7, fonts, shot_pull=50)
                flight_tip = draw_arrow.call_args.args[1]
                flight_angle = draw_arrow.call_args.args[2]
            self.assertLess(pulled_tip[0], resting_tip[0])
            self.assertGreater(flight_tip[0], pulled_tip[0])
            self.assertNotEqual(flight_angle, 0)
        finally:
            pygame.quit()

    def test_birthday_greeting_reveals_as_typewriter_text(self):
        pygame.init()
        try:
            fonts = {
                "greeting": pygame.font.SysFont("consolas", 52, bold=True),
                "tamil": app.load_tamil_font(38),
                "subtitle": pygame.font.SysFont("georgia", 30),
            }
            surface = pygame.Surface((app.WIDTH, app.HEIGHT))
            messages = []
            with patch.object(
                app,
                "draw_rainbow_text",
                side_effect=lambda _surface, text, *_args, **_kwargs: messages.append(text),
            ):
                app.draw_birthday_greeting(surface, fonts, 0.5, 0.5)
                self.assertEqual(messages, ["H"])
                messages.clear()
                app.draw_birthday_greeting(surface, fonts, 3.5, 3.5)
                self.assertEqual(messages, ["HAPPY BIRTHDAY"])
                messages.clear()
                app.draw_birthday_greeting(surface, fonts, 4.5, 4.5)
            self.assertEqual(messages, ["HAPPY BIRTHDAY", "ANU!", "இனிய பிறந்தநாள்", "வாழ்த்துக்கள்"])
        finally:
            pygame.quit()

    def test_rainbow_greeting_has_distinct_colours(self):
        pygame.init()
        try:
            font = pygame.font.SysFont("consolas", 52, bold=True)
            surface = pygame.Surface((app.WIDTH, 100))
            app.draw_rainbow_text(surface, "HAPPY BIRTHDAY", font, (400, 50))
            pixels = pygame.surfarray.array3d(surface).astype(int)
            red, green, blue = pixels[:, :, 0], pixels[:, :, 1], pixels[:, :, 2]
            self.assertTrue(((red > green + 50) & (red > blue + 50)).any())
            self.assertTrue(((blue > red + 30) & (blue > green)).any())
        finally:
            pygame.quit()

    def test_intro_shot_automatically_reveals_opening_cake(self):
        frames = 0
        clock = Mock()
        clock.tick.return_value = 50

        def events():
            nonlocal frames
            frames += 1
            if frames == 1:
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)]
            if frames == 34:
                return [pygame.event.Event(pygame.QUIT)]
            return []

        with (
            patch.object(pygame.mixer, "music", Mock()),
            patch.object(pygame.time, "Clock", return_value=clock),
            patch.object(pygame.event, "get", side_effect=unlock_before(events)),
            patch.object(app, "make_birthday_card", side_effect=AssertionError("unused card generator")),
            patch.object(app, "load_display_image", return_value=pygame.Surface((780, 900))),
            patch.object(app, "load_eye_artwork", return_value=None),
            patch.object(app, "draw_archery_intro", wraps=app.draw_archery_intro) as archery,
            patch.object(app, "draw_cake"),
            patch.object(app, "draw_cake_gift_box", wraps=app.draw_cake_gift_box) as opening,
        ):
            self.assertEqual(app.main(), 0)
        self.assertTrue(any(call.args[2] for call in archery.call_args_list))
        self.assertTrue(opening.called)

    def test_dragging_and_releasing_the_arrow_launches_it(self):
        frames = 0
        clock = Mock()
        clock.tick.return_value = 50
        direction = app.archery_direction()
        pulled_position = (
            round(app.ARCHERY_GRIP[0] - direction[0] * 55),
            round(app.ARCHERY_GRIP[1] - direction[1] * 55),
        )

        def events():
            nonlocal frames
            frames += 1
            if frames == 1:
                return [pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    button=1,
                    pos=canvas_position(*app.ARCHERY_GRIP),
                )]
            if frames == 2:
                return [pygame.event.Event(
                    pygame.MOUSEMOTION,
                    pos=canvas_position(*pulled_position),
                    rel=(0, 0),
                    buttons=(1, 0, 0),
                )]
            if frames == 3:
                return [pygame.event.Event(
                    pygame.MOUSEBUTTONUP,
                    button=1,
                    pos=canvas_position(*pulled_position),
                )]
            if frames == 38:
                return [pygame.event.Event(pygame.QUIT)]
            return []

        with (
            patch.object(pygame.mixer, "music", Mock()),
            patch.object(pygame.time, "Clock", return_value=clock),
            patch.object(pygame.event, "get", side_effect=unlock_before(events)),
            patch.object(app, "load_display_image", return_value=pygame.Surface((780, 900))),
            patch.object(app, "load_eye_artwork", return_value=None),
            patch.object(app, "draw_archery_intro", wraps=app.draw_archery_intro) as archery,
            patch.object(app, "draw_cake"),
        ):
            self.assertEqual(app.main(), 0)
        shots = [call.args for call in archery.call_args_list if call.args[2]]
        self.assertTrue(shots)
        self.assertGreaterEqual(shots[0][6], 50)

    def test_candles_trigger_music_and_restart_stops_it(self):
        frames = 0
        greeting_frames = []
        gift_frames = []
        surprise_pages = []
        music = Mock()
        clock = Mock()
        clock.tick.return_value = 50

        def capture_text(surface, text, *args, **kwargs):
            if text == "SOMETHING SPECIAL FOR YOU":
                gift_frames.append(frames)

        def capture_greeting(surface, fonts, scene_time, elapsed):
            greeting_frames.append(frames)

        def events():
            nonlocal frames
            frames += 1
            if frames == 1:
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)]
            if frames == 2:
                play.assert_not_called()
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)]
            if frames == 220:
                return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                           pos=canvas_position(190, 610))]
            if frames in (221, 222):
                return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                           pos=canvas_position(400, 1109))]
            if frames == 223:
                return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                           pos=canvas_position(400, 1109))]
            if frames == 224:
                return [pygame.event.Event(pygame.QUIT)]
            return []

        def capture_surprise(surface, image, index, fonts):
            surprise_pages.append((index, image))

        image_assets = [pygame.Surface((780, 900)) for _ in range(3)]
        with (
            patch.object(pygame.mixer, "music", music),
            patch.object(pygame.time, "Clock", return_value=clock),
            patch.object(pygame.event, "get", side_effect=unlock_before(events)),
            patch.object(app, "play_custom_music", return_value=True) as play,
            patch.object(app, "speak_birthday_greeting", return_value=None) as speak,
            patch.object(app, "make_fireworks", wraps=app.make_fireworks) as fireworks,
            patch.object(app, "make_birthday_card", side_effect=AssertionError("generated text card should not be used")),
            patch.object(app, "load_display_image", side_effect=image_assets) as load_images,
            patch.object(app, "draw_surprise_page", side_effect=capture_surprise),
            patch.object(app, "draw_birthday_greeting", side_effect=capture_greeting),
            patch.object(app, "draw_cake"),
            patch.object(app, "draw_text", side_effect=capture_text),
        ):
            self.assertEqual(app.main(), 0)
        play.assert_called_once_with()
        speak.assert_called_once_with()
        self.assertEqual(load_images.call_count, 3)
        self.assertGreaterEqual(fireworks.call_count, 3)
        music.stop.assert_called_once_with()
        self.assertTrue(greeting_frames)
        self.assertTrue(gift_frames)
        self.assertLess(max(greeting_frames), min(gift_frames))
        self.assertEqual([index for index, _ in surprise_pages], [0, 1, 2])
        self.assertEqual([image for _, image in surprise_pages], image_assets)

    def test_other_gift_boxes_open_their_matching_images(self):
        for selected in (1, 2):
            with self.subTest(gift=selected + 1):
                frames = 0
                pages = []
                clock = Mock()
                clock.tick.return_value = 50
                images = [pygame.Surface((780, 900)) for _ in range(3)]

                def events():
                    nonlocal frames
                    frames += 1
                    if frames == 1:
                        return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)]
                    if frames == 2:
                        return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)]
                    if frames == 31:
                        return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)]
                    if frames == 32:
                        return [pygame.event.Event(
                            pygame.MOUSEBUTTONDOWN, button=1,
                            pos=canvas_position(*app.GIFT_CENTERS[selected]),
                        )]
                    if frames == 33:
                        return [pygame.event.Event(pygame.QUIT)]
                    return []

                with (
                    patch.object(pygame.mixer, "music", Mock()),
                    patch.object(pygame.time, "Clock", return_value=clock),
                    patch.object(pygame.event, "get", side_effect=unlock_before(events)),
                    patch.object(app, "play_custom_music", return_value=True),
                    patch.object(app, "speak_birthday_greeting", return_value=None),
                    patch.object(app, "load_display_image", side_effect=images),
                    patch.object(app, "draw_surprise_page",
                                 side_effect=lambda surface, image, index, fonts: pages.append((index, image))),
                    patch.object(app, "draw_cake"),
                ):
                    self.assertEqual(app.main(), 0)
                self.assertTrue(pages)
                self.assertTrue(all(page == (selected, images[selected]) for page in pages))

    def test_manual_advance_keeps_music_until_restart(self):
        frames = 0
        seen = []
        music = Mock()
        clock = Mock()
        clock.tick.return_value = 50

        def events():
            nonlocal frames
            frames += 1
            if frames == 1:
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)]
            if frames == 2:
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)]
            if frames == 31:
                music.stop.assert_not_called()
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)]
            if frames == 32:
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1)]
            if frames in (33, 34, 35):
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)]
            if frames == 36:
                return [pygame.event.Event(pygame.QUIT)]
            return []

        def capture_text(surface, text, *args, **kwargs):
            if text.startswith("HAPPY"):
                seen.append("HAPPY BIRTHDAY")
            elif text in ("SOMETHING SPECIAL FOR YOU", "A COUPLE MORE SURPRISES TO GO!",
                          "ONE MORE SURPRISE TO GO!", "YOUR FINAL SURPRISE!"):
                seen.append(text)

        image_assets = [pygame.Surface((780, 900)) for _ in range(3)]
        with (
            patch.object(pygame.mixer, "music", music),
            patch.object(pygame.time, "Clock", return_value=clock),
            patch.object(pygame.event, "get", side_effect=unlock_before(events)),
            patch.object(app, "play_custom_music", return_value=True),
            patch.object(app, "speak_birthday_greeting", return_value=None),
            patch.object(app, "make_birthday_card", return_value=pygame.Surface((800, 1200))),
            patch.object(app, "load_display_image", side_effect=image_assets),
            patch.object(app, "draw_cake"),
            patch.object(app, "draw_text", side_effect=capture_text),
        ):
            self.assertEqual(app.main(), 0)
        self.assertIn("SOMETHING SPECIAL FOR YOU", seen)
        self.assertLess(seen.index("SOMETHING SPECIAL FOR YOU"),
                        seen.index("A COUPLE MORE SURPRISES TO GO!"))
        self.assertLess(seen.index("A COUPLE MORE SURPRISES TO GO!"),
                        seen.index("ONE MORE SURPRISE TO GO!"))
        music.stop.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
