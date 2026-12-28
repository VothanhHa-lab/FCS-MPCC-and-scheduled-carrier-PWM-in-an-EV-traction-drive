function R = check_step
%CHECK_STEP  Plant-step convergence at S4 (seeds 0-2): h = 0.25 us (paper) and 0.125 us.
R = table();
for c = [0 2]
    for h = [0.25e-6 0.125e-6]
        q = zeros(3,4);
        for s = 0:2
            m = run_case('S4', c, 'lam',[0.2 2 0], 'h',h, 'seed',s);
            q(s+1,:) = [m.T_mean m.T_rms m.fsw m.Psw];
        end
        q = mean(q,1);
        R = [R; table(c, h*1e6, q(1), q(2), q(3), q(4), 'VariableNames',{'ctrl','h_us','T_mean','T_rms','fsw','Psw'})]; %#ok<AGROW>
    end
end
writetable(R,'results/step_convergence.csv');  disp(R)
end
