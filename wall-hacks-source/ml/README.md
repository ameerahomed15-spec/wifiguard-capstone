# Dataset track: KNN vs SVM on the LoFi dataset

Our team's model comparison scripts, copied from the team repo
[ameerahomed15-spec/wifiguard-capstone](https://github.com/ameerahomed15-spec/wifiguard-capstone).

## Scripts

| Script | What it does |
| --- | --- |
| `train_baseline.py` | First try: KNN regression (k = 5) on magnitude + phase |
| `train_magnitude_only.py` | KNN regression (k = 5) on magnitude only |
| `tune_knn_both.py` | KNN with k = 3, 5, 10, 15, 20 (distance-weighted), with and without phase; prints a summary sorted by error |
| `train_linearsvm.py` | Linear SVR (`LinearSVR`, max_iter = 5000) on the full training set |
| `train_svm.py` | Kernel SVM regression (`SVR`, RBF kernel), trained on an 8,000-sample subset because SVR is too slow on 171k rows |

All scripts use the same setup:

- Data: LoFi processed data, `wiloc.pkl` (positions of -1000 = packet loss, removed)
- Features: CSI magnitude for 52 subcarriers (phase added where noted), scaled with `StandardScaler`
- Split: 80/20 with `random_state=42` (171,104 training / 42,776 testing samples)
- Target: (x, y) position; error = distance between predicted and true position, in dataset units

## How to run

1. Download the LoFi dataset: https://github.com/RS2002/LoFi (unzip `data/processed_data.zip`)
   or https://huggingface.co/datasets/RS2002/LoFi
2. `pip install -r requirements.txt`
3. Each script opens `wiloc.pkl` from the path on the team member's Windows PC
   (`C:\Users\prodm\LoFi\...`). Change that `open(...)` line to where you saved `wiloc.pkl`.
4. Run a script, e.g. `python tune_knn_both.py`

## Results (20% test set, dataset units, not meters)

| Model | Mean error | Median error | Notes |
| --- | --- | --- | --- |
| **KNN, k = 20, magnitude only** | **120.09** | **114.4** | Best; predictions spread across the room |
| KNN + phase data (first try) | 129.6 | 119.5 | Phase was noisy; removing it helped |
| Linear SVR | 124.4 | 123.8 | Almost every prediction near the room's center |
| Kernel SVM (RBF) | 128.9 | 133.0 | Trained on an 8,000-sample subset |

A low error is not enough on its own: linear SVR keeps its average error low by guessing the middle of
the room. We judged models on error and on how well predictions spread across the room, and KNN won on
both, at about half a millisecond per prediction.

## Live model (our own hardware)

The live system uses KNN classification (k = 7) on five classes (empty room + 4 spots), trained on
fingerprints recorded during guided calibration: 75% correct over 3 rounds (random guessing = 20%).
That code is in `../mywifi/server.py` (our version) and the wifi-sensing-kit server.

Dataset credit: Z. Zhao et al., "LoFi: Vision-Aided Label Generator for Wi-Fi Localization and Tracking,"
IEEE Globecom Workshops, 2025.
