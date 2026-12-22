from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

HERE = Path(__file__).resolve().parent
MODEL_PATH = HERE / "model.pkl"

# DEMO DATA ONLY. These rules are illustrative and must be calibrated
# for your crop, soil type, sensor, and local farming conditions.
rng = np.random.default_rng(42)
df = pd.DataFrame({
    "moisture": rng.uniform(0, 100, 2000),
    "temperature": rng.uniform(15, 45, 2000),
    "humidity": rng.uniform(20, 100, 2000)
})
df["irrigation"] = (
    (df["moisture"] < 30) |
    ((df["moisture"] < 42) & (df["temperature"] > 32) & (df["humidity"] < 50))
).astype(int)

features = ["moisture", "temperature", "humidity"]
X_train, X_test, y_train, y_test = train_test_split(
    df[features], df["irrigation"], test_size=0.2, random_state=42, stratify=df["irrigation"]
)

model = RandomForestClassifier(n_estimators=150, random_state=42, class_weight="balanced")
model.fit(X_train, y_train)

pred = model.predict(X_test)
print("Demo model accuracy:", round(accuracy_score(y_test, pred), 3))
print(classification_report(y_test, pred))
joblib.dump(model, MODEL_PATH)
print(f"Saved model to: {MODEL_PATH}")
print("IMPORTANT: Replace demo training labels with validated, crop-specific field data before real irrigation use.")
