function o = iron_loss_ev(r, t0)
%IRON_LOSS_EV  Stator iron loss with PWM harmonics, Eqs. (7)-(9), Table S16.
%  Port of src/aifcs/ironloss.py. Coefficients are assumptions (see the paper).
if nargin < 2, t0 = 0.02; end
P = r.P;  dt = P.h*P.logdiv;  n = round(P.T/P.Ts)*P.nsub/P.logdiv;
kh = 0.01067;  kc = 3.87e-5;  ke = 3.8e-4;  fb = 1.7;          % material, building factor
d = 0.3e-3;  sig = 2e6;  mu = 300*4e-7*pi;                      % lamination
Do = 0.225;  Db = 0.1513;  Lk = 0.134*0.95;  Q = 54;  bt = 5.6e-3;  hy = 18e-3;  rho = 7650;
Nkw = 18*2/3*0.95;  hs = (Do - Db)/2 - hy;
Kt = (0.5*pi*2*P.p/Q)/(Nkw*bt*Lk);  Ky = 1/(Nkw*2*hy*Lk);      % T per Wb
mt = Q*bt*hs*Lk*rho;  my = pi/4*(Do^2 - (Do - 2*hy)^2)*Lk*rho;  % kg
c15 = gamma(1.25)/(sqrt(pi)*gamma(1.75));  Ce = (2*pi)^1.5*c15;
F = r.fine;  t = (0:n-1)'*dt;
we = P.p*mean(F(t >= t0 - dt/4,5));  fe = abs(we)/(2*pi);
q = find(t >= t0 - dt/4);
z = (P.Ld*F(q,1) + P.psi) + 1i*P.Lq*F(q,2);                     % flux linkage, rotor frame
D2  = (F(q(end)+1,6) - F(q(1),6))/(numel(q)*dt);
D15 = (F(q(end)+1,7) - F(q(1),7))/(numel(q)*dt);
z1 = mean(z);  psi1 = abs(z1);  N = numel(z);
w = 0.5*(1 - cos(2*pi*(0:N-1)'/(N-1)));                         % Hann window
pw = abs(fft((z - z1).*w)/N).^2/mean(w.^2);
nu = [0:ceil(N/2)-1, -floor(N/2):-1]'/(N*dt);
f = abs(nu + sign(we)*fe);                                      % stator frame
x = max(d*sqrt(pi*f*mu*sig), 1e-6);
sf = ones(size(x));  g = x > 0.05;  xg = min(x(g),500);
sf(g) = 3./xg.*(sinh(xg) - sin(xg))./(cosh(xg) - cos(xg));      % screening factor F
rh = sum(f.^2.*pw.*sf)/sum(f.^2.*pw);
D21 = (we*psi1)^2;  D151 = (abs(we)*psi1)^1.5;
D2h = max(D2 - D21,0);  D15h = max(D15 - D151,0);
o.P_fund = 0;  o.P_harm = 0;
for a = [Kt Ky; mt my]
    K = a(1);  s = fb*a(2);
    o.P_fund = o.P_fund + s*(kh*fe*(K*psi1)^2 + kc*K^2*D21/(4*pi^2) + ke/Ce*c15*K^1.5*D151);
    o.P_harm = o.P_harm + s*(kh*K^2*sum(f.*pw) + kc*K^2*D2h*rh/(4*pi^2) + ke/Ce*c15*K^1.5*D15h*rh^0.75);
end
o.P_fe = o.P_fund + o.P_harm;
end
