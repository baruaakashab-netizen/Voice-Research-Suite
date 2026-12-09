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

## Run it in your browser

[Start a GitHub Codespace](https://codespaces.new/baruaakashab-netizen/Voice-Research-Suite). Allow installation to finish and open **Voice Research Suite** on port **8000** in the Ports panel. Keep the port private. GitHub account quotas apply. To launch manually in the Codespace terminal, run `python -m uvicorn app:app --host 0.0.0.0 --port 8000` if the automatic server has not started.

1. Open **Voice enrollment**, click **Load synthetic demo**, confirm, then **Train**.
2. Open **VoiceCoach** and click **Analyze synthetic test clip**. Play the two-second WAV and compare the predicted label with the known synthetic A input.
3. In **VoiceEffort**, enter a practice duration and effort ratings, then export your diary.
4. In **PupilSense**, leave the file empty and click **Process data**. Change the maximum gap from 0.35 to 0 seconds to see which samples had been interpolated.

**Reproduce the manuscript** with `python paper/benchmark.py`. The script writes a machine-readable results file alongside the [benchmark script](paper/benchmark.py). To rebuild the browser-only sample gallery, run `python showcase/build.py` and open `showcase/index.html`. The gallery uses saved model outputs and does not send data to a server. Run the Python app to train new models or process your own files. Never commit identifiable recordings or participant diaries.
