function [id_ref, iq_ref] = f_mtpa_fw(iq_cmd, id_ext, w_m, P)
%#codegen
% MTPA (Eq. 10), voltage-ellipse field weakening (Eq. 11), current circle.
iq = iq_cmd;
if P.use_mtpa < 0.5          % bench scenarios S1, S4: references are imposed
    id_ref = id_ext;  iq_ref = iq;  return
end
Ld = P.mLd; Lq = P.mLq; psi = P.mpsi; Imax = P.Imax;
we = P.p*w_m;
dL = Lq - Ld;
id = 0;
if dL > 0
    a  = psi/(2*dL);
    id = a - sqrt(a*a + iq*iq);
    if id*id + iq*iq > Imax*Imax            % MTPA point on the current circle
        id = (psi - sqrt(psi*psi + 8*dL*dL*Imax*Imax))/(4*dL);
        q  = sqrt(max(Imax*Imax - id*id, 0));
        if iq >= 0, iq = q; else, iq = -q; end
    end
end
if abs(we) > 1
    psi_lim = 0.9*P.Vdc/sqrt(3)/abs(we);
    if (Ld*id + psi)^2 + (Lq*iq)^2 > psi_lim*psi_lim
        disc = psi_lim*psi_lim - (Lq*iq)^2;
        if disc > 0
            id = min(id, (-psi + sqrt(disc))/Ld);
        else
            id  = -psi/Ld;
            lim = psi_lim/Lq;
            iq  = min(max(iq, -lim), lim);
        end
    end
end
id = max(id, -Imax);
if id*id + iq*iq > Imax*Imax
    q  = sqrt(max(Imax*Imax - id*id, 0));
    iq = min(max(iq, -q), q);
end
id_ref = id;  iq_ref = iq;
end
