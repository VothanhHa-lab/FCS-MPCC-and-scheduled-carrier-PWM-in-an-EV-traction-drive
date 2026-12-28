function [S, vab] = f_fcs(id_ref, iq_ref, id1, iq1, w_m, th, S_now, lam, P)
%#codegen
% FCS-MPCC, Eq. (14): enumerate the eight states on i(k+1), apply arg min J.
% S = [Sa;Sb;Sc] in {0,1}; S_now is the previously commanded state.
we = P.p*w_m;
b  = th + 1.5*we*P.Ts;
cb = cos(b);  sb = sin(b);
best = 1e300;  S = [0;0;0];  vab = [0;0];
for s = 0:7
    sa = floor(s/4);  sc = mod(s,2);  sbb = mod(floor(s/2),2);
    val = P.Vdc/3*(2*sa - sbb - sc);
    vbe = P.Vdc/sqrt(3)*(sbb - sc);
    vd =  val*cb + vbe*sb;
    vq = -val*sb + vbe*cb;
    id2 = id1 + P.Ts/P.mLd*(vd - P.mRs*id1 + we*P.mLq*iq1);
    iq2 = iq1 + P.Ts/P.mLq*(vq - P.mRs*iq1 - we*P.mLd*id1 - we*P.mpsi);
    nsw = abs(sa - S_now(1)) + abs(sbb - S_now(2)) + abs(sc - S_now(3));
    J = lam(1)*(id_ref - id2)^2 + lam(2)*(iq_ref - iq2)^2 + lam(3)*nsw + 1e-9*nsw;
    if id2*id2 + iq2*iq2 > P.Ihard*P.Ihard, J = J + 1e6; end   % gamma_i
    if J < best
        best = J;  S = [sa; sbb; sc];  vab = [val; vbe];
    end
end
end
