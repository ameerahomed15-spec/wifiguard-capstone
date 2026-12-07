import pickle
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsRegressor
import time

# Load the dataset
with open(r"C:\Users\prodm\LoFi\data\processed_data\processed_data\wiloc.pkl", "rb") as f:
    data = pickle.load(f)

# Build feature matrix and labels
X_list = []
y_list = []

for person in data:
    mag = np.array(person["magnitude"])
    phase = np.array(person["phase"])
    x = np.array(person["x"])
    y = np.array(person["y"])

    valid = (x != -1000) & (y != -1000)
    mag = mag[valid]
    phase = phase[valid]
    x = x[valid]
    y = y[valid]

    features = np.concatenate([mag, phase], axis=1)
    positions = np.stack([x, y], axis=1)

    X_list.append(features)
    y_list.append(positions)

X = np.concatenate(X_list, axis=0)
y = np.concatenate(y_list, axis=0)
print(f"X shape: {X.shape}, y shape: {y.shape}")

# Scale and split
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
X_train, X_test, y_train, y_test = train_test_split(
    X_scaled, y, test_size=0.2, random_state=42
)
print(f"Train: {X_train.shape}, Test: {X_test.shape}")

# Train KNN baseline
knn = KNeighborsRegressor(n_neighbors=5)
start = time.time()
knn.fit(X_train, y_train)
print(f"Training took {time.time() - start:.1f} seconds")

# Evaluate
print("Running predictions (this may take a bit)...")
start = time.time()
preds = knn.predict(X_test)
print(f"Prediction took {time.time() - start:.1f} seconds")

errors = np.linalg.norm(preds - y_test, axis=1)
print(f"Mean error: {errors.mean():.3f}")
print(f"Median error: {np.median(errors):.3f}")