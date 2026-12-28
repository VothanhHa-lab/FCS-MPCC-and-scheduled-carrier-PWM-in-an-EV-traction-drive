# Switching-level simulation code and data for FCS-MPCC and scheduled-carrier PWM in an EV traction drive (953 A parameter set)

Code, configuration and results of a simulation study that compares finite-control-set model predictive current control (FCS-MPCC) with scheduled-carrier PWM and discontinuous PWM over the WLTC.

All results are simulation results. No hardware-in-the-loop or experimental data are included.

## Contents

| Folder | Content |
|---|---|
| `python/` | Switching-level simulator, training, loss maps, WLTC evaluation, tables and figures. All main results come from this code. |
| `python/configs/default.json` | Every parameter with a source tag: MXP (public MotorXP analysis), EVS (public vehicle specification), DER (derived), ASM (assumed). |
| `python/configs/table1_1000A.json` | An alternative parameter set, used only in the parameter-sensitivity check. |
| `python/data/wltc_class3b.csv` | WLTC Class 3b speed trace (km/h, 1 Hz), taken from the Python package `wltp`. See the licence of that package. |
| `python/results/tables/` | Result tables (CSV). Files with `all` or `all_seeds` in the name hold single runs. |
| `python/results/training_*/` | Grid-search labels, trained network weights and training reports. |
| `python/results/run_manifest.json` | List of the 35,928 closed-loop runs and the library versions. |
| `simulink/` | Simulink model `FCS_MPCC_EV.slx`, MATLAB scripts and comparison with the Python results. |

## Python

```bash
cd python
pip install -r requirements.txt
python3 tests/test_sanity.py               # 43 automated checks, a few seconds
python3 scripts/reproduce.py               # main study, about 5 minutes on the machine used
python3 scripts/nn_vs_fixed_ratio.py       # network against fixed weight ratios
python3 scripts/additional_checks.py       # parameter, time-step and grid sensitivity
python3 scripts/uncorrected_maps.py        # comparison at equal torque command
python3 scripts/paper_tables.py  <folder>  # LaTeX tables of the article
python3 scripts/paper_figures.py <folder>  # figures of the article
```

`paper_tables.py` works directly on the stored CSV files. `paper_figures.py` also needs the waveforms in `results/raw/`, which are not included because of their size (about 200 MB). Running `reproduce.py` creates them. That script overwrites the files in `results/`.

## Simulink

The model was built and run in MATLAB Online R2026b and needs only MATLAB and Simulink. It uses a fixed step of 0.25 us with the forward Euler method (ode1), as the Python code does.

```matlab
% with simulink/ as the current folder
m = run_case('S4', 0)                              % PI-SVPWM at 1500 rpm, 200 N m
m = run_case('S4', 2, 'lam',[0.2 2 0], 'seed',1)   % FCS-MPCC, fixed weights
main_compare({'S1','S4'})                          % comparison with Python, written to results/
equal_torque_ev                                    % drive loss at equal delivered torque
check_step                                         % time-step check
plot_ev                                            % waveform figure from results/wave_*.mat
```

Controller codes: 0 PI-SVPWM, 1 deadbeat-SVPWM, 2 FCS-MPCC with fixed weights, 3 FCS-MPCC with network weights, 4 network-scheduled switching penalty, 5 table-scheduled switching penalty, 6 PI-DPWM1, 7 PI-DPWM-I.

`FCS_MPCC_EV.slx` can be rebuilt with `build_model.m`, and the code of the MATLAB Function blocks is in `fcn/`. The results of 281 runs are in `results/compare_all.csv`, where the suffix `_sl` marks Simulink and `_py` marks Python. `plot_ev` also needs the waveforms of the road-grade and speed steps, which are created by `main_compare({'S2','S3'}, 0)`.

The Simulink model solves the same equations with the same parameters, time step and noise sequences as the Python code. The agreement is therefore a cross-implementation check and not an independent validation. The Monte Carlo study, inductance scaling, loss maps, WLTC evaluation and network training were not repeated in Simulink.

## Scenario codes in the files

| Code | Scenario in the article |
|---|---|
| S1 | Current step |
| S2 | Road-grade step |
| S3 | Speed step |
| S4 | Steady state |
| S5 | Parameter mismatch |

In file names of `python/results/tables/`, the numbers of tables and the codes S6 to S9 are internal and do not match the table numbers of the article. `python/scripts/paper_tables.py` shows which file feeds which table of the article.

## Limitations

The machine is reconstructed from public data and is not a validated model of a production motor. The inductances and the magnet flux are constant load-point values. The inverter and iron-loss coefficients are assumptions. Rotor, magnet and thermal effects are not modelled.

## Use of generative AI

Claude (Anthropic) was used to write and debug the simulation code, to build the Simulink model and to write the comparison scripts. The authors take full responsibility for the content.
