function R = equal_torque_ev(rpm, torque)
%EQUAL_TORQUE_EV  Losses at equal COMMAND and at equal DELIVERED torque (Sec. 4.10).
%  Same procedure as equal_torque.py: the command is corrected with noise seed 0 until the mean torque
%  over [20 ms, T] equals the demand; that command is then used for seeds 0-2.
if nargin < 1, rpm = [1000 1000 3000 3000];  torque = [30 100 30 100]; end
if ~isfolder('results'), mkdir('results'); end
K = {'PI-DPWM-I, 5 kHz',7,200e-6,[1 1 0]; 'FCS-MPCC, lam_sw = 1000, Ts = 10 us',2,10e-6,[1 1 1000]};
R = table();
for i = 1:numel(rpm)
    T = max(0.04, 0.02 + 20/rpm(i));
    for c = 1:2
        cmd = torque(i);  best = inf;  bc = cmd;
        for it = 1:5
            m = one(cmd,0);  err = m.T_mean - torque(i);
            if abs(err) < best, best = abs(err);  bc = cmd; end
            if abs(err) < max(0.05, 0.003*torque(i)), break, end
            cmd = max(0.1, cmd - err);
        end
        for mode = ["command","delivered"]
            u = torque(i);  if mode == "delivered", u = bc; end
            for s = 0:2
                [m, f] = one(u,s);
                R = [R; table(string(K{c,1}), rpm(i), torque(i), mode, s, u, m.T_mean, m.T_rms, m.fsw, m.Pcu, m.Pcond, m.Psw, f.P_fe, ...
                    m.Pcu + m.Pcond + m.Psw + f.P_fe, 'VariableNames',{'method','rpm','T_request','mode','seed','T_command', ...
                    'T_mean','T_rms','fsw','Pcu','Pcond','Psw','P_fe','P_total'})]; %#ok<AGROW>
            end
        end
    end
end
writetable(R,'results/equal_torque_simulink.csv');  disp(R(:,[1:4 6:8 14]))
    function [m, f] = one(u, s)
        [m, r] = run_case('steady', K{c,2}, 'Ts',K{c,3}, 'lam',K{c,4}, 'rpm',rpm(i), 'torque',u, 'T',T, 'seed',s);
        f = iron_loss_ev(r);
    end
end
