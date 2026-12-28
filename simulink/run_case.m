function [m, r] = run_case(scn, ctrl, varargin)
%RUN_CASE  Simulate one scenario with one controller in FCS_MPCC_EV.slx.
%  m = run_case('S4',0)                         PI-SVPWM, scenario S4
%  m = run_case('S4',2,'lam',[0.2 2 0],'seed',1)
%  m = run_case('steady',6,'rpm',3000,'torque',30,'Ts',200e-6,'T',0.04)
%  Options: Ts, h (plant step), seed, lam [ld lq lsw], mismatch, rule ('abs'|'rel'), rpm, torque, T, model
o = struct('Ts',50e-6,'seed',0,'lam',[1 1 0],'h',0.25e-6,'mismatch',struct(),'rule','abs', ...
           'rpm',1500,'torque',200,'T',0.06,'model','FCS_MPCC_EV');
for i = 1:2:numel(varargin), o.(varargin{i}) = varargin{i+1}; end
sc = scenario_ev(scn, o.Ts, o.seed, 'rpm',o.rpm,'torque',o.torque,'T',o.T);
P  = params_ev(sc, 'ctrl',ctrl,'Ts',o.Ts,'lam',o.lam,'h',o.h,'mismatch',o.mismatch);
if ~bdIsLoaded(o.model), load_system(o.model); end
in = Simulink.SimulationInput(o.model);
in = in.setVariable('P',P);
in = in.setVariable('TAB',sc.TAB);
in = in.setVariable('NN',nn_weights(o.rule));
s  = sim(in);
r.P = P;  r.sc = sc;  r.fine = rows(s.get('fine'));  r.log = rows(s.get('ctl'));
r.seed = o.seed;
m = metrics_ev(r);
end

function x = rows(x)     % one row per time sample
if ndims(x) == 3, x = permute(x,[3 1 2]); end
end
