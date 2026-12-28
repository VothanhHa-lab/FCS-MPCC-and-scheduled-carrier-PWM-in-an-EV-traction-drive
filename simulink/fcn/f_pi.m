function vdq = f_pi(id_ref, iq_ref, id_m, iq_m, w_m, P)
%#codegen
% dq PI with decoupling feed-forward and conditional integration (Sec. 3.2).
persistent xd xq
if isempty(xd), xd = 0; xq = P.mRs*P.iq0; end
we = P.p*w_m;
ed = id_ref - id_m;
eq = iq_ref - iq_m;
vd = P.KpD*ed + xd - we*P.mLq*iq_m;
vq = P.KpQ*eq + xq + we*(P.mLd*id_m + P.mpsi);
mag  = sqrt(vd*vd + vq*vq);
Vlim = P.Vdc/sqrt(3);
if mag > Vlim                 % saturated: scale, freeze the integrators
    vd = vd*Vlim/mag;  vq = vq*Vlim/mag;
else
    xd = xd + P.KiD*P.Ts*ed;
    xq = xq + P.KiQ*P.Ts*eq;
end
vdq = [vd; vq];
end
