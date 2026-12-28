function sc = scenario_ev(name, Ts, seed, varargin)
%SCENARIO_EV  Scenario table (Sec. 3.8), one row per control period.
%  name: 'S1' current step, 'S2' road-grade step, 'S3' speed step, 'S4' 1500 rpm/200 N m,
%        'S5' = S2 with a 0.3 s record, 'steady' (options rpm, torque, T).
if isempty(which('f_mtpa_fw')), addpath(fullfile(fileparts(mfilename('fullpath')),'fcn')); end
o = struct('rpm',1500,'torque',200,'T',0.06);
for i = 1:2:numel(varargin), o.(varargin{i}) = varargin{i+1}; end
RPM = 2*pi/60;
veh = struct('m',1611,'Cd',0.23,'G',9,'Rw',0.334,'A',2.22,'Cr',0.01,'rho',1.225,'g',9.81);
Jr = 0.0484;  Jv = veh.m*veh.Rw^2/veh.G^2;        % rotor, reflected vehicle inertia (kg m2)
M = motor_ev;  psi = M.psi;  dL = M.Lq - M.Ld;
bench = struct('speed_loop',0,'mech_free',0,'use_mtpa',0,'J',Jr);
car   = struct('speed_loop',1,'mech_free',1,'use_mtpa',1,'J',Jr+Jv);
switch name
    case 'S1'
        sc = bench;  sc.T = 0.06;  N = round(sc.T/Ts);  t = (0:N-1)'*Ts;  sc.t_event = 0.025;
        iq = 200*ones(N,1);  iq(t >= sc.t_event - Ts/1000) = 600;
        a = psi/(2*dL);  id = a - sqrt(a*a + iq.^2);
        w = 1000*RPM*ones(N,1);  TL = zeros(N,1);  sc.iq0 = 200;
    case {'S2','S5'}
        sc = car;  sc.T = 0.6;  if strcmp(name,'S5'), sc.T = 0.3; end
        N = round(sc.T/Ts);  t = (0:N-1)'*Ts;  sc.t_event = 0.05;
        w = 1000*RPM*ones(N,1);  gr = 0.10*(t >= sc.t_event - Ts/1000);
        TL = road_load(veh, w, gr);  iq = zeros(N,1);  id = iq;  sc.iq0 = iq_for_torque(TL(1));
    case 'S3'
        sc = car;  sc.T = 1.0;  N = round(sc.T/Ts);  t = (0:N-1)'*Ts;  sc.t_event = 0.05;
        w = 500*RPM*ones(N,1);  w(t >= sc.t_event - Ts/1000) = 1200*RPM;
        TL = road_load(veh, w, 0*w);  iq = zeros(N,1);  id = iq;  sc.iq0 = iq_for_torque(TL(1));
    case {'S4','steady'}
        if strcmp(name,'S4'), o.rpm = 1500; o.torque = 200; o.T = 0.06; end
        sc = bench;  sc.T = o.T;  N = round(sc.T/Ts);  sc.t_event = 0;
        [id0, iq0] = op_point(o.rpm, o.torque);
        iq = iq0*ones(N,1);  id = id0*ones(N,1);
        w = o.rpm*RPM*ones(N,1);  TL = zeros(N,1);  sc.iq0 = iq0;
    otherwise, error('Unknown scenario %s', name);
end
sc.name = name;  sc.w0 = w(1);
n = np_randn(seed, 3*N);
sc.TAB = [iq id w TL reshape(n,3,N)'];
end

function TL = road_load(v, w, grade)      % N m at the motor shaft, Sec. 2.2
s = w*v.Rw/v.G;  th = atan(grade);
TL = (v.m*v.g*v.Cr*cos(th) + 0.5*v.rho*v.Cd*v.A*s.^2 + v.m*v.g*sin(th))*v.Rw/v.G;
end

function [id, iq] = op_point(rpm, T)      % MTPA/FW reference giving torque T
M = motor_ev;
Q = struct('use_mtpa',1,'mLd',M.Ld,'mLq',M.Lq,'mpsi',M.psi,'Imax',M.Imax,'p',M.p,'Vdc',360);
wm = rpm*2*pi/60;  lo = 0;  hi = 2*Q.Imax;
tq = @(d,q) 1.5*Q.p*(Q.mpsi*q + (Q.mLd - Q.mLq)*d*q);
[d, q] = f_mtpa_fw(hi, 0, wm, Q);
if T > min([tq(d,q), M.Tpeak, M.Ppeak/wm]) + 1e-9, error('Outside the torque-speed envelope'); end
for i = 1:60
    m = 0.5*(lo + hi);  [d, q] = f_mtpa_fw(m, 0, wm, Q);
    if tq(d,q) < T, lo = m; else, hi = m; end
end
[id, iq] = f_mtpa_fw(hi, 0, wm, Q);
end

function z = np_randn(seed, n)
% Same Gaussian sequence as numpy.random.seed(seed); numpy.random.randn():
% MT19937 with init_genrand(seed) and the polar method, so that Simulink and
% Python see identical measurement noise.
mt = zeros(625,1,'uint32');  mt(1) = uint32(seed);  M = uint64(4294967295);
for i = 1:623
    x = uint64(bitxor(mt(i), bitshift(mt(i),-30)));
    lo16 = bitand(x, uint64(65535));  hi16 = bitshift(x, -16);        % 1812433253*x mod 2^32
    y = lo16*uint64(1812433253) + bitshift(bitand(hi16*uint64(1812433253), uint64(65535)), 16);
    mt(i+1) = uint32(bitand(y + uint64(i), M));
end
mt(625) = 624;
s = RandStream('mt19937ar');  s.State = mt;
u = 2*rand(s, 2, ceil(n*0.75) + 200) - 1;
r2 = sum(u.^2, 1);  ok = r2 < 1 & r2 > 0;
u = u(:,ok);  r2 = r2(ok);
f = sqrt(-2*log(r2)./r2);
z = [f.*u(2,:); f.*u(1,:)];
if numel(z) < n, error('np_randn: enlarge the pool'); end
z = z(1:n)';
end
