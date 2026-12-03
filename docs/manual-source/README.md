# Rebuilding the user manual

The PDF (`../FLMsgViewer-User-Manual.pdf`) is built from screenshots of the real
viewer, using made-up example messages so no real traffic appears in it. Everything
runs in a separate scratch folder, so your own settings, notes and messages are never
touched.

Needs the viewer's Python with PyQt5. Firefox is optional; it's only used to capture
the "View Form" browser page.

```bash
M=/tmp/flmsgviewer-manual            # any empty scratch folder
mkdir -p $M/app $M/shots
cp ../../flmsgviewer3_8_Share/*.py ../../flmsgviewer3_8_Share/*.png ../../flmsgviewer3_8_Share/*.svg $M/app/
python3 make_demo.py $M                                   # sample messages, notes, settings
cd $M/app
HOME=$M/home python3 /path/to/shoot.py $M Light tour      # most screenshots
HOME=$M/home python3 /path/to/shoot.py $M Dark theme
HOME=$M/home python3 /path/to/shoot.py $M CustomBlue theme
HOME=$M/home firefox --headless --no-remote --profile $M/ffprofile \
     --window-size=1000,560 --screenshot $M/shots/view_form.png "file://$M/app/temp_form.html"
python3 /path/to/build_manual.py $M/shots manual.pdf
```

On a machine without a display, put `QT_QPA_PLATFORM=offscreen` in front of the
Python commands. The text of the manual lives in `build_manual.py`.
