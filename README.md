# Wall Hacks: Camera-Free Presence Detection with Wi-Fi (CST 498 Group 1)

North Carolina A&T State University · Fall 2026
Ameer Ahomed · Jordyn Horne · Timothy Hunter · Desmond Lee

Three ESP32-S3 boards and a home Wi-Fi router detect whether a person is in a room, and which
spot they are nearest, using Wi-Fi signals only: no camera. Live result: 75% correct across
5 classes (empty room + 4 spots); random guessing = 20%.

## What's in this repo

- **`wall-hacks-source.zip`**: full project source code (setup scripts, presence dashboard,
  our server and KNN classifier, website, simulator, ML scripts, final report). See the README inside.
- **Model comparison on the LoFi dataset** (80/20 train/test split):

| Script | Model | Mean error |
| --- | --- | --- |
| `tune_knn_both.py` | KNN, k = 3 to 20, with and without phase (best: k = 20, magnitude only) | **120.09** |
| `train_linearsvm.py` | Linear SVR | 124.4 |
| `train_svm.py` | RBF-kernel SVM (8,000-sample subset) | 128.9 |
| `train_baseline.py`, `train_magnitude_only.py` | First KNN tests (k = 5) | n/a |

## Credit

The `data`, `img`, `network_examples` and `data_process_example` folders come from the
**LoFi dataset** by Zhao et al., "LoFi: Vision-Aided Label Generator for Wi-Fi Localization
and Tracking," IEEE Globecom Workshops 2025 (https://github.com/RS2002/LoFi). We used their
data with are data to train and compare our models.
