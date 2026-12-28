function [id_ext, iq_ext, w_ref, TL, noise] = f_profile(k, TAB)
%#codegen
% Scenario table, one row per control period: [iq_ref id_ref w_ref TL n1 n2 n3]
r = min(double(k) + 1, size(TAB,1));
iq_ext = TAB(r,1);   % A
id_ext = TAB(r,2);   % A
w_ref  = TAB(r,3);   % rad/s (mechanical)
TL     = TAB(r,4);   % N m
noise  = TAB(r,5:7); % unit-variance noise for id, iq, wm
end
