% INIT_DEFAULT  Called by the model (InitFcn). Defines P, TAB and NN when the model is
% run directly with the Run button: S4 (1500 rpm, 200 N m), FCS-MPCC with (0.2, 2).
% To choose another case, edit the three lines below and clear P, or use run_case.
if ~exist('P','var')
    SCN = 'S4';  CTRL = 2;  LAM = [0.2 2 0];   % CTRL: 0 PI, 1 DB, 2-5 FCS, 6 DPWM1, 7 DPWM-I
    sc  = scenario_ev(SCN, 50e-6, 0);
    P   = params_ev(sc,'ctrl',CTRL,'lam',LAM);
    TAB = sc.TAB;
    NN  = nn_weights('abs');
end
