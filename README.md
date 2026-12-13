# Make a Wish

Run the birthday surprise:

```powershell
cd C:\Male_a_wish
python -m pip install -r requirements.txt
python make_a_wish.py
```

Enter the four-digit PIN using the keypad or keyboard, then press OK or Enter.
Change `LOCK_PIN` near the top of `make_a_wish.py` to your chosen digits
(keep the quotation marks). This is a surprise gate, not security: anyone with
the script can read the PIN.

Drag the arrow back and release to shoot the heart, or press Enter; the hit
opens the cake gift box. Hold Space to blow out the candles. After the birthday
greeting in English and Tamil, click one of three gift boxes to choose a
surprise. Click Continue to see the remaining surprises in order: Anu's
portrait, the couple image, then the pencil artwork. R restarts at the lock,
F11 toggles fullscreen, and Esc exits.

The scenes use a romantic pink palette, floating hearts, and affectionate messages.

## Browser version

The separate `web_surprise` folder contains a browser-compatible copy. To run
it locally on Windows:

```powershell
cd C:\Male_a_wish
python -m pip install pygbag
python build_web.py
python -m http.server 8000 --bind 127.0.0.1 --directory C:\Male_a_wish\web_surprise\build\web
```

Open `http://localhost:8000` and wait for it to load. An internet connection
is needed to download the browser runtime. Hold the on-screen
button to blow out the candles; the keyboard controls also work. Browser audio
may require a click or tap first. Press Ctrl+C in the terminal to stop the
preview.

The generated site is in `web_surprise\build\web`. To share it, publish the
contents of that folder on a static web host. The site includes the images,
music, and PIN, so they are not private from visitors. The browser copy has
its own `LOCK_PIN` in `web_surprise\main.py`; changes to the desktop script do
not automatically update it. Run `python build_web.py` after changes to rebuild
with the mobile-friendly display.
The bundled Noto Sans Tamil font is distributed under the license in
`web_surprise\NotoSansTamil-OFL.txt`.

An MP3 in this folder plays after the candles go out. See
[ADD_CUSTOM_MUSIC.md](ADD_CUSTOM_MUSIC.md) for details.

Keep `anu_portrait.png` (your finished, worded image), the pencil artwork, and
the couple image beside `make_a_wish.py`. The portrait is displayed without
additional text or decorations.