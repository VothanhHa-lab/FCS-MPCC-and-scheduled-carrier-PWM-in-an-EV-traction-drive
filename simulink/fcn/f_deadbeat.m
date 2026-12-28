function vdq = f_deadbeat(id_ref, iq_ref, id1, iq1, w_m, P)
%#codegen
% Deadbeat current control on the delay-compensated currents (Sec. 3.2).
we = P.p*w_m;
vd = P.mRs*id1 + P.mLd*(id_ref - id1)/P.Ts - we*P.mLq*iq1;
vq = P.mRs*iq1 + P.mLq*(iq_ref - iq1)/P.Ts + we*(P.mLd*id1 + P.mpsi);
mag  = sqrt(vd*vd + vq*vq);
Vlim = P.Vdc/sqrt(3);
if mag > Vlim, vd = vd*Vlim/mag;  vq = vq*Vlim/mag; end
vdq = [vd; vq];
end
