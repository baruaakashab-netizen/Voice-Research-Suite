# Research methodology
## Scientific inspiration
Feng C, van Leer E, Curtis ML, Anderson DV (2021), I-vector Based Within Speaker Voice Quality Identification on Connected Speech. https://arxiv.org/abs/2102.07307. The paper used 13 actors and five voice qualities; its results are not reproduced here.
Kret ME, Sjak-Shie EE (2019), Preprocessing pupil size data: Guidelines and code. https://doi.org/10.3758/s13428-018-1075-y.
The code here is original implementation, not copied from either paper. Core dependencies have their own licenses; no pretrained weights or external datasets are bundled.

## Architecture
```mermaid
flowchart TD
 A[Local audio] --> B[Signal processing]
 B --> C[Recording features]
 C --> D[Personalized classifier]
 D --> E[Prediction or uncertainty]
 F[Pupil CSV] --> G[Artifact mask]
 G --> H[Bounded interpolation]
 H --> I[Trial baseline and export]
```

## Evaluation
One vector per recording. Leave one session out; fit preprocessing exclusively on training folds. For future real data, timestamp actual sessions and verify recording identities, compare one/three/five-shot enrollment, assess noise and microphone changes, calibrate abstention on independent validation sessions. The pitch, HNR and CPP-like estimates are exploratory; compare against Praat before research use. Pupil thresholds are configurable starting values, not universal physiological norms; long gaps remain missing. Baseline uses first half-second of each trial by default; configure to the experiment. Inspect baseline contamination, missingness and luminance independently.

## Proposed study (not conducted)
With ethics approval and informed consent, recruit speech-language pathology trainees learning individualized voice targets. Randomize or counterbalance feedback/no-feedback practice. Collect practice duration, frequency, blinded target judgments, mental effort, vocal effort and retention without feedback. Separate technical reliability, usability and clinical efficacy. Preregister primary endpoints, sample-size assumptions, missingness handling and analysis. Do not infer causation from diary correlations.
