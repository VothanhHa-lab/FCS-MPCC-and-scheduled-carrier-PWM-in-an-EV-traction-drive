function build_model(mdl)
%BUILD_MODEL  Create FCS_MPCC_EV.slx from basic Simulink blocks and MATLAB Function blocks.
%  The function sources are in the folder fcn; the .slx keeps its own copy.
if nargin < 1, mdl = 'FCS_MPCC_EV'; end
here = fileparts(mfilename('fullpath'));  fd = fullfile(here,'fcn');  addpath(fd);
if bdIsLoaded(mdl), close_system(mdl,0); end
if isfile(fullfile(here,[mdl '.slx'])), delete(fullfile(here,[mdl '.slx'])); end
new_system(mdl);  load_system(mdl);
set_param(mdl,'SolverType','Fixed-step','Solver','ode1','FixedStep','P.h','StopTime','P.T', ...
    'SolverMode','SingleTasking','SaveTime','off','SaveOutput','off','SignalLogging','off', ...
    'ReturnWorkspaceOutputs','on','InitFcn','init_default');

% ---------------------------------------------------------------- top level
S = {'Scenario',                     [30  60 170 200], {}, {'id_ext','iq_ext','w_ref','TL','noise'}
     'Speed loop and load observer', [350  60 510 200], {'w_ref','iq_ext','w_m','iq_m','id_m'}, {'iq_cmd','TL_hat'}
     'MTPA and field weakening',     [690  60 830 160], {'iq_cmd','id_ext','w_m'}, {'id_ref','iq_ref'}
     'Current controller',           [1010  60 1180 290], {'id_ref','iq_ref','id_m','iq_m','w_m','th','TL_hat','cmd_now','vab_now'}, {'cmd','vab','lam'}
     'One-sample delay',             [1270  80 1380 160], {'cmd','vab'}, {'cmd_now','vab_now'}
     'Carrier and gate signals',     [1560 80 1680 140], {'cmd_now'}, {'g'}
     'Two-level inverter',           [1860 80 2000 180], {'g','iabc','th'}, {'vdq','ncomm','Esw'}
     'IPMSM',                        [2180 80 2300 220], {'vdq','w'}, {'id','iq','th','Te','iabc'}
     'Vehicle mechanics',            [2480 80 2610 180], {'Te','TL','w_ref'}, {'w'}
     'Measurement',                  [350 340 510 480], {'id','iq','w','th','noise'}, {'id_m','iq_m','w_m','th_s'}
     'Losses and flux derivative',   [2180 340 2340 480], {'id','iq','iabc','vdq','Te','w'}, {'Q'}
     'Logging and scopes',           [2790 60 2930 560], {'id','iq','iabc','Te','w','Q','Esw','ncomm','id_ref','iq_ref','id_m','iq_m','w_m','TL_hat','lam','cmd_now','w_ref'}, {}};
for i = 1:size(S,1), subsys([mdl '/' S{i,1}], S{i,2}, S{i,3}, S{i,4}); end
S(end+1,:) = {'Run summary', [2180 560 2340 660], {'Te','Q','Esw'}, {'summary'}};
subsys([mdl '/Run summary'], S{end,2}, S{end,3}, S{end,4});
blue = '[0.86,0.92,0.98]';  yel = '[1.00,0.96,0.82]';  ora = '[0.99,0.89,0.80]';  grn = '[0.88,0.95,0.86]';  cya = '[0.84,0.95,0.95]';  gry = '[0.93,0.93,0.93]';
colors = {blue,yel,yel,ora,ora,grn,grn,cya,cya,blue,gry,gry,grn};
for i = 1:size(S,1), set_param([mdl '/' S{i,1}],'BackgroundColor',colors{i}); end
% tags: every signal is routed by name, so the diagram stays readable
src = containers.Map;
for i = 1:size(S,1), for j = 1:numel(S{i,4}), src(S{i,4}{j}) = [S{i,1} '/' num2str(j)]; end, end
direct = {'cmd','vab','g'};
tagged = {};
for i = 1:size(S,1)
    for j = 1:numel(S{i,3})
        s = S{i,3}{j};  if strcmp(s,'th') && strcmp(S{i,1},'Current controller'), s = 'th_s'; end
        if any(strcmp(direct,s)) && ~strcmp(S{i,1},'Logging and scopes') || any(strcmp(direct,[s '>' S{i,1}]))
            add_line(mdl, src(s), [S{i,1} '/' num2str(j)], 'autorouting','on');
        else
            q = portpos([mdl '/' S{i,1}],'Inport',j);
            add_block('simulink/Signal Routing/From',[mdl '/From ' s ' ' num2str(i)], ...
                'GotoTag',s,'Position',[q(1)-82 q(2)-7 q(1)-14 q(2)+7],'ShowName','off');
            add_line(mdl,['From ' s ' ' num2str(i) '/1'],[S{i,1} '/' num2str(j)]);
            tagged{end+1} = s; %#ok<AGROW>
        end
    end
end
for s = unique(tagged)
    a = strsplit(src(s{1}),'/');  q = portpos([mdl '/' a{1}],'Outport',str2double(a{2}));
    add_block('simulink/Signal Routing/Goto',[mdl '/Goto ' s{1}],'GotoTag',s{1}, ...
        'Position',[q(1)+14 q(2)-7 q(1)+82 q(2)+7],'ShowName','off');
    add_line(mdl, src(s{1}), ['Goto ' s{1} '/1'],'autorouting','on');
end
add_block('built-in/Note',[mdl '/Finite-control-set MPCC, PI-SVPWM, deadbeat and DPWM for the EV IPMSM drive. Run "main_compare" or press Run (default: S4).'], ...
    'Position',[30 10],'FontSize',14,'FontWeight','bold');

% ---------------------------------------------------------------- scenario
s = [mdl '/Scenario'];
add_block('simulink/Sources/Counter Free-Running',[s '/k'],'NumBits','32','tsamp','P.Ts');
mf(s,'Scenario table','f_profile',fd,{'TAB'});
wire(s,{'k/1','Scenario table/1'; 'Scenario table/1','id_ext/1'; 'Scenario table/2','iq_ext/1'; ...
        'Scenario table/3','w_ref/1'; 'Scenario table/4','TL/1'; 'Scenario table/5','noise/1'});

% ---------------------------------------------------------------- measurement
s = [mdl '/Measurement'];
add_block('simulink/Signal Routing/Demux',[s '/Demux'],'Outputs','3');
sg = {'id','iq','w'};  ga = {'P.sig_i','P.sig_i','P.sig_w'};
wire(s,{'noise/1','Demux/1'});
for i = 1:3
    zoh(s,['Sample ' sg{i}],'P.Ts');
    gain(s,['Noise ' sg{i}],ga{i});  sumb(s,['Sum ' sg{i}],'++');
    wire(s,{[sg{i} '/1'],['Sample ' sg{i} '/1']; ['Sample ' sg{i} '/1'],['Sum ' sg{i} '/1']; ...
            ['Demux/' num2str(i)],['Noise ' sg{i} '/1']; ['Noise ' sg{i} '/1'],['Sum ' sg{i} '/2']; ...
            ['Sum ' sg{i} '/1'],[sg{i} '_m/1']});
end
zoh(s,'Sample th','P.Ts');  wire(s,{'th/1','Sample th/1'; 'Sample th/1','th_s/1'});

% ---------------------------------------------------------------- speed PI + load-torque observer
s = [mdl '/Speed loop and load observer'];
sumb(s,'Speed error','+-');  zoh(s,'Sample Tsw','P.Tsw');
gain(s,'Kiw Tsw','P.Kiw*P.Tsw');  gain(s,'Kpw','P.Kpw');
sumb(s,'Integrator sum','++');  udel(s,'Integrator state','P.iq0','P.Tsw');  sumb(s,'PI sum','++');
add_block('simulink/Discontinuities/Saturation',[s '/Torque limit'],'UpperLimit','P.Iqcmd','LowerLimit','-P.Iqcmd');
add_block('simulink/Math Operations/Abs',[s '/Abs']);
add_block('simulink/Signal Routing/Switch',[s '/Anti-windup'],'Criteria','u2 > Threshold','Threshold','P.Iqcmd');
add_block('simulink/Sources/Constant',[s '/Speed loop on'],'Value','P.speed_loop');
add_block('simulink/Signal Routing/Switch',[s '/Mode'],'Criteria','u2 > Threshold','Threshold','0.5');
wire(s,{'w_ref/1','Speed error/1'; 'w_m/1','Speed error/2'; 'Speed error/1','Sample Tsw/1'; ...
    'Sample Tsw/1','Kiw Tsw/1'; 'Sample Tsw/1','Kpw/1'; 'Integrator state/1','Integrator sum/1'; ...
    'Kiw Tsw/1','Integrator sum/2'; 'Kpw/1','PI sum/1'; 'Integrator sum/1','PI sum/2'; ...
    'PI sum/1','Torque limit/1'; 'PI sum/1','Abs/1'; 'Integrator state/1','Anti-windup/1'; ...
    'Abs/1','Anti-windup/2'; 'Integrator sum/1','Anti-windup/3'; 'Anti-windup/1','Integrator state/1'; ...
    'Torque limit/1','Mode/1'; 'Speed loop on/1','Mode/2'; 'iq_ext/1','Mode/3'; 'Mode/1','iq_cmd/1'});
udel(s,'w_hat state','P.w0','P.Ts');  udel(s,'TL_hat state','P.TL0','P.Ts');
sumb(s,'Observer error','+-');  gain(s,'Kt','P.Kt');  gain(s,'B','P.B');  sumb(s,'Torque balance','++--');
prod2(s,'id iq');  gain(s,'Reluctance torque','1.5*P.p*(P.mLd - P.mLq)');
gain(s,'1 over J','1/P.mJ');  gain(s,'l1','P.l1');  sumb(s,'dw_hat','++');  gain(s,'Ts','P.Ts');
sumb(s,'w_hat next','++');  gain(s,'l2 Ts','P.l2*P.Ts');  sumb(s,'TL_hat next','+-');
wire(s,{'w_m/1','Observer error/1'; 'w_hat state/1','Observer error/2'; 'iq_m/1','Kt/1'; ...
    'Kt/1','Torque balance/1'; 'id_m/1','id iq/1'; 'iq_m/1','id iq/2'; ...
    'id iq/1','Reluctance torque/1'; 'Reluctance torque/1','Torque balance/2'; 'TL_hat state/1','Torque balance/3'; 'w_hat state/1','B/1'; ...
    'B/1','Torque balance/4'; 'Torque balance/1','1 over J/1'; '1 over J/1','dw_hat/1'; ...
    'Observer error/1','l1/1'; 'l1/1','dw_hat/2'; 'dw_hat/1','Ts/1'; 'w_hat state/1','w_hat next/1'; ...
    'Ts/1','w_hat next/2'; 'w_hat next/1','w_hat state/1'; 'Observer error/1','l2 Ts/1'; ...
    'TL_hat state/1','TL_hat next/1'; 'l2 Ts/1','TL_hat next/2'; 'TL_hat next/1','TL_hat state/1'; ...
    'TL_hat next/1','TL_hat/1'});

% ---------------------------------------------------------------- MTPA / field weakening
s = [mdl '/MTPA and field weakening'];
mf(s,'MTPA_FW','f_mtpa_fw',fd,{'P'});
wire(s,{'iq_cmd/1','MTPA_FW/1'; 'id_ext/1','MTPA_FW/2'; 'w_m/1','MTPA_FW/3'; ...
        'MTPA_FW/1','id_ref/1'; 'MTPA_FW/2','iq_ref/1'});

% ---------------------------------------------------------------- current controller
s = [mdl '/Current controller'];
mf(s,'Delay compensation','f_delay_comp',fd,{'P'});
mf(s,'PI current control','f_pi',fd,{'P'});
mf(s,'Deadbeat control','f_deadbeat',fd,{'P'});
mf(s,'SVPWM DPWM1 DPWM-I','f_modulator',fd,{'P'});
mf(s,'Weights (fixed NN LUT)','f_weights',fd,{'P','NN'});
mf(s,'FCS-MPCC','f_fcs',fd,{'P'});
add_block('simulink/Sources/Constant',[s '/Deadbeat selected'],'Value','P.is_db');
add_block('simulink/Sources/Constant',[s '/PWM selected'],'Value','P.is_pwm');
for b = {'PI or deadbeat','PWM or FCS command','PWM or FCS voltage'}
    add_block('simulink/Signal Routing/Switch',[s '/' b{1}],'Criteria','u2 > Threshold','Threshold','0.5');
end
wire(s,{'id_m/1','Delay compensation/1'; 'iq_m/1','Delay compensation/2'; 'w_m/1','Delay compensation/3'; ...
    'th/1','Delay compensation/4'; 'vab_now/1','Delay compensation/5'; ...
    'id_ref/1','PI current control/1'; 'iq_ref/1','PI current control/2'; 'id_m/1','PI current control/3'; ...
    'iq_m/1','PI current control/4'; 'w_m/1','PI current control/5'; ...
    'id_ref/1','Deadbeat control/1'; 'iq_ref/1','Deadbeat control/2'; 'Delay compensation/1','Deadbeat control/3'; ...
    'Delay compensation/2','Deadbeat control/4'; 'w_m/1','Deadbeat control/5'; ...
    'Deadbeat control/1','PI or deadbeat/1'; 'Deadbeat selected/1','PI or deadbeat/2'; 'PI current control/1','PI or deadbeat/3'; ...
    'PI or deadbeat/1','SVPWM DPWM1 DPWM-I/1'; 'id_ref/1','SVPWM DPWM1 DPWM-I/2'; 'iq_ref/1','SVPWM DPWM1 DPWM-I/3'; ...
    'w_m/1','SVPWM DPWM1 DPWM-I/4'; 'th/1','SVPWM DPWM1 DPWM-I/5'; ...
    'id_ref/1','Weights (fixed NN LUT)/1'; 'iq_ref/1','Weights (fixed NN LUT)/2'; 'id_m/1','Weights (fixed NN LUT)/3'; ...
    'iq_m/1','Weights (fixed NN LUT)/4'; 'w_m/1','Weights (fixed NN LUT)/5'; 'TL_hat/1','Weights (fixed NN LUT)/6'; ...
    'id_ref/1','FCS-MPCC/1'; 'iq_ref/1','FCS-MPCC/2'; 'Delay compensation/1','FCS-MPCC/3'; 'Delay compensation/2','FCS-MPCC/4'; ...
    'w_m/1','FCS-MPCC/5'; 'th/1','FCS-MPCC/6'; 'cmd_now/1','FCS-MPCC/7'; 'Weights (fixed NN LUT)/1','FCS-MPCC/8'; ...
    'SVPWM DPWM1 DPWM-I/1','PWM or FCS command/1'; 'PWM selected/1','PWM or FCS command/2'; 'FCS-MPCC/1','PWM or FCS command/3'; ...
    'SVPWM DPWM1 DPWM-I/2','PWM or FCS voltage/1'; 'PWM selected/1','PWM or FCS voltage/2'; 'FCS-MPCC/2','PWM or FCS voltage/3'; ...
    'PWM or FCS command/1','cmd/1'; 'PWM or FCS voltage/1','vab/1'; 'Weights (fixed NN LUT)/1','lam/1'});

% ---------------------------------------------------------------- one-period computation delay
s = [mdl '/One-sample delay'];
udel(s,'z^-1 command','P.duty0','P.Ts');  udel(s,'z^-1 voltage','[0;0]','P.Ts');
wire(s,{'cmd/1','z^-1 command/1'; 'z^-1 command/1','cmd_now/1'; 'vab/1','z^-1 voltage/1'; 'z^-1 voltage/1','vab_now/1'});

% ---------------------------------------------------------------- carrier comparison (FCS: command is 0/1)
s = [mdl '/Carrier and gate signals'];
add_block('simulink/Sources/Counter Limited',[s '/Sub-step j'],'uplimit','P.nsub-1','tsamp','P.h');
add_block('simulink/Signal Attributes/Data Type Conversion',[s '/double'],'OutDataTypeStr','double');
add_block('simulink/Math Operations/Bias',[s '/Mid-point'],'Bias','0.5');
gain(s,'2 over nsub','2/P.nsub');  add_block('simulink/Math Operations/Bias',[s '/minus 1'],'Bias','-1');
add_block('simulink/Math Operations/Abs',[s '/Carrier']);
add_block('simulink/Logic and Bit Operations/Relational Operator',[s '/carrier lt duty'],'Operator','<');
add_block('simulink/Signal Attributes/Data Type Conversion',[s '/gate'],'OutDataTypeStr','double');
wire(s,{'Sub-step j/1','double/1'; 'double/1','Mid-point/1'; 'Mid-point/1','2 over nsub/1'; '2 over nsub/1','minus 1/1'; ...
    'minus 1/1','Carrier/1'; 'Carrier/1','carrier lt duty/1'; 'cmd_now/1','carrier lt duty/2'; ...
    'carrier lt duty/1','gate/1'; 'gate/1','g/1'});

% ---------------------------------------------------------------- inverter
s = [mdl '/Two-level inverter'];
mf(s,'Legs with dead time','f_inverter',fd,{'P'},'P.h');
gain(s,'Clarke','P.Vdc*[2/3 -1/3 -1/3; 0 1/sqrt(3) -1/sqrt(3)]','Matrix(K*u)');
park(s,'Park','+');
wire(s,{'g/1','Legs with dead time/1'; 'iabc/1','Legs with dead time/2'; 'Legs with dead time/1','Clarke/1'; ...
    'Clarke/1','Park/1'; 'th/1','Park/2'; 'Park/1','vdq/1'; 'Legs with dead time/2','ncomm/1'; 'Legs with dead time/3','Esw/1'});

% ---------------------------------------------------------------- IPMSM, Eqs. (3)-(5)
s = [mdl '/IPMSM'];
add_block('simulink/Signal Routing/Demux',[s '/vd vq'],'Outputs','2');
gain(s,'pole pairs','P.p');
sumb(s,'d voltage','+-+');  gain(s,'1 over Ld','1/P.Ld');  integ(s,'id state','0');
sumb(s,'q voltage','+-- -');  gain(s,'1 over Lq','1/P.Lq');  integ(s,'iq state','P.iq0');
gain(s,'Rs d','P.Rs');  gain(s,'Rs q','P.Rs');  gain(s,'Lq iq','P.Lq');  gain(s,'Ld id','P.Ld');  gain(s,'psi_f','P.psi');
prod2(s,'we Lq iq');  prod2(s,'we Ld id');  integ(s,'theta_e','0');
gain(s,'Ld-Lq','P.Ld-P.Lq');  add_block('simulink/Math Operations/Bias',[s '/plus psi_f'],'Bias','P.psi');
prod2(s,'Torque product');  gain(s,'3p over 2','1.5*P.p');
add_block('simulink/Signal Routing/Mux',[s '/idq'],'Inputs','2');  park(s,'Inverse Park','-');
gain(s,'Inverse Clarke','[1 0; -1/2 sqrt(3)/2; -1/2 -sqrt(3)/2]','Matrix(K*u)');
wire(s,{'vdq/1','vd vq/1'; 'w/1','pole pairs/1'; 'vd vq/1','d voltage/1'; 'Rs d/1','d voltage/2'; 'we Lq iq/1','d voltage/3'; ...
    'd voltage/1','1 over Ld/1'; '1 over Ld/1','id state/1'; 'id state/1','Rs d/1'; ...
    'vd vq/2','q voltage/1'; 'Rs q/1','q voltage/2'; 'we Ld id/1','q voltage/3'; 'psi_f/1','q voltage/4'; ...
    'q voltage/1','1 over Lq/1'; '1 over Lq/1','iq state/1'; 'iq state/1','Rs q/1'; ...
    'iq state/1','Lq iq/1'; 'Lq iq/1','we Lq iq/1'; 'pole pairs/1','we Lq iq/2'; ...
    'id state/1','Ld id/1'; 'Ld id/1','we Ld id/1'; 'pole pairs/1','we Ld id/2'; 'pole pairs/1','psi_f/1'; ...
    'pole pairs/1','theta_e/1'; 'id state/1','Ld-Lq/1'; 'Ld-Lq/1','plus psi_f/1'; 'plus psi_f/1','Torque product/1'; ...
    'iq state/1','Torque product/2'; 'Torque product/1','3p over 2/1'; '3p over 2/1','Te/1'; ...
    'id state/1','idq/1'; 'iq state/1','idq/2'; 'idq/1','Inverse Park/1'; 'theta_e/1','Inverse Park/2'; ...
    'Inverse Park/1','Inverse Clarke/1'; 'Inverse Clarke/1','iabc/1'; 'id state/1','id/1'; 'iq state/1','iq/1'; 'theta_e/1','th/1'});

% ---------------------------------------------------------------- mechanics, Eq. (6)
s = [mdl '/Vehicle mechanics'];
sumb(s,'Torque sum','+--');  gain(s,'1 over J','1/P.J');  integ(s,'w state','P.w0');  gain(s,'B','P.B');
add_block('simulink/Sources/Constant',[s '/Free shaft'],'Value','P.mech_free');
add_block('simulink/Signal Routing/Switch',[s '/Vehicle or dynamometer'],'Criteria','u2 > Threshold','Threshold','0.5');
wire(s,{'Te/1','Torque sum/1'; 'TL/1','Torque sum/2'; 'B/1','Torque sum/3'; 'Torque sum/1','1 over J/1'; ...
    '1 over J/1','w state/1'; 'w state/1','B/1'; 'w state/1','Vehicle or dynamometer/1'; ...
    'Free shaft/1','Vehicle or dynamometer/2'; 'w_ref/1','Vehicle or dynamometer/3'; 'Vehicle or dynamometer/1','w/1'});

% ---------------------------------------------------------------- losses (Sec. 2.3) and |dpsi/dt| moments (Sec. 2.4)
s = [mdl '/Losses and flux derivative'];
add_block('simulink/Signal Routing/Mux',[s '/idq'],'Inputs','2');
sq(s,'idq^2');  gain(s,'Copper loss','1.5*P.Rs*[1 1]','Matrix(K*u)');
sq(s,'iabc^2');  add_block('simulink/Math Operations/Abs',[s '/abs iabc']);
gain(s,'r_on','P.ron*[1 1 1]','Matrix(K*u)');  gain(s,'V0','P.V0*[1 1 1]','Matrix(K*u)');  sumb(s,'Conduction loss','++');
prod2(s,'Mechanical power');  prod2(s,'v .* i');  gain(s,'Electrical power','1.5*[1 1]','Matrix(K*u)');
gain(s,'Rs','P.Rs');  sumb(s,'dpsi dt','+-');  sq(s,'dpsi^2');  gain(s,'|dpsi dt|^2','[1 1]','Matrix(K*u)');
add_block('simulink/Math Operations/Math Function',[s '/|dpsi dt|^1.5'],'Operator','pow');
add_block('simulink/Sources/Constant',[s '/0.75'],'Value','0.75');
add_block('simulink/Signal Routing/Mux',[s '/Rates'],'Inputs','6');  integ(s,'Integrals','zeros(6,1)');
wire(s,{'id/1','idq/1'; 'iq/1','idq/2'; 'idq/1','idq^2/1'; 'idq^2/1','Copper loss/1'; 'iabc/1','iabc^2/1'; 'iabc/1','abs iabc/1'; ...
    'iabc^2/1','r_on/1'; 'abs iabc/1','V0/1'; 'r_on/1','Conduction loss/1'; 'V0/1','Conduction loss/2'; ...
    'Te/1','Mechanical power/1'; 'w/1','Mechanical power/2'; 'vdq/1','v .* i/1'; 'idq/1','v .* i/2'; 'v .* i/1','Electrical power/1'; ...
    'vdq/1','dpsi dt/1'; 'idq/1','Rs/1'; 'Rs/1','dpsi dt/2'; 'dpsi dt/1','dpsi^2/1'; 'dpsi^2/1','|dpsi dt|^2/1'; ...
    '|dpsi dt|^2/1','|dpsi dt|^1.5/1'; '0.75/1','|dpsi dt|^1.5/2'; '|dpsi dt|^2/1','Rates/1'; '|dpsi dt|^1.5/1','Rates/2'; ...
    'Copper loss/1','Rates/3'; 'Conduction loss/1','Rates/4'; 'Mechanical power/1','Rates/5'; 'Electrical power/1','Rates/6'; ...
    'Rates/1','Integrals/1'; 'Integrals/1','Q/1'});

% ---------------------------------------------------------------- running averages: delivered torque next to the losses
s = [mdl '/Run summary'];
integ(s,'int Te','0');  add_block('simulink/Signal Routing/Selector',[s '/E_cu E_cond'],'InputPortWidth','6','Indices','[3 4]');
gain(s,'E_cu+E_cond','[1 1]','Matrix(K*u)');  sumb(s,'Copper and inverter energy','++');
add_block('simulink/Signal Routing/Mux',[s '/Energies'],'Inputs','4');
add_block('simulink/Sources/Clock',[s '/t']);  add_block('simulink/Math Operations/Bias',[s '/avoid 0'],'Bias','1e-12');
add_block('simulink/Math Operations/Product',[s '/Average'],'Inputs','*/');  zoh(s,'Every 1 ms','20*50e-6');
wire(s,{'Te/1','int Te/1'; 'int Te/1','Energies/1'; 'Q/1','E_cu E_cond/1'; 'E_cu E_cond/1','Energies/2'; ...
    'Esw/1','Energies/3'; 'E_cu E_cond/1','E_cu+E_cond/1'; 'E_cu+E_cond/1','Copper and inverter energy/1'; ...
    'Esw/1','Copper and inverter energy/2'; 'Copper and inverter energy/1','Energies/4'; 'Energies/1','Average/1'; ...
    't/1','avoid 0/1'; 'avoid 0/1','Average/2'; 'Average/1','Every 1 ms/1'; 'Every 1 ms/1','summary/1'});
add_block('simulink/Sinks/Display',[mdl '/Mean values'],'Position',[2430 555 2590 665]);
add_line(mdl,'Run summary/1','Mean values/1');
add_block('built-in/Note',[mdl '/Mean values since t = 0, top to bottom: delivered torque (N m), copper loss (W), conduction loss (W), switching loss (W), copper + inverter loss (W)'], ...
    'Position',[2180 690],'HorizontalAlignment','left');

% ---------------------------------------------------------------- logging
s = [mdl '/Logging and scopes'];
add_block('simulink/Signal Routing/Selector',[s '/ia'],'InputPortWidth','3','Indices','1');
add_block('simulink/Signal Routing/Selector',[s '/Q1-4'],'InputPortWidth','6','Indices','[1 2 3 4]');
add_block('simulink/Signal Routing/Selector',[s '/Q5-6'],'InputPortWidth','6','Indices','[5 6]');
udel(s,'Esw at step start','0','P.h');  udel(s,'ncomm at step start','[0;0;0]','P.h');
add_block('simulink/Signal Routing/Mux',[s '/Waveforms'],'Inputs','9');
add_block('simulink/Signal Routing/Mux',[s '/Controller view'],'Inputs','8');
towork(s,'fine','P.h*P.logdiv');  towork(s,'ctl','P.Ts');
wire(s,{'id/1','Waveforms/1'; 'iq/1','Waveforms/2'; 'iabc/1','ia/1'; 'ia/1','Waveforms/3'; 'Te/1','Waveforms/4'; 'w/1','Waveforms/5'; ...
    'Q/1','Q1-4/1'; 'Q1-4/1','Waveforms/6'; 'Esw/1','Esw at step start/1'; 'Esw at step start/1','Waveforms/7'; ...
    'Q/1','Q5-6/1'; 'Q5-6/1','Waveforms/8'; 'ncomm/1','ncomm at step start/1'; 'ncomm at step start/1','Waveforms/9'; 'Waveforms/1','fine/1'; ...
    'id_ref/1','Controller view/1'; 'iq_ref/1','Controller view/2'; 'id_m/1','Controller view/3'; 'iq_m/1','Controller view/4'; ...
    'w_m/1','Controller view/5'; 'TL_hat/1','Controller view/6'; 'lam/1','Controller view/7'; 'cmd_now/1','Controller view/8'; ...
    'Controller view/1','ctl/1'});
sc = {'Scope currents',{'iq','iq_ref','id','id_ref'}; 'Scope torque',{'Te'}; 'Scope speed (rad per s)',{'w','w_ref'}; 'Scope phase currents',{'iabc'}};
for i = 1:size(sc,1)
    add_block('simulink/Sinks/Scope',[s '/' sc{i,1}],'NumInputPorts',num2str(numel(sc{i,2})));
    zz = sc{i,2};
    for j = 1:numel(zz)   % decimated to the 2.5 us log grid
        b = ['ZOH ' zz{j} ' ' num2str(i)];  zoh(s,b,'P.h*P.logdiv');
        wire(s,{[zz{j} '/1'],[b '/1']; [b '/1'],[sc{i,1} '/' num2str(j)]});
    end
end

for i = 1:size(S,1), Simulink.BlockDiagram.arrangeSystem([mdl '/' S{i,1}]); end
save_system(mdl, fullfile(here,[mdl '.slx']));
fprintf('Saved %s.slx\n', mdl);
end

% ======================================================================= helpers
function subsys(p, pos, in, out)
add_block('built-in/Subsystem',p,'Position',pos);
for i = 1:numel(in),  add_block('simulink/Sources/In1',[p '/' in{i}],'Position',[30 40*i 60 40*i+14]); end
for i = 1:numel(out), add_block('simulink/Sinks/Out1',[p '/' out{i}],'Position',[900 40*i 930 40*i+14]); end
end
function q = portpos(b,kind,j)
h = get_param(b,'PortHandles');  q = get_param(h.(kind)(j),'Position');
end
function wire(s,c)
for i = 1:size(c,1), add_line(s,c{i,1},c{i,2},'autorouting','on'); end
end
function gain(s,n,k,mul)
if nargin < 4, mul = 'Element-wise(K.*u)'; end
add_block('simulink/Math Operations/Gain',[s '/' n],'Gain',k,'Multiplication',mul);
end
function sumb(s,n,sg)
add_block('simulink/Math Operations/Sum',[s '/' n],'Inputs',strrep(sg,' ',''),'IconShape','rectangular');
end
function prod2(s,n), add_block('simulink/Math Operations/Product',[s '/' n]); end
function sq(s,n), add_block('simulink/Math Operations/Math Function',[s '/' n],'Operator','square'); end
function zoh(s,n,ts), add_block('simulink/Discrete/Zero-Order Hold',[s '/' n],'SampleTime',ts); end
function udel(s,n,ic,ts), add_block('simulink/Discrete/Unit Delay',[s '/' n],'InitialCondition',ic,'SampleTime',ts); end
function integ(s,n,ic), add_block('simulink/Continuous/Integrator',[s '/' n],'InitialCondition',ic); end
function towork(s,v,ts)
add_block('simulink/Sinks/To Workspace',[s '/' v],'VariableName',v,'SaveFormat','Array','MaxDataPoints','inf','SampleTime',ts);
end
function park(s,n,sg)      % rotation by -theta ('+', Park) or +theta ('-', inverse Park)
if sg == '+', c = ['function y = rot(u,th)' newline '%#codegen' newline 'y = [u(1)*cos(th) + u(2)*sin(th); -u(1)*sin(th) + u(2)*cos(th)];' newline 'end'];
else, c = ['function y = rot(u,th)' newline '%#codegen' newline 'y = [u(1)*cos(th) - u(2)*sin(th); u(1)*sin(th) + u(2)*cos(th)];' newline 'end']; end
mfcode(s,n,c,{},'-1');
end
function mf(s,n,file,fd,par,ts)
if nargin < 6, ts = '-1'; end
mfcode(s,n,fileread(fullfile(fd,[file '.m'])),par,ts);
end
function mfcode(s,n,code,par,ts)
b = [s '/' n];
add_block('simulink/User-Defined Functions/MATLAB Function',b);
ch = find(sfroot,'-isa','Stateflow.EMChart','Path',b);
ch.Script = code;
for i = 1:numel(par)
    d = find(ch,'-isa','Stateflow.Data','Name',par{i});  d.Scope = 'Parameter';  d.Tunable = false;
end
sz = struct('vdq',2,'vab',2,'vab_now',2,'u',2,'y',2,'duty',3,'S',3,'S_now',3,'lam',3,'g',3,'iabc',3,'s',3,'ncomm',3);
for d = [find(ch,'-isa','Stateflow.Data','Scope','Input'); find(ch,'-isa','Stateflow.Data','Scope','Output')]'
    if strcmp(d.Name,'noise'),    d.Props.Array.Size = '[1 3]';
    elseif isfield(sz,d.Name),    d.Props.Array.Size = sprintf('[%d 1]',sz.(d.Name));
    else,                         d.Props.Array.Size = '1'; end
end
if ~strcmp(ts,'-1'), ch.ChartUpdate = 'DISCRETE'; ch.SampleTime = ts; end
h = get_param(b,'PortHandles');  k = max(numel(h.Inport),numel(h.Outport));
set_param(b,'Position',[0 0 150 24*k + 16]);      % room for the port labels
end
