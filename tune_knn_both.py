import pickle
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsRegressor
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

results = []

for use_phase, label in [(True, "magnitude+phase"), (False, "magnitude-only")]:
    print(f"\n=== {label} ===")
    X, y = build_dataset(use_phase)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42
    )

    for k in [3, 5, 10, 15, 20]:
        knn = KNeighborsRegressor(n_neighbors=k, weights="distance")
        knn.fit(X_train, y_train)

        start = time.time()
        preds = knn.predict(X_test)
        pred_time = time.time() - start

        errors = np.linalg.norm(preds - y_test, axis=1)
        mean_err = errors.mean()
        median_err = np.median(errors)
        print(f"k={k:2d} | mean error: {mean_err:.3f} | median: {median_err:.3f} | predict time: {pred_time:.1f}s")
        results.append((label, k, mean_err, median_err))

print("\n=== Summary (sorted by mean error) ===")
for label, k, mean_err, median_err in sorted(results, key=lambda r: r[2]):
    print(f"{label:18s} k={k:2d} | mean: {mean_err:.3f} | median: {median_err:.3f}")