# ----------------------------------------------------------------------------
# HFSS (AEDT) IronPython script: draws, sets up and solves the dual-band
# Wilkinson power divider (Park & Lee, IEEE MWCL 2008), f1 = 1 GHz, f2 = 2 GHz.
#
# Run:  AEDT -> Tools -> Run Script... -> build_wilkinson_hfss.py
# Then: Analyze All, create report dB(S11,S21,S31,S22,S23) and export it as CSV
#       to ../matlab/hfss_short.csv (or hfss_open.csv) for validate_hfss.m
#
# Substrate: Rogers RO4003C, er = 3.55, h = 0.813 mm, made LOSSLESS (tan d = 0)
# and PEC conductors, so the comparison with the lossless MATLAB model is fair.
# Line dimensions come from model_check.py (Hammerstad-Jensen synthesis).
# ----------------------------------------------------------------------------
STUB = "short"          # "short" or "open"
KA, KS, TAG = 1.0, 1.0, ""   # length tuning factors (arm, stub) found by HFSS tuning
import os
# repository root = parent of the folder holding this script
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
try:
    import json
    _c = json.load(open(HERE + "/hfss/tune.json"))
    KA, KS, TAG = _c["KA"], _c["KS"], _c.get("TAG", "")
except Exception:
    pass

h   = 0.813             # substrate height (mm)
w0  = 1.833             # 50 ohm feed width
w1  = 2.497             # 40.8 ohm main line width
L1  = 2 * 29.61 * KA    # whole arm = two 60-deg sections (stub in the middle) = 120 deg @ 1 GHz
if STUB == "short":
    ws, Ls = 6.237, 28.53 * KS   # 20.4 ohm, 60 deg
else:
    ws, Ls = 1.302, 60.72 * KS   # 61.2 ohm, 120 deg
g   = 2.0               # resistor gap between the two output arms (0805 size)
Lf  = 15.0              # 50 ohm feed length
b   = 20.0              # horizontal part of each arm
a   = (L1 - b) / 2.0    # vertical parts of each arm (centre-line length 2a+b = L1)
pad = 40.0              # air padding to radiation boundary

y0   = g / 2 + w1 / 2   # centre line of an arm's vertical segments
ytop = y0 + a + w1 / 2  # outer edge of an arm
xm   = w1 / 2 + b / 2   # stub position = midpoint of the arm
xend = b + w1           # end of the arms
xmax = xend + Lf
ymax = ytop + Ls + 5

try:
    oDesktop
except NameError:
    import ScriptEnv
    ScriptEnv.Initialize("Ansoft.ElectronicsDesktop")
try:
    oDesktop.RestoreWindow()
except Exception:
    pass
oProject = oDesktop.NewProject()
oProject.InsertDesign("HFSS", "Wilkinson_" + STUB, "DrivenModal", "")
oDesign = oProject.SetActiveDesign("Wilkinson_" + STUB)
oEditor = oDesign.SetActiveEditor("3D Modeler")
mm = lambda v: "%.4fmm" % v

oProject.GetDefinitionManager().AddMaterial(
    ["NAME:RO4003C_lossless", "CoordinateSystemType:=", "Cartesian",
     "BulkOrSurfaceType:=", 1, ["NAME:PhysicsTypes", "set:=", ["Electromagnetic"]],
     "permittivity:=", "3.55", "dielectric_loss_tangent:=", "0"])

def attrs(name, mat="vacuum", solve=True):
    return ["NAME:Attributes", "Name:=", name, "Flags:=", "", "Color:=", "(255 128 0)",
            "Transparency:=", 0.3, "PartCoordinateSystem:=", "Global", "UDMId:=", "",
            "MaterialValue:=", '"%s"' % mat, "SolveInside:=", solve]

def box(name, x, y, z, dx, dy, dz, mat):
    oEditor.CreateBox(["NAME:BoxParameters", "XPosition:=", mm(x), "YPosition:=", mm(y),
                       "ZPosition:=", mm(z), "XSize:=", mm(dx), "YSize:=", mm(dy),
                       "ZSize:=", mm(dz)], attrs(name, mat, mat != "pec"))

def rectz(name, x1, y1, x2, y2, z=h):
    oEditor.CreateRectangle(["NAME:RectangleParameters", "IsCovered:=", True,
                             "XStart:=", mm(x1), "YStart:=", mm(y1), "ZStart:=", mm(z),
                             "Width:=", mm(x2 - x1), "Height:=", mm(y2 - y1),
                             "WhichAxis:=", "Z"], attrs(name))
    return name

def rectx(name, x, y1, y2):   # vertical sheet in the YZ plane (lumped port)
    oEditor.CreateRectangle(["NAME:RectangleParameters", "IsCovered:=", True,
                             "XStart:=", mm(x), "YStart:=", mm(y1), "ZStart:=", mm(0),
                             "Width:=", mm(y2 - y1), "Height:=", mm(h),
                             "WhichAxis:=", "X"], attrs(name))

# ---- substrate, ground, air ----
box("Substrate", -Lf, -ymax, 0, xmax + Lf, 2 * ymax, h, "RO4003C_lossless")
rectz("Ground", -Lf, -ymax, xmax, ymax, z=0)
box("Air", -Lf - pad, -ymax - pad, -pad, xmax + Lf + 2 * pad, 2 * ymax + 2 * pad,
    h + 2 * pad, "vacuum")

# ---- top metal (built for +y, mirrored for -y) ----
parts = [rectz("Feed_in", -Lf, -w0 / 2, 0, w0 / 2),
         rectz("Junction", 0, -g / 2, w1, g / 2)]
for s, tag in [(1, "U"), (-1, "L")]:
    def r(n, x1, ya, x2, yb):
        lo, hi = sorted([s * ya, s * yb])
        return rectz(n + tag, x1, lo, x2, hi)
    parts += [r("ArmV1", 0, g / 2, w1, ytop),
              r("ArmH", 0, ytop - w1, xend, ytop),
              r("ArmV2", b, g / 2, xend, ytop),
              r("Feed_out", xend, y0 - w0 / 2, xmax, y0 + w0 / 2),
              r("Stub", xm - ws / 2, ytop, xm + ws / 2, ytop + Ls)]
    if STUB == "short":   # ideal short to ground at the stub end (PEC wall)
        yb = ytop + Ls if s > 0 else -(ytop + Ls) - 0.4
        box("Via" + tag, xm - ws / 2, yb, 0, ws, 0.4, h, "pec")
oEditor.Unite(["NAME:Selections", "Selections:=", ",".join(parts)],
              ["NAME:UniteParameters", "KeepOriginals:=", False])
trace = parts[0]
rectz("R_iso", b, -g / 2, xend, g / 2)   # 100 ohm isolation resistor sheet

# ---- port sheets ----
rectx("P1", -Lf, -w0 / 2, w0 / 2)
rectx("P2", xmax, y0 - w0 / 2, y0 + w0 / 2)
rectx("P3", xmax, -y0 - w0 / 2, -y0 + w0 / 2)

# ---- boundaries & excitations ----
oB = oDesign.GetModule("BoundarySetup")
oB.AssignPerfectE(["NAME:PEC_trace", "Objects:=", [trace], "InfGroundPlane:=", False])
oB.AssignPerfectE(["NAME:PEC_gnd", "Objects:=", ["Ground"], "InfGroundPlane:=", False])
oB.AssignRadiation(["NAME:Rad", "Objects:=", ["Air"]])
oB.AssignLumpedRLC(["NAME:R100", "Objects:=", ["R_iso"],
                    ["NAME:CurrentLine", "Start:=", [mm(b + w1 / 2), mm(-g / 2), mm(h)],
                     "End:=", [mm(b + w1 / 2), mm(g / 2), mm(h)]],
                    "RLC Type:=", "Parallel", "UseResist:=", True, "Resistance:=", "100ohm",
                    "UseInduct:=", False, "UseCap:=", False])
for name, x, yc in [("1", -Lf, 0.0), ("2", xmax, y0), ("3", xmax, -y0)]:
    oB.AssignLumpedPort(["NAME:" + name, "Objects:=", ["P" + name],
                         "RenormalizeAllTerminals:=", True, "DoDeembed:=", False,
                         ["NAME:Modes", ["NAME:Mode1", "ModeNum:=", 1, "UseIntLine:=", True,
                          ["NAME:IntLine", "Start:=", [mm(x), mm(yc), mm(0)],
                           "End:=", [mm(x), mm(yc), mm(h)]],
                          "AlignmentGroup:=", 0, "CharImp:=", "Zpi", "RenormImp:=", "50ohm"]],
                         "ShowReporterFilter:=", False, "ReporterFilter:=", [True],
                         "Impedance:=", "50ohm"])

# ---- solution setup: adaptive at upper band, sweep 0.5-2.5 GHz ----
oA = oDesign.GetModule("AnalysisSetup")
oA.InsertSetup("HfssDriven", ["NAME:Setup1", "Frequency:=", "2GHz", "MaxDeltaS:=", 0.01,
                              "MaximumPasses:=", 20, "MinimumPasses:=", 2,
                              "MinimumConvergedPasses:=", 2, "PercentRefinement:=", 30])
oA.InsertFrequencySweep("Setup1", ["NAME:Sweep", "IsEnabled:=", True,
                                   "RangeType:=", "LinearCount", "RangeStart:=", "0.5GHz",
                                   "RangeEnd:=", "2.5GHz", "RangeCount:=", 401,
                                   "Type:=", "Interpolating", "SaveFields:=", False,
                                   "InterpTolerance:=", 0.5, "InterpMaxSolns:=", 250,
                                   "InterpMinSolns:=", 0, "InterpMinSubranges:=", 1])
oEditor.FitAll()
oProject.SaveAs(HERE + "/hfss/wilkinson_%s%s.aedt" % (STUB, TAG), True)
oDesign.AnalyzeAll()
oProject.Save()
oR = oDesign.GetModule("ReportSetup")
oR.CreateReport("S_dB", "Modal Solution Data", "Rectangular Plot", "Setup1 : Sweep",
                ["Domain:=", "Sweep"], ["Freq:=", ["All"]],
                ["X Component:=", "Freq", "Y Component:=",
                 ["dB(S(1,1))", "dB(S(2,1))", "dB(S(3,1))", "dB(S(2,2))", "dB(S(2,3))"]])
oR.ExportToFile("S_dB", HERE + "/matlab/hfss_%s%s.csv" % (STUB, TAG))
oProject.Save()
