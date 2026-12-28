function [s, ncomm, Esw] = f_inverter(g, iabc, P)
%#codegen
% Two-level VSI at switching level, executed every plant sub-step h.
% During the dead time td the leg voltage follows the sign of the current.
% ncomm: commutations per leg; Esw: accumulated switching energy (J).
persistent gp dt nc E
if isempty(gp), gp = zeros(3,1); dt = zeros(3,1); nc = zeros(3,1); E = 0; end
s = zeros(3,1);
for x = 1:3
    if g(x) ~= gp(x)
        nc(x) = nc(x) + 1;
        E = E + P.Esw_ref*(P.Vdc/P.Vref)*(abs(iabc(x))/P.Iref);
        dt(x) = P.td;
        gp(x) = g(x);
    end
    if dt(x) > 0
        if iabc(x) < 0, s(x) = 1; end
        dt(x) = dt(x) - P.h;
    else
        s(x) = g(x);
    end
end
ncomm = nc;  Esw = E;
end
