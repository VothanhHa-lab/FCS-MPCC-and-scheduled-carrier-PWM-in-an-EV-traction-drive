function C = main_compare(sets, seeds, resume)
%MAIN_COMPARE  Re-run the cases of ref_python.csv in Simulink and compare them.
%  C = main_compare                     all sets
%  C = main_compare({'S1','S4'})        selected sets: S1 S2 S3 S4 S5 fsw loss torque
%  C = main_compare({'S5'}, 0)          only noise seed 0
%  C = main_compare({'S5'}, 0:19, true) continue an interrupted batch: runs already saved in
%                                       results/runs/ are read back instead of simulated again
%  Writes results/simulink_runs_<sets>.csv (every run, suffix _sl = Simulink, _py = Python)
%  and the waveforms of seed 0 (.mat). Uses a parallel pool if the toolbox is available.
R = readtable('ref_python.csv','TextType','string');
if nargin < 1, sets = unique(R.set,'stable'); end
R = R(ismember(R.set, string(sets)),:);
if nargin < 3, resume = false; end
if nargin > 1, R = R(ismember(R.seed, seeds),:); end
if ~isfolder('results/runs'), mkdir('results/runs'); end
met = {'RMSE_iq','MAE_iq','T_mean','T_pp','T_rms','THD','overshoot','t_settle','speed_dev','fsw','Pcu','Pcond','Psw','P_fe','P_fe_harm'};
n = height(R);  S = nan(n,numel(met));  W = 0;
try      % MATLAB Online has no local pool: the loop then runs serially
    p = gcp('nocreate');  if isempty(p), p = parpool('Processes'); end
    W = p.NumWorkers;  f = parfevalOnAll(p, @worker_setup, 0);  wait(f);
catch
    W = 0;
end
parfor (i = 1:n, W)
    S(i,:) = one_run(R(i,:), met, i, n, resume);
end
C = R(:,{'id','set','scn','label','ctrl','lam_d','lam_q','lam_sw','Ts_us','seed','variant','rpm','torque','T'});
for j = 1:numel(met)
    C.([met{j} '_sl']) = S(:,j);  C.([met{j} '_py']) = R.(met{j});
end
writetable(C, sprintf('results/simulink_runs_%s.csv', strjoin(string(sets),'_')));
end

function s = one_run(x, met, i, n, resume)
file = sprintf('results/runs/id_%s.mat', string(x.id));
if resume && isfile(file)
    q = load(file,'s');  s = q.s;  fprintf('%3d/%d %-6s %s: read from %s\n', i, n, x.set, x.label, file);  return
end
switch x.variant
    case "Rs+50%",  mm = struct('Rs',1.5);
    case "L+20%",   mm = struct('Ld',1.2,'Lq',1.2);
    case "L-20%",   mm = struct('Ld',0.8,'Lq',0.8);
    case "psi-10%", mm = struct('psi',0.9);
    case "J+30%",   mm = struct('J',1.3);
    case "Vdc-15%", mm = struct('Vdc',0.85);
    otherwise,      mm = struct();
end
[m, r] = run_case(char(x.scn), x.ctrl, 'Ts',x.Ts_us/1e6, 'seed',x.seed, 'mismatch',mm, ...
    'lam',[x.lam_d x.lam_q x.lam_sw], 'rpm',x.rpm, 'torque',x.torque, 'T',x.T);
m.P_fe = NaN;  m.P_fe_harm = NaN;
if any(x.scn == ["S4","steady"]), f = iron_loss_ev(r);  m.P_fe = f.P_fe;  m.P_fe_harm = f.P_harm; end
s = cellfun(@(k) m.(k), met);  save(file,'s');
if x.seed == 0 && any(x.set == ["S1","S2","S3","S4"])
    fine = single(r.fine(:,1:5));  ctl = single(r.log(:,1:9));  dt = r.P.h*r.P.logdiv;  Ts = r.P.Ts; %#ok<NASGU>
    save(sprintf('results/wave_%s_c%d_%g.mat', x.set, x.ctrl, x.lam_q),'fine','ctl','dt','Ts');
end
fprintf('%3d/%d %-6s %-22s Ts=%g seed=%d  T_mean %.4f (py %.4f)  T_rms %.4f (py %.4f)  fsw %.1f (py %.1f)\n', i, n, ...
    x.set, x.label, x.Ts_us, x.seed, m.T_mean, x.T_mean, m.T_rms, x.T_rms, m.fsw, x.fsw);
end

function worker_setup     % separate build folders, so that workers do not collide
d = tempname;  mkdir(d);
Simulink.fileGenControl('set','CacheFolder',d,'CodeGenFolder',d);
addpath(pwd, fullfile(pwd,'fcn'));  load_system('FCS_MPCC_EV');
end
