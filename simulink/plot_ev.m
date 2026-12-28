function plot_ev
%PLOT_EV  Figures from the saved Simulink waveforms (results/wave_*.mat). No smoothing.
if ~isfolder('figures'), mkdir('figures'); end
C = {'PI-SVPWM','c0_1'; 'Deadbeat-SVPWM','c1_1'; 'FCS-MPCC (0.2, 2)','c2_2'; 'NN-weighted FCS-MPCC','c3_1'};
col = [0 0.447 0.741; 0.466 0.674 0.188; 0.85 0.325 0.098; 0.494 0.184 0.556];
f = figure('Units','centimeters','Position',[2 2 17 13],'Color','w');
tl = tiledlayout(f,2,2,'TileSpacing','compact','Padding','compact');
P = {'S1',[24 32],2,'{\iti_q} (A)','(a) S1: current step'; 'S4',[40 45],4,'{\itT_e} (N m)','(b) S4: 1500 rpm, 200 N m'; ...
     'S2',[0 600],5,'Speed (rpm)','(c) S2: road-grade step'; 'S3',[0 1000],5,'Speed (rpm)','(d) S3: speed step'};
order = [3 4 2 1];                          % widest ripple first, PI on top
for k = 1:4
    ax = nexttile(tl);  hold(ax,'on');
    for c = order
        w = load(sprintf('results/wave_%s_%s.mat',P{k,1},C{c,2}));
        t = (0:size(w.fine,1)-1)'*w.dt*1e3;  y = double(w.fine(:,P{k,3}));
        if P{k,3} == 5, y = y*60/2/pi; end
        q = find(t >= P{k,2}(1) & t <= P{k,2}(2));
        if numel(q) > 2e4, q = q(1:20:end); end      % speed is smooth: thin the points only
        plot(ax,t(q),y(q),'Color',col(c,:),'LineWidth',1.5,'DisplayName',C{c,1});
    end
    if k == 1
        tr = (0:size(w.ctl,1)-1)'*w.Ts*1e3;  q = tr >= 24 & tr <= 32;
        stairs(ax,tr(q),double(w.ctl(q,2)),'k--','LineWidth',1.5,'DisplayName','Reference');
        legend(ax,'Location','southeast','FontSize',7);
    end
    grid(ax,'on');  box(ax,'on');  xlim(ax,P{k,2});
    xlabel(ax,'Time (ms)');  ylabel(ax,P{k,4});  title(ax,P{k,5},'FontWeight','normal');
    set(ax,'FontName','Times New Roman','FontSize',9);
end
exportgraphics(f,'figures/Fig_Simulink_S1_S4.pdf','ContentType','vector');
exportgraphics(f,'figures/Fig_Simulink_S1_S4.png','Resolution',300);
end
