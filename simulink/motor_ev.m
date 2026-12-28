function M = motor_ev
%MOTOR_EV  Motor constants of Table 1 (SI units), used by params_ev and scenario_ev.
%  Values under peak load, derived from MotorXP Fig. 10: 430 N m at 953 A rms.
M.Rs   = 4.75e-3;        % ohm   phase resistance, 20 C       MXP
M.p    = 3;              % -     pole pairs                   MXP
M.psi  = 0.06182289;     % Wb    PM flux linkage              DER (magnet torque 223.027 N m)
M.Ld   = 6.62293e-05;    % H     d inductance                 DER
M.Lq   = 0.0001191258;   % H     q inductance                 DER (reluctance torque 206.738 N m)
M.Imax = 1347.7;         % A     peak phase current (953 A rms) MXP
M.Tpeak = 430;           % N m   torque limit                 MXP
M.Ppeak = 211e3;         % W     power limit                  EVS
end
