%% Dual-Band Wilkinson Power Divider - Lossless Model
% Reproduction of: M.-J. Park and B. Lee, "A Dual-Band Wilkinson Power
% Divider," IEEE MWCL, vol. 18, no. 2, pp. 85-87, Feb. 2008.
%
% Part 1: design equations (paper eqs. 10-13)
% Part 2: S-parameters by even-odd mode analysis (paper eqs. 3-5)
% Part 3: S-parameters by full 3-port nodal analysis (independent check)
% Part 4: plots and band performance table
clear; clc; close all;

%% ---------------- Part 1: Design ----------------
f1 = 1e9;  f2 = 2e9;          % operating bands (band ratio = 2)
Z0 = 50;                       % port impedance (ohm)

th1  = pi/(1 + f2/f1);                          % eq.(10) line length @ f1
z1   = sqrt(2)/tan(th1);                        % eq.(11) normalized
% Short-stub design, eq.(13)
ths_s = th1;
zs_s  = sqrt(2)/(tan(th1)*(tan(th1)^2 - 1));
% Open-stub design, eq.(12)
ths_o = 2*th1;
zs_o  = tan(2*th1)^2/(sqrt(2)*tan(th1));
R     = 2*Z0;                                   % isolation resistor

fprintf('Band ratio f2/f1      = %.2f\n', f2/f1);
fprintf('theta1 (@f1)          = %.1f deg\n', th1*180/pi);
fprintf('Z1  = %.4f -> %.2f ohm\n', z1, z1*Z0);
fprintf('Short stub: Zs = %.4f -> %.2f ohm, theta_s = %.1f deg\n', zs_s, zs_s*Z0, ths_s*180/pi);
fprintf('Open  stub: Zs = %.4f -> %.2f ohm, theta_s = %.1f deg\n', zs_o, zs_o*Z0, ths_o*180/pi);
fprintf('Isolation resistor R  = %.0f ohm\n\n', R);

% check of design conditions eqs.(8),(9) at f1 and f2
for fx = [f1 f2]
    t  = th1*fx/f1;
    bs_req = (1 - tan(t)^2)/(z1*tan(t));                 % eq.(9)
    bs_sh  = -1/(tan(ths_s*fx/f1)*zs_s);                % eq.(1) short
    bs_op  =  tan(ths_o*fx/f1)/zs_o;                    % eq.(1) open
    fprintf('f=%.1f GHz: z1^2 tan^2 = %.3f (should be 2), bs req=%.4f, short=%.4f, open=%.4f\n', ...
        fx/1e9, z1^2*tan(t)^2, bs_req, bs_sh, bs_op);
end

%% ---------------- Part 2 & 3: S-parameters ----------------
f = linspace(0.1e9, 3.5e9, 3401);
types = {'short','open'};
S = struct();
for k = 1:2
    typ = types{k};
    Seo = zeros(4, numel(f));   % [S11 S21 S22 S23] even-odd
    Snd = zeros(4, numel(f));   % [S11 S21 S22 S23] nodal
    for n = 1:numel(f)
        t = th1*f(n)/f1;
        if strcmp(typ,'short')
            bs = -1/(tan(ths_s*f(n)/f1)*zs_s);
        else
            bs =  tan(ths_o*f(n)/f1)/zs_o;
        end

        % ---- even mode: port1 ref = 2, port2 ref = 1 ----
        Tl = [cos(t) 1j*z1*sin(t); 1j*sin(t)/z1 cos(t)];
        M  = Tl*[1 0; 1j*bs 1]*Tl;
        A=M(1,1); B=M(1,2); C=M(2,1); D=M(2,2); R1=2; R2=1;
        den  = A*R2 + B + C*R1*R2 + D*R1;
        S11e = (A*R2 + B - C*R1*R2 - D*R1)/den;
        S21e = 2*sqrt(R1*R2)/den;
        S22e = (-A*R2 + B - C*R1*R2 + D*R1)/den;

        % ---- odd mode: port1 side shorted, r = 1 at port2 ----
        y   = -1j/(tan(t)*z1) + 1j*bs;                       % shorted line + stub
        y   = (1/z1)*(y + 1j*tan(t)/z1)/(1/z1 + 1j*y*tan(t)); % second line
        yin = y + 1;                                         % + half resistor
        S22o = (1 - yin)/(1 + yin);

        Seo(:,n) = [S11e; S21e/sqrt(2); (S22e+S22o)/2; (S22e-S22o)/2];

        % ---- full 3-port nodal analysis (normalized admittances) ----
        % nodes: 1=port1, 2=port2, 3=port3, 4=stub node arm2, 5=stub node arm3
        Y = zeros(5);
        lines = [1 4; 4 2; 1 5; 5 3];
        y11 = -1j/(z1*tan(t));  y12 = 1j/(z1*sin(t));
        for L = 1:4
            a=lines(L,1); b=lines(L,2);
            Y(a,a)=Y(a,a)+y11; Y(b,b)=Y(b,b)+y11;
            Y(a,b)=Y(a,b)+y12; Y(b,a)=Y(b,a)+y12;
        end
        Y(4,4)=Y(4,4)+1j*bs;  Y(5,5)=Y(5,5)+1j*bs;
        g = 1/2;  % R = 2 (normalized)
        Y(2,2)=Y(2,2)+g; Y(3,3)=Y(3,3)+g; Y(2,3)=Y(2,3)-g; Y(3,2)=Y(3,2)-g;
        Yp = Y(1:3,1:3) - Y(1:3,4:5)/Y(4:5,4:5)*Y(4:5,1:3);   % Kron reduction
        Sp = (eye(3)+Yp)\(eye(3)-Yp);
        Snd(:,n) = [Sp(1,1); Sp(2,1); Sp(2,2); Sp(2,3)];
    end
    S.(typ).eo = Seo;  S.(typ).nodal = Snd;
end

%% ---------------- Part 4: Plots ----------------
lab = {'|S11|','|S21| = |S31|','|S22| = |S33|','|S23|'};
sty = {'-','-o','--','-s'};
for k = 1:2
    typ = types{k};
    figure('Name',[typ ' stub']); hold on; grid on;
    dB = 20*log10(abs(S.(typ).nodal));
    for m = 1:4
        plot(f/1e9, dB(m,:), sty{m}, 'LineWidth',1.4, 'MarkerIndices',1:150:numel(f));
    end
    xline(f1/1e9,':k'); xline(f2/1e9,':k');
    ylim([-40 0]); xlim([0.5 2.5]);
    xlabel('Frequency (GHz)'); ylabel('|S| (dB)');
    title(sprintf('Dual-band Wilkinson (%s stubs), lossless MATLAB model', typ));
    legend(lab,'Location','southwest');

    % even-odd vs nodal agreement (validates the analysis)
    good = all(isfinite(S.(typ).eo),1);
    fprintf('%s stub: max |even-odd - nodal| = %.2e\n', typ, ...
        max(max(abs(S.(typ).eo(:,good) - S.(typ).nodal(:,good)))));
end

% output phase difference (should be 0 deg: in-phase divider)
figure; hold on; grid on;
for k = 1:2
    s = S.(types{k}).nodal;
    plot(f/1e9, angle(s(2,:))*180/pi, 'LineWidth',1.3);
end
xlabel('Frequency (GHz)'); ylabel('\angle S21 (deg)');
title('Phase of S21 (S31 identical by symmetry)'); legend('short stub','open stub');

%% Band performance table
fprintf('\n%-6s %-6s %8s %8s %8s %8s\n','stub','f(GHz)','S11','S21','S22','S23');
for k = 1:2
    for fx = [f1 f2]
        [~,i] = min(abs(f - fx));
        d = 20*log10(abs(S.(types{k}).nodal(:,i)) + 1e-12);
        fprintf('%-6s %-6.2f %8.2f %8.2f %8.2f %8.2f\n', types{k}, fx/1e9, d);
    end
end

% 15-dB bandwidth (S11, S22, S23 all below -15 dB)
for k = 1:2
    d  = 20*log10(abs(S.(types{k}).nodal));
    ok = all(d([1 3 4],:) < -15, 1);
    e  = f(find(diff(ok)~=0));
    fprintf('%s stub 15-dB band edges (GHz): %s\n', types{k}, mat2str(e/1e9,3));
end

% save results for validate_hfss.m
save('matlab_model.mat','f','S','f1','f2');
