function iq = iq_for_torque(T)
%IQ_FOR_TORQUE  Speed-loop output (iq command) giving torque T on the MTPA curve at standstill.
M = motor_ev;  lo = 0;  hi = M.Imax;  dL = M.Lq - M.Ld;  a = M.psi/(2*dL);
for i = 1:60
    m = 0.5*(lo + hi);  id = a - sqrt(a*a + m*m);
    if 1.5*M.p*(M.psi*m + (M.Ld - M.Lq)*id*m) < T, lo = m; else, hi = m; end
end
iq = hi;
end
