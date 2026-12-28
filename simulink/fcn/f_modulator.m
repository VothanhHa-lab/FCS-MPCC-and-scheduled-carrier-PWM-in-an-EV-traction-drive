function [duty, vab] = f_modulator(vdq, id_ref, iq_ref, w_m, th, P)
%#codegen
% SVPWM (min-max injection), DPWM1 (ctrl 6) and DPWM-I (ctrl 7), Sec. 3.6.
b  = th + 1.5*P.p*w_m*P.Ts;          % middle of [t_k+1, t_k+2)
cb = cos(b);  sb = sin(b);
va = vdq(1)*cb - vdq(2)*sb;
vb = vdq(1)*sb + vdq(2)*cb;
v  = [va; -0.5*va + 0.5*sqrt(3)*vb; -0.5*va - 0.5*sqrt(3)*vb];
[vmax, imax] = max(v);
[vmin, imin] = min(v);
vo = -0.5*(vmax + vmin);
if P.ctrl == 6                       % clamp the phase with the largest |v*|
    if vmax >= -vmin, vo = 0.5*P.Vdc - vmax; else, vo = -0.5*P.Vdc - vmin; end
elseif P.ctrl == 7                   % clamp the phase carrying the larger |i|
    ia = id_ref*cb - iq_ref*sb;
    ib = id_ref*sb + iq_ref*cb;
    j  = [ia; -0.5*ia + 0.5*sqrt(3)*ib; -0.5*ia - 0.5*sqrt(3)*ib];
    if abs(j(imax)) >= abs(j(imin)), vo = 0.5*P.Vdc - vmax; else, vo = -0.5*P.Vdc - vmin; end
end
duty = min(1, max(0, 0.5 + (v + vo)/P.Vdc));
vab  = [va; vb];
end
