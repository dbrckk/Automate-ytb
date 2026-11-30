# The Biomechanics of a Biceps Curl

Original educational motion graphics; English kinetic typography; 30 seconds, 900 frames, 1080 × 1920, stereo 48 kHz. All illustrations and score are generated procedurally. Illustrative anatomy, not a medical model. The fixed upper arm and slow/quasi-static forearm rotation isolate the gravitational torque of the dumbbell: 10 kg × 9.81 m/s² × 0.35 m × sin(angle), peaking at 34.335 N·m when the forearm is horizontal. Forearm mass, acceleration, internal muscle moment arms, and other muscles are excluded. This does not claim that biceps force, EMG, hypertrophy or subjective difficulty peak at the same angle.

References: https://pmc.ncbi.nlm.nih.gov/articles/PMC5567174/ and https://pubmed.ncbi.nlm.nih.gov/7775488/

Reproduction: Python 3.12, numpy, scipy, Pillow, opencv-python-headless, FFmpeg and Lato fonts. Run BIO_OUT=build/biceps-curl python production/biomechanics/biceps-curl/render.py. The release workflow checks all frames, streams and the public download.
