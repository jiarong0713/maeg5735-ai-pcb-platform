"""Pure-NumPy Multilayer Perceptron (MLP) Surrogate Model for Hardware Risk & Reliability Prediction.
Aligns with Chapter 2 (Feedforward, ReLU, MSE Loss, Backpropagation, Adam) & Section 12.1 (NN Surrogate).
"""
from __future__ import annotations

import warnings
import numpy as np

warnings.filterwarnings("ignore", category=RuntimeWarning)


class HardwareMLPSurrogate:
    """3-layer Feedforward Neural Network: Input(8) -> Hidden1(32, ReLU) -> Hidden2(16, ReLU) -> Output(2, Sigmoid).

    Inputs (normalized):
        0: total_power_mw / 1000
        1: total_thermal_mw / 500
        2: power_density (thermal_mw / board_area_mm2)
        3: ambient_temp_c / 85
        4: min_temp_margin_c / 100
        5: avg_emi_conflict (mean(emit) * mean(sens))
        6: avg_perf_score / 100
        7: area_utilization (comp_area / board_area)

    Outputs (in [0, 1]):
        0: thermal_risk (0 = cool/safe, 1 = severe thermal risk)
        1: reliability_score (0 = poor, 1 = high reliability)
    """

    def __init__(self, input_dim: int = 8, h1: int = 32, h2: int = 16, output_dim: int = 2, seed: int = 5735):
        rng = np.random.default_rng(seed)
        # He initialization for ReLU hidden layers, Xavier for Sigmoid output
        self.W1 = rng.normal(0.0, np.sqrt(2.0 / input_dim), size=(input_dim, h1))
        self.b1 = np.zeros((1, h1))
        self.W2 = rng.normal(0.0, np.sqrt(2.0 / h1), size=(h1, h2))
        self.b2 = np.zeros((1, h2))
        self.W3 = rng.normal(0.0, np.sqrt(1.0 / h2), size=(h2, output_dim))
        self.b3 = np.zeros((1, output_dim))
        self.train_losses: list[float] = []
        self.val_losses: list[float] = []
        self.is_trained = False

    @staticmethod
    def _relu(z: np.ndarray) -> np.ndarray:
        return np.maximum(0.0, z)

    @staticmethod
    def _relu_deriv(z: np.ndarray) -> np.ndarray:
        return (z > 0.0).astype(np.float64)

    @staticmethod
    def _sigmoid(z: np.ndarray) -> np.ndarray:
        z_clip = np.clip(z, -30.0, 30.0)
        return 1.0 / (1.0 + np.exp(-z_clip))

    def _forward(self, X: np.ndarray):
        z1 = X @ self.W1 + self.b1
        a1 = self._relu(z1)
        z2 = a1 @ self.W2 + self.b2
        a2 = self._relu(z2)
        z3 = a2 @ self.W3 + self.b3
        y_hat = self._sigmoid(z3)
        return z1, a1, z2, a2, z3, y_hat

    def predict(self, X: np.ndarray) -> np.ndarray:
        X_arr = np.atleast_2d(np.asarray(X, dtype=np.float64))
        _, _, _, _, _, y_hat = self._forward(X_arr)
        return y_hat

    @staticmethod
    def generate_physics_dataset(n_samples: int = 1800, seed: int = 5735):
        """Generate physics-grounded synthetic training data modeling junction temperature & EMI reliability."""
        rng = np.random.default_rng(seed)
        power_norm = rng.uniform(0.02, 1.5, size=(n_samples, 1))
        thermal_norm = power_norm * rng.uniform(0.35, 0.75, size=(n_samples, 1))
        power_density = rng.uniform(0.005, 0.45, size=(n_samples, 1))
        ambient_norm = rng.uniform(-0.2, 1.0, size=(n_samples, 1))
        temp_margin = rng.uniform(-0.1, 1.0, size=(n_samples, 1))
        emi_conflict = rng.uniform(0.02, 0.85, size=(n_samples, 1))
        perf_norm = rng.uniform(0.60, 0.99, size=(n_samples, 1))
        area_util = rng.uniform(0.05, 0.95, size=(n_samples, 1))

        X = np.hstack([
            power_norm, thermal_norm, power_density, ambient_norm,
            temp_margin, emi_conflict, perf_norm, area_util,
        ])

        # Nonlinear physics proxy for thermal risk
        raw_thermal = (
            1.45 * thermal_norm
            + 2.30 * power_density
            + 0.95 * ambient_norm
            - 1.15 * temp_margin
            + 0.70 * (area_util ** 2)
            - 0.65
            + rng.normal(0.0, 0.05, size=(n_samples, 1))
        )
        y_thermal = 1.0 / (1.0 + np.exp(-2.2 * raw_thermal))

        # Nonlinear physics proxy for overall system reliability
        raw_rel = (
            2.10 * perf_norm
            + 0.85 * temp_margin
            - 1.35 * y_thermal
            - 1.05 * emi_conflict
            - 0.55 * np.maximum(0.0, area_util - 0.65)
            - 0.35
            + rng.normal(0.0, 0.04, size=(n_samples, 1))
        )
        y_rel = 1.0 / (1.0 + np.exp(-2.0 * raw_rel))

        Y = np.hstack([y_thermal, y_rel])
        return X, Y

    def train(self, epochs: int = 80, lr: float = 0.015, batch_size: int = 64, seed: int = 5735):
        """Train MLP via Mini-Batch Adam Backpropagation on MSE loss."""
        X, Y = self.generate_physics_dataset(n_samples=1800, seed=seed)
        split = int(0.8 * len(X))
        X_tr, Y_tr = X[:split], Y[:split]
        X_va, Y_va = X[split:], Y[split:]

        params = ["W1", "b1", "W2", "b2", "W3", "b3"]
        m = {p: np.zeros_like(getattr(self, p)) for p in params}
        v = {p: np.zeros_like(getattr(self, p)) for p in params}
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        step = 0
        rng = np.random.default_rng(seed)

        self.train_losses = []
        self.val_losses = []

        for _ in range(epochs):
            perm = rng.permutation(len(X_tr))
            X_sh, Y_sh = X_tr[perm], Y_tr[perm]
            for start in range(0, len(X_tr), batch_size):
                xb = X_sh[start:start + batch_size]
                yb = Y_sh[start:start + batch_size]
                n = len(xb)

                z1, a1, z2, a2, _, y_hat = self._forward(xb)

                # Backpropagation (MSE loss derivative * sigmoid derivative)
                d_yhat = (2.0 / n) * (y_hat - yb)
                d_z3 = d_yhat * y_hat * (1.0 - y_hat)
                gW3 = a2.T @ d_z3
                gb3 = np.sum(d_z3, axis=0, keepdims=True)

                d_a2 = d_z3 @ self.W3.T
                d_z2 = d_a2 * self._relu_deriv(z2)
                gW2 = a1.T @ d_z2
                gb2 = np.sum(d_z2, axis=0, keepdims=True)

                d_a1 = d_z2 @ self.W2.T
                d_z1 = d_a1 * self._relu_deriv(z1)
                gW1 = xb.T @ d_z1
                gb1 = np.sum(d_z1, axis=0, keepdims=True)

                grads = {"W1": gW1, "b1": gb1, "W2": gW2, "b2": gb2, "W3": gW3, "b3": gb3}
                step += 1
                for p in params:
                    g = grads[p]
                    m[p] = beta1 * m[p] + (1.0 - beta1) * g
                    v[p] = beta2 * v[p] + (1.0 - beta2) * (g ** 2)
                    m_hat = m[p] / (1.0 - beta1 ** step)
                    v_hat = v[p] / (1.0 - beta2 ** step)
                    setattr(self, p, getattr(self, p) - lr * m_hat / (np.sqrt(v_hat) + eps))

            tr_pred = self.predict(X_tr)
            va_pred = self.predict(X_va)
            self.train_losses.append(float(np.mean((tr_pred - Y_tr) ** 2)))
            self.val_losses.append(float(np.mean((va_pred - Y_va) ** 2)))

        self.is_trained = True
        return self.train_losses, self.val_losses


def extract_bom_features(
    bom_rows: list[dict],
    board_area_mm2: float,
    ambient_temp_c: float,
) -> np.ndarray:
    """Convert a candidate BOM into the 8-dimensional feature vector for the MLP surrogate."""
    total_power = sum(r["power_mw"] for r in bom_rows)
    total_thermal = sum(r["thermal_mw"] for r in bom_rows)
    total_area = sum(r["area_mm2"] for r in bom_rows)
    min_margin = min(r["temp_max_c"] - ambient_temp_c for r in bom_rows)
    mean_emit = float(np.mean([r["emi_emit"] for r in bom_rows]))
    mean_sens = float(np.mean([r["emi_sens"] for r in bom_rows]))
    avg_perf = float(np.mean([r["perf_score"] for r in bom_rows]))

    return np.array([[
        min(1.5, total_power / 1000.0),
        min(1.5, total_thermal / 500.0),
        min(0.6, total_thermal / max(board_area_mm2, 100.0)),
        ambient_temp_c / 85.0,
        np.clip(min_margin / 100.0, -0.2, 1.0),
        mean_emit * mean_sens,
        avg_perf / 100.0,
        min(1.2, total_area / max(board_area_mm2, 100.0)),
    ]], dtype=np.float64)
