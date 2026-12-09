# Voice Research Suite
Independent portfolio prototype by Akash Barua (AUST EEE), developed with AI coding assistance. Not affiliated with Georgia State University or Georgia Tech. Not a medical device.

## Run locally
Python 3.10–3.12 recommended.
```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
python demo.py
python -m unittest discover -s tests -v
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. Use synthetic demo or enroll WAV recordings. Train, then evaluate. Use unique session IDs; collect every label in several separate sessions. Localhost microphone permission is required. WAV upload works without a microphone.

## Modules
- VoiceAdapt: 16 kHz preprocessing, energy-based activity detection, log-mel MFCC summaries, pitch and HNR estimates, spectral centroid/rolloff/tilt, experimental cepstral peak feature; SVM, logistic regression, forest and nearest-centroid prototypes.
- VoiceCoach: timed microphone clips (1/2/4/8 seconds), uploaded WAV, waveform, raw classifier margin and uncertain state.
- VoiceEffort: optional practice diary, independent mental/vocal effort and other ratings, JSON export.
- PupilSense: CSV/TSV, validity flags, velocity and range masks, time margins, bounded linear interpolation, separate contiguous-segment smoothing, trial baseline subtraction/division, CSV export.
- Grouped evaluation: leave-one-session-out; balanced accuracy, precision/recall/F1, confusion matrix and classifier latency.

## Evidence
`outputs/` contains actual generated synthetic results and automated test log. Synthetic signals are deliberately separable and cannot establish human voice accuracy. Pupil synthetic data has known missing gaps. No clinical data is included.

## Privacy and boundaries
The server is single-user, in-memory, localhost only. Restart clears data; delete controls available. Never expose this server publicly with identifiable data. Raw audio and personal information must not be committed. Model scores are uncalibrated. WAV only; continuous overlapping feedback, saved profiles, PWA/offline, advanced embeddings, calibrated CPP, spectrogram UI, trial condition inference, reminders and physiological synchronization remain future work. See docs for design and evaluation.
