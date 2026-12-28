function [id1, iq1] = f_delay_comp(id_m, iq_m, w_m, th, vab_now, P)
%#codegen
% One-sample delay compensation, Eqs. (12)-(13): predict i(k+1) with the
% voltage being applied now, rotated at the middle of [t_k, t_k+1).
we = P.p*w_m;
a  = th + 0.5*we*P.Ts;
vd =  vab_now(1)*cos(a) + vab_now(2)*sin(a);
vq = -vab_now(1)*sin(a) + vab_now(2)*cos(a);
id1 = id_m + P.Ts/P.mLd*(vd - P.mRs*id_m + we*P.mLq*iq_m);
iq1 = iq_m + P.Ts/P.mLq*(vq - P.mRs*iq_m - we*P.mLd*id_m - we*P.mpsi);
end
