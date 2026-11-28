# How High Is Space?
32-second vertical motion-graphics science short. A continuous altitude journey from sea level past the 828 m Burj Khalifa, 8.849 km Everest, an illustrative 11 km airliner, a 35 km weather balloon, the 100 km Kármán line and the ISS at approximately 400 km. Final globe compares orbital/atmospheric distances with the 6,371 km mean Earth radius; spacecraft and other landmark drawings are enlarged for legibility. No claim that the atmosphere stops abruptly or that this is a physical rocket trajectory. The altitude ruler and marker positions are calibrated to the displayed camera scale.

## Production
- Original line illustrations and procedural lighting, cloud field, stars, globe surface and music/sound design. Coastlines derived from the bundled GSHHG low-resolution dataset via Basemap, licensed LGPL (https://www.soest.hawaii.edu/pwessel/gshhg/). This is a rendered map illustration, not satellite imagery.
- 960 animated frames, 30 fps; 720x1280 composition resampled to 1080x1920, H.264 / AAC stereo 48 kHz. No narration, in keeping with the music-led reference. Six landmark effects plus one final reveal share the integer video-frame/audio-sample clock (1600 samples/frame).
- Original 120 BPM composition, impact tones, spatialized layers, anticipation and energy curve, peak-safe loudness normalization.

## Rebuild
Python 3.12, numpy, opencv-python-headless, Pillow, ffmpeg and DejaVu Sans. Set `SPACE_OUTPUT=build/edge-space`, then run `python production/edge-space/render.py`. `--preview` creates the contact sheet. Final video, WAV and QA JSON are generated locally; the release workflow verifies the finished MP4 by full decoding and anonymous download.

Sources: NASA's atmosphere overview https://science.nasa.gov/earth/earth-atmosphere/earths-atmosphere-a-multi-layered-cake/ ; NOAA/NWS weather balloons https://www.weather.gov/upperair/factsheet ; NASA edge of space https://science.nasa.gov/image-article/apod-2021-july-24-the-edge-of-space/ . Altitudes other than the Kármán boundary and building/summit height are representative examples, not current live positions.