import pickle
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from sklearn.multioutput import MultiOutputRegressor
import time

with open(r"C:\Users\prodm\LoFi\data\processed_data\processed_data\wiloc.pkl", "rb") as f:
    data = pickle.load(f)

def build_dataset(use_phase):
    X_list = []
    y_list = []
    for person in data:
        mag = np.array(person["magnitude"])
        x = np.array(person["x"])
        y = np.array(person["y"])

        valid = (x != -1000) & (y != -1000)
        mag = mag[valid]
        x = x[valid]
        y = y[valid]

        if use_phase:
            phase = np.array(person["phase"])[valid]
            features = np.concatenate([mag, phase], axis=1)
        else:
            features = mag

        positions = np.stack([x, y], axis=1)
        X_list.append(features)
        y_list.append(positions)

    X = np.concatenate(X_list, axis=0)
    y = np.concatenate(y_list, axis=0)
    return X, y

SUBSAMPLE_SIZE = 8000  # SVR is too slow on the full 171k rows

for use_phase, label in [(True, "magnitude+phase"), (False, "magnitude-only")]:
    print(f"\n=== SVM: {label} ===")
    X, y = build_dataset(use_phase)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42
    )

    # Subsample the training set to keep SVR training time reasonable
    if len(X_train) > SUBSAMPLE_SIZE:
        idx = np.random.RandomState(42).choice(len(X_train), SUBSAMPLE_SIZE, replace=False)
        X_train_sub = X_train[idx]
        y_train_sub = y_train[idx]
    else:
        X_train_sub = X_train
        y_train_sub = y_train

    print(f"Training on {len(X_train_sub)} samples (subsampled from {len(X_train)})")

    svm = MultiOutputRegressor(SVR(kernel="rbf"))
    start = time.time()
    svm.fit(X_train_sub, y_train_sub)
    print(f"Training took {time.time() - start:.1f} seconds")

    start = time.time()
    preds = svm.predict(X_test)
    print(f"Prediction took {time.time() - start:.1f} seconds")

    errors = np.linalg.norm(preds - y_test, axis=1)
    print(f"Mean error: {errors.mean():.3f}")
    print(f"Median error: {np.median(errors):.3f}")