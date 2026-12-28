function P = params_ev(sc, varargin)
%PARAMS_EV  Drive, inverter and controller parameters (Table 1 of the paper, SI units).
%  P = params_ev(sc,'ctrl',c,'Ts',Ts,'lam',[ld lq lsw],'mismatch',m)
%  Tags: MXP public measurement/analysis, EVS public specification, DER derived, ASM assumption.
%  ctrl: 0 PI-SVPWM, 1 deadbeat-SVPWM, 2 FCS fixed weights, 3 FCS NN weights,
%        4 FCS NN lam_sw, 5 FCS LUT lam_sw, 6 PI-DPWM1, 7 PI-DPWM-I
%  mismatch: struct of factors (Rs,Ld,Lq,psi,J,Vdc) applied to the PLANT only.
o = struct('ctrl',0,'Ts',50e-6,'lam',[1 1 0],'h',0.25e-6,'mismatch',struct());
for i = 1:2:numel(varargin), o.(varargin{i}) = varargin{i+1}; end
f = struct('Rs',1,'Ld',1,'Lq',1,'psi',1,'J',1,'Vdc',1);
n = fieldnames(o.mismatch);
for i = 1:numel(n), f.(n{i}) = o.mismatch.(n{i}); end

% --- motor, nominal values used by the controllers
M = motor_ev;           % MotorXP, 430 N m at 953 A rms
P.mRs  = M.Rs;  P.p = M.p;  P.mpsi = M.psi;  P.mLd = M.Ld;  P.mLq = M.Lq;  P.Imax = M.Imax;
P.B    = 2e-3;         % N m s viscous friction              ASM
P.mJ   = sc.J;         % kg m2 rotor (+ reflected vehicle) inertia
P.Tpeak = M.Tpeak;  P.Ppeak = M.Ppeak;
% --- motor, true plant values
P.Rs = P.mRs*f.Rs;  P.Ld = P.mLd*f.Ld;  P.Lq = P.mLq*f.Lq;
P.psi = P.mpsi*f.psi;  P.J = P.mJ*f.J;
% --- inverter
P.Vdc = 360*f.Vdc;     % V     DC link                       EVS
P.td  = 0.5e-6;        % s     dead time                     ASM
P.Esw_ref = 0.03;      % J     energy per commutation        ASM
P.Vref = 360;  P.Iref = 1000;                              % ASM
P.V0  = 0;             % V     MOSFET, no knee voltage       ASM
P.ron = 1.5e-3;        % ohm   per leg                       ASM
% --- control
P.ctrl = o.ctrl;
P.Ts   = o.Ts;                     % s  control period (= carrier period for PWM)
P.nsub = round(o.Ts/o.h);           % plant sub-steps per Ts
P.h    = o.Ts/P.nsub;              % s  fixed step, forward Euler (ode1)
P.logdiv = round(2.5e-6/P.h);      % waveform log every 2.5 us
wc = 2*pi*min(800, 1/(12*o.Ts));   % PI current-loop bandwidth, Sec. 3.2
P.KpD = P.mLd*wc;  P.KiD = P.mRs*wc;
P.KpQ = P.mLq*wc;  P.KiQ = P.mRs*wc;
P.Kt  = 1.5*P.p*P.mpsi;            % N m/A
wb = 2*pi*5;                       % speed loop 5 Hz
P.Kpw = P.mJ*wb/P.Kt;  P.Kiw = P.Kpw*wb/4;
P.Tsw = 20*P.Ts;                   % s  speed-loop period
wo = 2*pi*10;                      % load-torque observer 10 Hz
P.l1 = 2*0.707*wo;  P.l2 = P.mJ*wo^2;
P.Ihard = 1.1*P.Imax;
P.sig_i = 2;                       % A     current noise, 1 sigma   ASM
P.sig_w = 0.5*2*pi/60;             % rad/s speed noise, 1 sigma     ASM
P.lam_d = o.lam(1);  P.lam_q = o.lam(2);  P.lam_sw = o.lam(3);
P.Iqcmd = iq_for_torque(P.Tpeak);
P.is_pwm = double(any(o.ctrl == [0 1 6 7]));
P.is_db  = double(o.ctrl == 1);
P.duty0  = 0.5*P.is_pwm*[1;1;1];   % command before the first decision
% --- scenario
P.use_mtpa = double(sc.use_mtpa);  P.speed_loop = double(sc.speed_loop);
P.mech_free = double(sc.mech_free);
P.w0 = sc.w0;  P.iq0 = sc.iq0;  P.T = sc.T;
id0 = sc.TAB(1,2);                 % initial observer state: full torque at the first reference
if P.use_mtpa, id0 = f_mtpa_fw(sc.iq0, 0, sc.w0, P); end
P.TL0 = 1.5*P.p*(P.mpsi*sc.iq0 + (P.mLd - P.mLq)*id0*sc.iq0) - P.B*sc.w0;
end
