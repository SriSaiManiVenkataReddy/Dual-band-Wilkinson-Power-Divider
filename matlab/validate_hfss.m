%% Validation: overlay HFSS results on the lossless MATLAB model
% 1) Run dual_band_wilkinson.m first (creates matlab_model.mat)
% 2) In HFSS: rectangular plot of dB(S(1,1)), dB(S(2,1)), dB(S(3,1)),
%    dB(S(2,2)), dB(S(2,3)) vs Freq -> right-click -> Export -> .csv
clear; clc; close all;
load('matlab_model.mat');               % f, S, f1, f2
design  = 'short';                       % 'short' or 'open' (match the HFSS model)
csvFile = 'hfss_short.csv';              % your exported HFSS file

T = readtable(csvFile, 'VariableNamingRule','preserve');
names = T.Properties.VariableNames;
fh = T{:,1};                             % first column = frequency
if contains(names{1},'MHz'), fh = fh/1e3; end   % convert to GHz
if contains(names{1},'Hz') && ~contains(names{1},'GHz') && ~contains(names{1},'MHz'), fh = fh/1e9; end

want = {'S(1,1)','S(2,1)','S(2,2)','S(2,3)'};   % same order as MATLAB rows
ttl  = {'|S11|','|S21|','|S22|','|S23|'};
Sm   = 20*log10(abs(S.(design).nodal));

figure('Name','MATLAB vs HFSS','Position',[100 100 900 650]);
for m = 1:4
    subplot(2,2,m); hold on; grid on;
    plot(f/1e9, Sm(m,:), 'b-', 'LineWidth',1.5);
    col = find(contains(names, want{m}), 1);
    if ~isempty(col)
        plot(fh, T{:,col}, 'r--', 'LineWidth',1.5);
        legend('MATLAB (lossless)','HFSS','Location','southwest');
    else
        warning('Column %s not found in %s', want{m}, csvFile);
        legend('MATLAB (lossless)','Location','southwest');
    end
    xline(f1/1e9,':k','HandleVisibility','off'); xline(f2/1e9,':k','HandleVisibility','off');
    xlim([0.5 2.5]); ylim([-40 0]);
    xlabel('Frequency (GHz)'); ylabel('dB'); title(ttl{m});
end
sgtitle(sprintf('Dual-band Wilkinson (%s stubs): MATLAB vs HFSS', design));
exportgraphics(gcf, '../report/figs/hfss_vs_matlab.png', 'Resolution', 200);

% values at the two bands for the report table
fprintf('\n%-8s %10s %10s %10s %10s\n','f (GHz)','S11','S21','S22','S23');
for fx = [f1 f2]/1e9
    [~,i] = min(abs(fh - fx)); row = nan(1,4);
    for m = 1:4
        col = find(contains(names, want{m}), 1);
        if ~isempty(col), row(m) = T{i,col}; end
    end
    fprintf('HFSS %-4.2f %10.2f %10.2f %10.2f %10.2f\n', fh(i), row);
end
% HFSS band centre (minimum of S11 near each band)
for fx = [f1 f2]/1e9
    col = find(contains(names,'S(1,1)'),1);
    if isempty(col), break; end
    idx = find(abs(fh - fx) < 0.3*fx);
    [~,j] = min(T{idx,col});
    fprintf('HFSS S11 minimum near %.1f GHz: %.3f GHz (shift %.1f %%)\n', ...
        fx, fh(idx(j)), 100*(fh(idx(j))-fx)/fx);
end
