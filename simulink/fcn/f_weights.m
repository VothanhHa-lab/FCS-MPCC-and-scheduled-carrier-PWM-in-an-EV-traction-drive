function lam = f_weights(id_ref, iq_ref, id_m, iq_m, w_m, TL_hat, P, NN)
%#codegen
% Weights of the FCS-MPCC cost: lam = [lam_d; lam_q; lam_sw].
%  ctrl 2 fixed | ctrl 3 NN(ed,eq,wm,TL) -> lam_d,lam_q (Sec. 3.4)
%  ctrl 4 NN(wm,TL) -> lam_sw | ctrl 5 bilinear LUT(wm,TL) -> lam_sw (Sec. 3.5)
lam = [P.lam_d; P.lam_q; P.lam_sw];
if P.ctrl == 3
    x = ([id_ref - id_m; iq_ref - iq_m; w_m; TL_hat] - NN.xm)./NN.xs;
    y = 1./(1 + exp(-(NN.W2*tanh(NN.W1*x + NN.b1) + NN.b2)));
    lam(1) = NN.lo + (NN.hi - NN.lo)*y(1);
    lam(2) = NN.lo + (NN.hi - NN.lo)*y(2);
elseif P.ctrl == 4
    x = ([w_m; TL_hat] - NN.sxm)./NN.sxs;
    y = 1/(1 + exp(-(NN.sW2*tanh(NN.sW1*x + NN.sb1) + NN.sb2)));
    lam(3) = 10^(NN.slo + (NN.shi - NN.slo)*y);
elseif P.ctrl == 5
    gx = NN.gx;  gy = NN.gy;
    x = min(max(w_m,    gx(1)), gx(end));
    y = min(max(TL_hat, gy(1)), gy(end));
    i = 1; while i < numel(gx)-1 && x > gx(i+1), i = i + 1; end
    j = 1; while j < numel(gy)-1 && y > gy(j+1), j = j + 1; end
    tx = (x - gx(i))/(gx(i+1) - gx(i));
    ty = (y - gy(j))/(gy(j+1) - gy(j));
    V = NN.gv;
    lam(3) = 10^((1-tx)*(1-ty)*V(i,j) + tx*(1-ty)*V(i+1,j) + (1-tx)*ty*V(i,j+1) + tx*ty*V(i+1,j+1));
end
end
