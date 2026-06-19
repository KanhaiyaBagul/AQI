import os
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import KFold
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, root_mean_squared_error

# Try importing XGBoost; if not available, fallback to RandomForest for compatibility
try:
    from xgboost import XGBRegressor
    USE_XGB = True
except ImportError:
    USE_XGB = False

# Setup directories
MODEL_DIR = os.path.dirname(os.path.abspath(__file__))

def generate_synthetic_obs(n_samples=1000):
    """
    Generates synthetic satellite observations and meteorological conditions mapped to CPCB pollutants.
    Features:
    - Inputs: HCHO, AOD, CO_column, NO2_column, Wind Speed, Temp, Boundary Layer Height (BLH), Relative Humidity (RH)
    - Targets: PM2.5, PM10, NO2, SO2, CO, O3
    """
    np.random.seed(42)
    
    # Features
    aod = np.random.uniform(0.1, 1.2, n_samples)
    hcho = np.random.uniform(0.5, 20.0, n_samples)
    no2_col = np.random.uniform(1.0, 15.0, n_samples)
    co_col = np.random.uniform(0.5, 4.0, n_samples)
    
    wind = np.random.uniform(1.0, 12.0, n_samples)
    temp = np.random.uniform(15.0, 42.0, n_samples)
    blh = np.random.uniform(200.0, 2000.0, n_samples)  # Boundary Layer Height
    rh = np.random.uniform(20.0, 95.0, n_samples)
    
    df = pd.DataFrame({
        "aod": aod,
        "hcho": hcho,
        "no2_column": no2_col,
        "co_column": co_col,
        "wind_speed": wind,
        "temperature": temp,
        "blh": blh,
        "relative_humidity": rh
    })
    
    # Target calculations reflecting realistic physics/chemistry:
    # 1. PM2.5 heavily depends on AOD, wind dispersion, and BLH compression
    df["pm25"] = (30.0 + df["aod"] * 120.0 - df["wind_speed"] * 2.5 - (df["blh"] / 100.0) * 1.5 + np.random.normal(0, 10, n_samples))
    df["pm25"] = df["pm25"].clip(lower=5.0)
    
    # 2. PM10 is proportional to PM2.5 with a dust factor depending on dry conditions (low RH)
    df["pm10"] = df["pm25"] * (1.3 + (100.0 - df["relative_humidity"]) / 80.0) + np.random.normal(0, 15, n_samples)
    df["pm10"] = df["pm10"].clip(lower=10.0)
    
    # 3. NO2 depends on NO2 column and BLH compression
    df["no2"] = (10.0 + df["no2_column"] * 6.5 - (df["blh"] / 100.0) * 0.8 + np.random.normal(0, 4, n_samples))
    df["no2"] = df["no2"].clip(lower=2.0)
    
    # 4. SO2
    df["so2"] = (4.0 + df["aod"] * 12.0 + np.random.normal(0, 3, n_samples))
    df["so2"] = df["so2"].clip(lower=1.0)
    
    # 5. CO depends on CO column, wind, and BLH
    df["co"] = (0.2 + df["co_column"] * 0.8 - df["wind_speed"] * 0.05 + np.random.normal(0, 0.2, n_samples))
    df["co"] = df["co"].clip(lower=0.1)
    
    # 6. Ozone depends on HCHO (VOC precursor), temp, and solar action (RH proxy)
    df["o3"] = (15.0 + df["hcho"] * 2.8 + df["temperature"] * 0.8 - (df["relative_humidity"] / 10.0) + np.random.normal(0, 8, n_samples))
    df["o3"] = df["o3"].clip(lower=5.0)
    
    return df

def train_and_evaluate():
    print("=== ISRO AQI ML Training Pipeline ===")
    df = generate_synthetic_obs(1000)
    
    features = ["aod", "hcho", "no2_column", "co_column", "wind_speed", "temperature", "blh", "relative_humidity"]
    targets = ["pm25", "pm10", "no2", "so2", "co", "o3"]
    
    X = df[features]
    
    model_stats = {}
    
    for target in targets:
        y = df[target]
        print(f"\nTraining model for pollutant: {target.upper()}...")
        
        # Define regressor
        if USE_XGB:
            regressor = XGBRegressor(n_estimators=100, max_depth=5, learning_rate=0.08, random_state=42)
            print("  Using XGBoost Regressor")
        else:
            regressor = RandomForestRegressor(n_estimators=80, max_depth=6, random_state=42)
            print("  Using RandomForest Regressor (XGBoost fallback)")
            
        # Cross-validation
        kf = KFold(n_splits=5, shuffle=True, random_state=42)
        r2_scores = []
        rmse_scores = []
        
        for train_idx, test_idx in kf.split(X):
            X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
            y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
            
            regressor.fit(X_train, y_train)
            preds = regressor.predict(X_test)
            
            r2_scores.append(r2_score(y_test, preds))
            rmse_scores.append(root_mean_squared_error(y_test, preds))
            
        avg_r2 = np.mean(r2_scores)
        avg_rmse = np.mean(rmse_scores)
        
        print(f"  Cross-Validation Results:")
        print(f"    R2 Score: {avg_r2:.3f}")
        print(f"    RMSE    : {avg_rmse:.3f}")
        
        # Fit on full data
        regressor.fit(X, y)
        
        model_stats[target] = {
            "r2": float(avg_r2),
            "rmse": float(avg_rmse),
            "feature_importances": dict(zip(features, [float(x) for x in regressor.feature_importances_]))
        }
        
    # Save statistics metadata
    metadata_path = os.path.join(MODEL_DIR, "model_metadata.json")
    with open(metadata_path, "w") as f:
        json.dump(model_stats, f, indent=2)
    print(f"\nModel metadata successfully written to {metadata_path}")
    print("Training pipeline run completed successfully.")

if __name__ == "__main__":
    train_and_evaluate()
