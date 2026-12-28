"""Derive the dq parameters of configs/default.json from the MotorXP white paper on the Tesla Model 3 rear motor
(https://motorxp.com/wp-content/uploads/mxp_analysis_TeslaModel3.pdf, June 2020).

Peak point, Fig. 10 (magnetostatic FEA, 4275 rpm): 953 A rms, 53.5 deg advance, i_d = -1083.39 A, i_q = 801.67 A,
magnet torque 223.027 N m, reluctance torque 206.738 N m, v_d = -133.674 V, v_q = -4.3513 V.
Tables 1, 2: Rs = 4.75 mOhm at 20 C, p = 3. Fig. 8: back-EMF 42 Vpk (line-to-line) per krpm at no load.
Constant-parameter dq model at that point: psi_f from the magnet torque, Lq - Ld from the reluctance torque,
Ld from the voltage magnitude. All three are values under load (saturated) and not measurements.
"""
import numpy as np
from scipy.optimize import brentq

p, Rs = 3, 0.00475
i_d, i_q = -1083.39, 801.67
T_magnet, T_reluctance = 223.027, 206.738
v_d, v_q = -133.674, -4.3513
we = 2 * np.pi * 213.75

psi_f = T_magnet / (1.5 * p * i_q)
dL = T_reluctance / (1.5 * p * -i_d * i_q)                 # Lq - Ld
volt = lambda Ld: (Rs * i_d - we * (Ld + dL) * i_q, Rs * i_q + we * (Ld * i_d + psi_f))
Ld = brentq(lambda x: np.hypot(*volt(x)) - np.hypot(v_d, v_q), 40e-6, 100e-6)
Lq = Ld + dL
psi_noload = 42.0 / np.sqrt(3) / (1000 * 2 * np.pi / 60 * p)
print(f"psi_f = {1e3 * psi_f:.3f} mWb (no load: {1e3 * psi_noload:.3f} mWb)")
print(f"Ld = {1e6 * Ld:.3f} uH, Lq = {1e6 * Lq:.3f} uH")
print(f"torque = {1.5 * p * (psi_f * i_q + (Ld - Lq) * i_d * i_q):.2f} N m, "
      f"v_dq = {volt(Ld)[0]:.1f}, {volt(Ld)[1]:.1f} V (MotorXP {v_d:.1f}, {v_q:.1f} V)")
psi_d, psi_q = (v_q - Rs * i_q) / we, (Rs * i_d - v_d) / we
print(f"check, direct from v_d, v_q: Ld = {1e6 * (psi_d - psi_f) / i_d:.1f} uH, Lq = {1e6 * psi_q / i_q:.1f} uH, "
      f"torque = {1.5 * p * (psi_d * i_q - psi_q * i_d):.1f} N m")
r1, r2, L = 0.1499 / 2, 0.035, 0.134
m = 7650 * np.pi * (r1 ** 2 - r2 ** 2) * L
print(f"rotor inertia (solid estimate) = {0.5 * m * (r1 ** 2 + r2 ** 2):.4f} kg m^2")
