function m = metrics_ev(r)
%METRICS_EV  Performance indices of Sec. 3.9, from the true plant waveforms.
%  r.fine columns: 1 id 2 iq 3 ia 4 Te 5 w 6 int|dpsi/dt|^2 7 int|dpsi/dt|^1.5
%                  8 E_cu 9 E_cond 10 E_sw 11 E_mech 12 E_elec 13-15 commutations
%  r.log  columns: 1 id_ref 2 iq_ref 3 id_m 4 iq_m 5 w_m 6 TL_hat 7 lam_d 8 lam_q 9 lam_sw 10-12 command
P = r.P;  RPM = 2*pi/60;  dt = P.h*P.logdiv;  per = P.nsub/P.logdiv;
N = round(P.T/P.Ts);  n = N*per;
F = r.fine;  L = r.log(1:N,:);
k0 = 0;  if any(strcmp(r.sc.name,{'S4','steady'})), k0 = round(0.02/P.Ts); end
T0 = P.T - k0*P.Ts;  F0 = F(k0*per+1,:);   % steady cases: losses and fsw over [20 ms, T]
E = (F(n+1,8:12) - F0(8:12))/T0;           % W
m.Pcu = E(1);  m.Pcond = E(2);  m.Psw = E(3);  m.Pmech = E(4);  m.Pelec = E(5);
m.fsw = mean(F(n+1,13:15) - F0(13:15))/(2*T0);        % Hz
F = F(1:n,:);  t = (0:n-1)'*dt;
k = floor((0:n-1)'/per) + 1;               % control period of each sample
win = @(a,b) t >= a - dt/4 & t < b - dt/4;
switch r.sc.name                           % windows of Sec. 3.8
    case 'S1', wt = [0.025 0.06];  wr = [0.045 0.06];
    case 'S2', wt = [0.05 0.6];    wr = [0.5 0.6];
    case 'S3', wt = [0.05 1.0];    wr = [0.9 1.0];
    case 'S5', wt = [0.05 0.3];    wr = [0.2 0.3];
    case 'S4', wt = [0.02 0.06];   wr = wt;
    otherwise, wt = [0.02 P.T];    wr = wt;
end
q = win(wt(1),wt(2));
eq = L(k,2) - F(:,2);
m.RMSE_iq = sqrt(mean(eq(q).^2));  m.MAE_iq = mean(abs(eq(q)));
q = win(wr(1),wr(2));  Te = F(q,4);
m.T_mean = mean(Te);  m.T_pp = max(Te) - min(Te);  m.T_rms = std(Te,1);
m.THD = NaN;  m.overshoot = NaN;  m.t_settle = NaN;  m.speed_dev = NaN;
if any(strcmp(r.sc.name,{'S4','steady'}))
    we = P.p*mean(F(:,5));  Tel = 2*pi/we;  nper = floor((wr(2)-wr(1))/Tel + 1e-6);
    if nper >= 1
        x = F(win(wr(2)-nper*Tel, wr(2)),3);  M = numel(x);
        X = abs(fft(x))/M;  f = (0:M-1)'/(M*dt);  h = f > 1.5/Tel & f <= 50e3;
        m.THD = 100*sqrt(sum(X(h).^2))/X(nper+1);    % per cent
    end
end
if strcmp(r.sc.name,'S1')
    ia = mean(reshape(F(:,2),per,N),1)';  k0 = round(r.sc.t_event/P.Ts);
    step = L(end,2) - L(k0,2);  band = 0.05*abs(step);  post = ia(k0+2:end);
    m.overshoot = max(0, max(sign(step)*(post - L(end,2))));
    b = find(abs(post - L(end,2)) > band, 1, 'last');
    if isempty(b), m.t_settle = 1e3*P.Ts;
    elseif b - 1 < numel(post) - 1 - floor(0.002/P.Ts), m.t_settle = 1e3*(b+1)*P.Ts; end
end
if P.speed_loop
    e = (r.sc.TAB(k,3) - F(:,5))/RPM;
    m.speed_dev = max(abs(e(t >= r.sc.t_event - dt/4)));
end
end
