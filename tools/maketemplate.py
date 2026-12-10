"""Build the import templates from the data dictionary: docs/assets/PrismImportTemplate.xlsx and PrismImportTemplate.csv.
Run from the repository root: python tools/maketemplate.py"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
from prism import datadict, geodata

GOLD, BLACK = "B8993A", "0B0D0C"
head_font = Font(name="Arial", bold=True, color="FFFFFF"); head_fill = PatternFill("solid", fgColor=BLACK); core_fill = PatternFill("solid", fgColor=GOLD)
def style_header(ws, ncols, core=()):
    for c in range(1, ncols + 1):
        cell = ws.cell(1, c); cell.font = Font(name="Arial", bold=True, color="0B0D0C" if (c - 1) in core else "FFFFFF"); cell.fill = core_fill if (c - 1) in core else head_fill
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    ws.freeze_panes = "A2"; ws.row_dimensions[1].height = 32

BATCHES = {  # file name: (title, dictionary groups, what it is for)
    "PrismTemplateRecruitment": ("Recruitment and mapping", ["Recruitment and mapping", "Geography and livelihood", "Demographics"], "Who was recruited, where, by which institution, cohort and programme, with geography and livelihood."),
    "PrismTemplateRoutineCare": ("Routine care and history", ["Routine care history", "NCDs and co-infections", "Demographics"], "Pillar 1: SmartCare or clinic records, ART history, diagnostics, NCDs and co-infections."),
    "PrismTemplateLabExperimental": ("Laboratory and experimental", ["Laboratory and experimental"], "Pillar 3: reservoir assays, immune and inflammation markers, ex vivo model results, batch and sample details."),
    "PrismTemplateTrialOutcome": ("Trial and outcome", ["Trial and outcome"], "Which intervention was assigned or chosen, how, and the observed response."),
    "PrismTemplateOmicsLayers": ("Omics layers", ["Omics layers"], "Which molecular layers (genome, transcriptome, proteome, microbiome) exist for each person and their sample code in the repository."),
    "PrismTemplateFull": ("All fields", None, "Every field in the data dictionary in one sheet."),
}

def build(fname, title, groups, purpose, fs_all, out_dir):
    fs = fs_all if groups is None else [f for f in fs_all if f["group"] in groups or f["name"] == "participant_id"]
    fs = sorted(fs, key=lambda f: (f["name"] != "participant_id", f["name"] != "data_origin"))
    wb = Workbook(); ws = wb.active; ws.title = "Data"
    names = [f["name"] for f in fs]; core = {i for i, f in enumerate(fs) if f["tier"] == "core"}
    for i, n in enumerate(names, 1): ws.cell(1, i, n); ws.column_dimensions[get_column_letter(i)].width = max(14, min(26, len(n) + 4))
    style_header(ws, len(names), core)
    geo = {"country": list(geodata.ACTIVE_COUNTRIES), "area_type": geodata.AREA_TYPES, "development_level": geodata.DEVELOPMENT_LEVELS, "livelihood": geodata.LIVELIHOODS}
    for i, f in enumerate(fs, 1):
        allowed = f["allowed"] or geo.get(f["name"])
        if allowed:
            dv = DataValidation(type="list", formula1='"' + ",".join(allowed) + '"', allow_blank=True, showErrorMessage=True, errorTitle="Not in the list", error="Pick a value from the list or leave empty.")
            ws.add_data_validation(dv); dv.add("%s2:%s2000" % (get_column_letter(i), get_column_letter(i)))
    wg = wb.create_sheet("Guide")
    wg.append(["Field name (use as column heading)", "Label", "Group", "Level", "Unit", "Type", "Allowed values or range", "Also accepted headings"])
    for f in fs:
        rng = ", ".join(f["allowed"]) if f["allowed"] else ("%s to %s" % (f["min"], f["max"]) if f["min"] is not None or f["max"] is not None else "")
        wg.append([f["name"], f["label"], f["group"], {"core": "minimum", "rec": "recommended", "opt": "optional"}[f["tier"]], f["unit"], {"num": "number", "cat": "list", "str": "text"}[f["type"]], rng, ", ".join(f["aliases"])])
    style_header(wg, 8)
    for c, w in zip("ABCDEFGH", (30, 42, 26, 14, 12, 10, 44, 40)): wg.column_dimensions[c].width = w
    wr = wb.create_sheet("ReadMe", 0)
    for line in ["BRIDGE-HIV Prism batch template: " + title, purpose, "",
                 "1. One row per participant on the Data sheet. The participant code in the first column links this batch to the same person in other batches.",
                 "2. Keep the column headings exactly as written. Gold headings are the minimum fields. Delete columns you do not have.",
                 "3. Add your own numeric measurements as extra columns starting with x_.",
                 "4. Use pseudonymous participant codes only. Never include names, phone numbers or addresses.",
                 "5. Decimal commas and decimal points are both read. Empty cells mean not measured.",
                 "6. The Guide sheet lists every field, its allowed values and the other headings the importer recognises.",
                 "A file with no participant code column, or columns it cannot place, is reported with the reason. Nothing is imported silently."]: wr.append([line])
    wr["A1"].font = Font(name="Arial", bold=True, size=14, color=GOLD); wr["A2"].font = Font(name="Arial", italic=False, color="555555"); wr.column_dimensions["A"].width = 130
    wb.properties.creator = "AKL"; wb.properties.lastModifiedBy = "AKL"; wb.properties.title = "BRIDGE-HIV Prism template: " + title
    wb.save(os.path.join(out_dir, fname + ".xlsx")); open(os.path.join(out_dir, fname + ".csv"), "w").write(",".join(names) + "\n")
    return len(names)

def longlab(out_dir):
    wb = Workbook(); wl = wb.active; wl.title = "Data"
    for i, n in enumerate(["Study ID", "Age (years)", "Sex", "Sample ID", "Test Code", "Status", "Result", "Unit", "Collection date"], 1): wl.cell(1, i, n); wl.column_dimensions[get_column_letter(i)].width = 18
    style_header(wl, 9, {0, 4, 6})
    wt = wb.create_sheet("TestCodes"); wt.append(["Test Code", "Becomes field", "Note"])
    for r in [("CD4A", "cd4", "CD4 absolute count, cells/uL"), ("CD4R", "cd4_pct", "CD4 percent of lymphocytes"), ("CD8A", "cd8_abs", "CD8 absolute count"), ("CD8R", "cd8_pct", "CD8 percent"), ("R4/8", "cd4cd8_ratio", "CD4 to CD8 ratio"),
              ("VLP4", "viral_load", "Values such as Not Detected or <30 are kept as censored at the limit"), ("WBC", "wbc", ""), ("HGB", "hgb", ""), ("PLT", "plt", ""), ("NEUA", "neut_abs", ""), ("LYMA", "lymph_abs", ""), ("MONA", "mono_abs", "")]: wt.append(list(r))
    style_header(wt, 3)
    for c, w in zip("ABC", (14, 18, 70)): wt.column_dimensions[c].width = w
    wr = wb.create_sheet("ReadMe", 0)
    for line in ["BRIDGE-HIV Prism batch template: Laboratory results, one row per test", "For exports from a laboratory information system (one row per test result).", "",
                 "1. Keep the headings Study ID, Test Code and Result. The others are optional but Status, Sex, Age (years) and Collection date help.",
                 "2. Use the codes on the TestCodes sheet. Codes the system does not know are listed and skipped, never guessed.",
                 "3. Where a Status column exists only rows marked Validated are used. The latest collection date wins for each test.",
                 "4. Values such as Not Detected or <30 are read as censored viral loads and flagged."]: wr.append([line])
    wr["A1"].font = Font(name="Arial", bold=True, size=14, color=GOLD); wr.column_dimensions["A"].width = 130
    wb.properties.creator = "AKL"; wb.properties.lastModifiedBy = "AKL"; wb.properties.title = "BRIDGE-HIV Prism template: laboratory results"
    wb.save(os.path.join(out_dir, "PrismTemplateLongLabExport.xlsx")); open(os.path.join(out_dir, "PrismTemplateLongLabExport.csv"), "w").write("Study ID,Age (years),Sex,Sample ID,Test Code,Status,Result,Unit,Collection date\n")

def main(out_dir=None):
    out_dir = out_dir or os.path.join(os.path.dirname(__file__), "..", "docs", "assets"); os.makedirs(out_dir, exist_ok=True)
    for old in os.listdir(out_dir):
        if old.startswith("PrismImportTemplate"): os.remove(os.path.join(out_dir, old))
    for fname, (title, groups, purpose) in BATCHES.items(): print(fname, build(fname, title, groups, purpose, datadict.FIELDS, out_dir), "columns")
    longlab(out_dir); print("PrismTemplateLongLabExport")

if __name__ == "__main__":
    main()
